import {createHmac, timingSafeEqual} from 'node:crypto';

const origin = 'https://pay.maestr.com';
const maxBytes = 1024 * 1024;
const uuid = /^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/;
const reference = /^MSTR-[0-9]{8}-[A-F0-9]{12}$/;
const orderId = /^[A-Za-z0-9_-]{3,96}$/;
const states = ['pending', 'success', 'failed', 'canceled', 'refunded'];
const valid = (value, expression) => typeof value === 'string' && expression.test(value);
const object = value => value !== null && typeof value === 'object' && !Array.isArray(value);
const minor = value => Number.isSafeInteger(value) && value > 0 && value <= 7_000_000;
const text = value => valid(value, /^[!-~]{1,512}$/);
const workspaceId = value => valid(value, /^[a-zA-Z0-9_-]{1,120}$/);

export class MaestrError extends Error {
  constructor(code, status) {
    super('Maestr ' + code);
    this.name = 'MaestrError';
    this.code = code;
    this.status = status;
    this.retryable = code === 'network' || status === 429 || status === 408 || status >= 500;
  }
}

function check(condition, reason = 'mismatch') {
  if (!condition) throw new MaestrError(reason);
}

function returnUrl(value) {
  check(typeof value === 'string' && value.length <= 2048 && /^https:\/\/[^/]/.test(value) &&
    !/[\x00-\x20\x7f\\]/.test(value), 'input');
  let u;
  try { u = new URL(value); } catch { throw new MaestrError('input'); }
  check(u.hostname && !u.username && !u.password && !u.hash, 'input');
  return value;
}

function readObject(bytes, code) {
  try {
    const result = JSON.parse(new TextDecoder('utf-8', {fatal: true}).decode(bytes));
    if (object(result)) return result;
  } catch { /* Never expose upstream bodies or signed payloads. */ }
  throw new MaestrError(code);
}

/** The raw HTTP request body must be captured before parsing. */
export function verifyWebhook(raw, timestamp, signature, secret) {
  check(Buffer.isBuffer(raw) && raw.length > 0 && raw.length <= maxBytes &&
    valid(timestamp, /^[0-9]{1,12}$/) && Math.abs(Math.floor(Date.now()/1000) - Number(timestamp)) <= 300 &&
    valid(signature, /^sha256=[0-9a-f]{64}$/) && text(secret), 'signature');
  const expected = createHmac('sha256', secret).update(timestamp + '.').update(raw).digest();
  check(timingSafeEqual(expected, Buffer.from(signature.slice(7), 'hex')), 'signature');
  const event = readObject(raw, 'event');
  check(event.source === 'maestr' && event.id === event.event_reference &&
    valid(event.id, /^MWE-[0-9]{8}-[A-F0-9]{12}$/) && typeof event.type === 'string' &&
    ['test', 'live'].includes(event.environment) && event.livemode === (event.environment === 'live') &&
    object(event.data), 'event');
  return event;
}

async function wire(url, options) {
  try {
    const response = await fetch(url, {...options, redirect: 'manual', signal: AbortSignal.timeout(15000)});
    if (!response.ok) {
      await response.body?.cancel();
      throw new MaestrError('http', response.status);
    }
    const blocks = [];
    let total = 0;
    for await (const block of response.body ?? []) {
      total += block.byteLength;
      check(total <= maxBytes, 'response');
      blocks.push(block);
    }
    return readObject(Buffer.concat(blocks), 'response');
  } catch (error) {
    if (error instanceof MaestrError) throw error;
    throw new MaestrError('network');
  }
}

function matches(payment, order, environment) {
  return payment.payment_environment === environment &&
    payment.merchant_order_id === order.merchant_order_id && payment.amount === order.amount &&
    payment.currency === 'EGP' && payment.metadata?.maestr_workspace === order.workspace_id &&
    Array.isArray(payment.payment_methods) && payment.payment_methods.length === 1 &&
    payment.payment_methods[0] === 'instapay';
}

