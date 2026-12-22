import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createHmac,randomBytes,randomUUID} from 'node:crypto';
import {Maestr,MaestrError,verifyWebhook} from '../index.js';

const id = randomUUID();
const key = randomBytes(20).toString('hex');
const secret = randomBytes(32).toString('hex');
const workspace = {id:'store',payment_environment:'test',is_active:true,currency:'EGP',allowed_payment_methods:['instapay']};
const input = {merchant_order_id:'test-123',amount:12535,success_url:'https://store.example/done',cancel_url:'https://store.example/back'};
const payment = {...input,id,amount_charged:input.amount,metadata:{maestr_workspace:workspace.id},payment_environment:'test',
  currency:'EGP',payment_reference:'MSTR-20261201-123456ABCDEF',status:'pending',payment_methods:['instapay'],
  checkout_url:'https://pay.maestr.com/checkout/'+id,refunded_amount:0,pending_refund_amount:0};
const order = {merchant_order_id:input.merchant_order_id,amount:input.amount,currency:'EGP',payment_intent_id:id,
  payment_reference:payment.payment_reference,environment:'test',workspace_id:'store'};
const event = {source:'maestr',event_reference:'MWE-20261201-F0A1B2C3D4E5',id:'MWE-20261201-F0A1B2C3D4E5',
  type:'payment.status_changed',environment:'test',livemode:false,payment_reference:payment.payment_reference,payment_intent_id:id,
  data:{payment_intent_id:id,payment_reference:payment.payment_reference,merchant_order_id:order.merchant_order_id,amount:12535,
    currency:'EGP',status:'success',metadata:payment.metadata}};
const sdk = new Maestr({apiKey:key,workspaceId:workspace.id});
const code = code => e => e instanceof MaestrError && e.code === code;
function signed(e=event,shift=0) {
  const t = String(Math.floor(Date.now()/1000)+shift);
  const b = Buffer.from(JSON.stringify(e));
  return [b,t,'sha256='+createHmac('sha256',secret).update(t+'.').update(b).digest('hex'),secret];
}
function fake(t,...items) {
  const calls=[];
  t.mock.method(globalThis,'fetch',async (url,options)=>{
    calls.push([url,options]);
    const item=items.shift();
    if(item instanceof Error)throw item;
    return item instanceof Response?item:Response.json(item);
  });
  return calls;
}
test('credentials never serialize',()=>assert.equal(JSON.stringify(sdk),'{}'));
test('retries preserve the request, price and idempotency key',async t=>{
  const calls=fake(t,workspace,payment,workspace,payment);
  assert.equal((await sdk.createPayment(input)).id,(await sdk.createPayment(input)).id);
  const p=calls[1][1];assert.equal(p.redirect,'manual');assert.equal(p.headers['X-API-Key'],key);
  assert.equal(p.headers['Idempotency-Key'],'maestr:test-123:create:v1');
  assert.equal(p.body,calls[3][1].body);assert.equal(JSON.parse(p.body).amount,12535);
});
for(const edit of [{amount:0},{amount:true},{amount:1.25},{amount:7000001},{merchant_order_id:'one\ntwo'},{locale:'xx'},{cancel_url:'javascript:bad'},{success_url:'https://user:pass@shop.example'}]){
  test('input rejected '+JSON.stringify(edit),async t=>{
    const calls=fake(t);await assert.rejects(sdk.createPayment({...input,...edit}),code('input'));assert.equal(calls.length,0);
  });
}
const quote = {available:true,payment_environment:'test',principal_amount:12535,amount:12635,
  processing_fee_amount:100,currency:'EGP',method:'instapay',max_amount:7_000_000,reasons:[],
  expires_at: new Date(Date.now()+60000).toISOString()};
