import {Maestr, verifyWebhook} from '@maestr/checkout';

const client = new Maestr({
  apiKey: process.env.MAESTR_API_KEY,
  workspaceId: process.env.MAESTR_WORKSPACE_ID,
  environment: 'test',
});

export async function start(storedOrder) {
  const quote = await client.availability(storedOrder.amount);
  if (!quote.available) return {available: false, reasons: quote.reasons};
  const payment = await client.createPayment(storedOrder);
  return {available: true, payment}; // Persist the identity before handing checkout_url to the buyer.
}

export async function notification(raw, timestamp, signature, findStoredOrder) {
  const secret = process.env.MAESTR_WEBHOOK_SECRET;
  const event = verifyWebhook(raw, timestamp, signature, secret);
  if (event.type !== 'payment.status_changed' || event.data.status !== 'success') return null;
  const order = await findStoredOrder(process.env.MAESTR_WORKSPACE_ID, 'test', event.payment_intent_id);
  return client.confirmPayment(raw, timestamp, signature, secret, order);
}