export class Maestr {
  #key;
  #mode;
  #workspace;
  constructor({apiKey, workspaceId: id, environment = 'test'} = {}) {
    check(text(apiKey) && workspaceId(id) && ['test','live'].includes(environment), 'configuration');
    this.#key = apiKey;
    this.#workspace = id;
    this.#mode = environment;
  }
  #request(path, body, idempotencyKey) {
    const headers = {'X-API-Key':this.#key, 'Accept':'application/json'};
    if (idempotencyKey) headers['Idempotency-Key'] = idempotencyKey;
    if (body) headers['Content-Type'] = 'application/json';
    return wire(origin + '/api/v1/' + path, {method:body ? 'POST' : 'GET', headers, body:JSON.stringify(body)});
  }
  async workspace() {
    const result = await this.#request('merchant');
    check(result.id === this.#workspace && result.payment_environment === this.#mode &&
      result.currency === 'EGP' && result.is_active === true &&
      Array.isArray(result.allowed_payment_methods) && result.allowed_payment_methods.includes('instapay'), 'workspace');
    return result;
  }
  async availability(amount) {
    check(Number.isSafeInteger(amount) && amount > 0, 'input');
    await this.workspace();
    const result = await this.#request('payment-methods/instapay/availability', {amount, currency:'EGP'});
    check(typeof result.available === 'boolean' && result.principal_amount === amount &&
      result.currency === 'EGP' && result.payment_environment === this.#mode &&
      Number.isSafeInteger(result.processing_fee_amount) && result.processing_fee_amount >= 0 &&
      result.amount === result.principal_amount + result.processing_fee_amount &&
      Number.isSafeInteger(result.amount) && Array.isArray(result.reasons), 'response');
    if (result.available) {
      const {max_amount: limit = 7_000_000, method = 'instapay', expires_at: expiry} = result;
      check(method === 'instapay' && result.reasons.length === 0 && minor(result.amount) &&
        Number.isSafeInteger(limit) && limit >= result.amount &&
        valid(expiry, /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:\d\d)$/) &&
        Date.parse(expiry) > Date.now(), 'response');
    }
    return result;
  }
  async createPayment({merchant_order_id, amount, success_url, cancel_url, locale = 'en'} = {}) {
    check(valid(merchant_order_id, orderId) && minor(amount) && ['en','ar'].includes(locale), 'input');
    const payload = {
      merchant_order_id, amount, currency:'EGP', locale, payment_methods:['instapay'],
      success_url:returnUrl(success_url), cancel_url:returnUrl(cancel_url),
      metadata:{maestr_workspace:this.#workspace}
    };
    await this.workspace();
    const result = await this.#request('payment-intents', payload, 'maestr:' + merchant_order_id + ':create:v1');
    check(valid(result.id, uuid) && valid(result.payment_reference, reference) &&
      matches(result, {merchant_order_id, amount, workspace_id:this.#workspace}, this.#mode));
    check(result.status === 'pending', 'closed');
    // The buyer's total can change after the availability check.
    const {processing_fee_amount: fee = 0, amount_charged: total} = result;
    check(Number.isSafeInteger(fee) && fee >= 0 && minor(total) && amount + fee === total, 'response');
    const checkout = result.checkout_url;
    const address = origin + '/checkout/' + result.id;
    check(typeof checkout === 'string' && checkout.length <= 4096 && !/[\x00-\x20\x7f#\\]/.test(checkout) &&
      (checkout === address || checkout.startsWith(address + '?')), 'checkout');
    return result;
  }
  async getPayment(id) {
    check(valid(id, uuid), 'input');
    const result = await this.#request('payment-intents/' + id);
    check(result.id === id && result.payment_environment === this.#mode && result.currency === 'EGP' &&
      result.metadata?.maestr_workspace === this.#workspace && valid(result.payment_reference, reference) &&
      minor(result.amount) && valid(result.merchant_order_id, orderId) && states.includes(result.status));
    // Reads are for display and reconciliation. Only creation can authorize a redirect.
    return {...result, checkout_url:null};
  }
  /** Return evidence for an atomic store transaction. Never fulfills an order. */
  async confirmPayment(raw, timestamp, signature, secret, order) {
    const event = verifyWebhook(raw, timestamp, signature, secret);
    check(object(order) && order.workspace_id === this.#workspace && valid(order.merchant_order_id, orderId) &&
      valid(order.payment_intent_id, uuid) && valid(order.payment_reference, reference) && minor(order.amount) &&
      order.currency === 'EGP' && order.environment === this.#mode, 'order');
    order = {...order};
    const data = event.data;
    check(event.type === 'payment.status_changed' && event.environment === this.#mode &&
      event.payment_intent_id === order.payment_intent_id && event.payment_reference === order.payment_reference &&
      data.status === 'success' && data.payment_intent_id === order.payment_intent_id &&
      data.payment_reference === order.payment_reference && data.merchant_order_id === order.merchant_order_id &&
      data.amount === order.amount && data.currency === order.currency &&
      data.metadata?.maestr_workspace === this.#workspace, 'event');
    const payment = await this.getPayment(order.payment_intent_id);
    check(matches(payment, order, this.#mode) && payment.payment_reference === order.payment_reference &&
      payment.status === 'success' && payment.refunded_amount === 0 && payment.pending_refund_amount === 0, 'review');
    return {event_reference:event.event_reference, payment_reference:payment.payment_reference,
      payment_intent_id:payment.id, merchant_order_id:order.merchant_order_id};
  }
}