test('admit a current quote and an exact-limit transfer', async t => {
  const exact = {...payment, processing_fee_amount:100, amount:6_999_900, amount_charged:7_000_000};
  fake(t,workspace,quote,workspace,exact);
  assert.equal((await sdk.availability(12535)).amount,12635);
  assert.equal((await sdk.createPayment({...input,amount:exact.amount})).amount_charged,7_000_000);
});
for (const change of [{max_amount:12634},{max_amount:null},{method:'card'},{reasons:['outside_hours']},
    {expires_at:'2001-01-01T00:00:00Z'},{expires_at:'later'},{expires_at:null}]) {
  test('do not trust a stale or contradictory quote '+JSON.stringify(change), async t => {
    fake(t,workspace,{...quote,...change});
    await assert.rejects(sdk.availability(12535),code('response'));
  });
}
for (const change of [{amount_charged:12536},{amount_charged:null},{processing_fee_amount:null},
    {processing_fee_amount:-1,amount_charged:12534},{processing_fee_amount:'0'},
    {amount:6_999_900,processing_fee_amount:101,amount_charged:7_000_001}]) {
  test('do not offer a checkout with inconsistent fees '+JSON.stringify(change), async t => {
    fake(t,workspace,{...payment,...change});
    await assert.rejects(sdk.createPayment({...input,amount:change.amount??input.amount}),code('response'));
  });
}
test('fee-inclusive total is separate from the principal',async t=>{
  fake(t,workspace,{amount:12635,principal_amount:12535,processing_fee_amount:100,payment_environment:'test',currency:'EGP',available:false,reasons:['outside_hours']});
  assert.equal((await sdk.availability(12535)).available,false);
});
for(const edit of [{id:'foreign'},{payment_environment:'live'},{is_active:false},{allowed_payment_methods:[]}]){
  test('workspace rejected '+JSON.stringify(edit),async t=>{
    const calls=fake(t,{...workspace,...edit});await assert.rejects(sdk.createPayment(input),code('workspace'));assert.equal(calls.length,1);
  });
}
for(const [item,reason] of [[new Response('private',{status:302}),'http'],[new Response('private',{status:503}),'http'],
  [new Response('not JSON'),'response'],[new Response('x'.repeat(1_048_577)),'response'],[new Error('private'),'network']]){
  test('safe failure '+reason+' '+String(item.status),async t=>{
    fake(t,item);await assert.rejects(sdk.workspace(),e=>code(reason)(e)&&!e.message.includes('private'));
  });
}
test('refuse a foreign checkout URL',async t=>{
  fake(t,workspace,{...payment,checkout_url:'https://foreign.invalid/checkout/'+id});
  await assert.rejects(sdk.createPayment(input),code('checkout'));
});
test('status reads do not expose a checkout URL',async t=>{
  fake(t,payment,{...payment,checkout_url:'https://foreign.invalid/'});
  assert.equal((await sdk.getPayment(id)).checkout_url,null);
  assert.equal((await sdk.getPayment(id)).checkout_url,null);
});
test('do not compare a changed amount to an earlier signed event',async t=>{
  const stored={...order};
  fake(t,{...payment,status:'success',amount:12536});
  const proof=sdk.confirmPayment(...signed(),stored);
  stored.amount=12536;
  await assert.rejects(proof,code('review'));
});
test('fail signatures before fetching status',async t=>{
  const calls=fake(t);const [b,stamp,sig]=signed();
  for(const vector of [[b,stamp,sig,'wrong'],[Buffer.concat([b,Buffer.from(' ')]),stamp,sig,secret],
    [b,stamp,sig+'\n',secret],[b,stamp,'',secret],signed(event,-325),signed(event,380)])
    await assert.rejects(sdk.confirmPayment(...vector,order),code('signature'));
  assert.equal(calls.length,0);
});
test('signed endpoint probes and unrelated events do not confirm',async t=>{
  const calls=fake(t);
  for(const edit of [{type:'endpoint.test'},{environment:'live',livemode:true},{payment_reference:'other'},
    {data:{...event.data,status:'failed'}},{data:{...event.data,currency:'USD'}},{data:{...event.data,amount:12536}},
    {data:{...event.data,metadata:{maestr_workspace:'different'}}}]){
    await assert.rejects(sdk.confirmPayment(...signed({...event,...edit}),order));
  }
  assert.equal(calls.length,0);
});
for(const edit of [{status:'pending'},{status:'refunded'},{amount:12536},{currency:'USD'},{refunded_amount:5},{pending_refund_amount:50},{refunded_amount:null},{payment_methods:['card']}]){
  test('current payment requires review '+JSON.stringify(edit),async t=>{
    fake(t,{...payment,status:'success',...edit});
    await assert.rejects(sdk.confirmPayment(...signed(),order),MaestrError);
  });
}
test('valid redelivery has stable identifiers for database deduplication',async t=>{
  const settled={...payment,status:'success'};fake(t,settled,settled);
  const first=await sdk.confirmPayment(...signed(),order);
  assert.deepEqual(first,await sdk.confirmPayment(...signed(),order));
  assert.equal(first.event_reference,verifyWebhook(...signed()).event_reference);
});
