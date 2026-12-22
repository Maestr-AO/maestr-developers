# InstaPay by Maestr for Node.js

Review build for Node 22+ with ES modules. From your test app, run `npm install /path/to/libraries/node`. TypeScript users also need the Node types for their runtime.

```js
import { Maestr } from '@maestr/checkout';
const client = new Maestr({
  apiKey: process.env.MAESTR_API_KEY,
  workspaceId: process.env.MAESTR_WORKSPACE_ID,
  environment: 'test',
});
const availability = await client.availability(12535);
```

Call `createPayment` with an authorized order and save the intent ID and reference. Supply the raw Node Buffer, timestamp, signature, separate endpoint secret and stored order to `confirmPayment`. It returns evidence for an atomic database transaction. Use a unique event reference and a unique order fulfillment key. A browser return never confirms payment.

Errors include `code`, optional HTTP `status` and a `retryable` flag. If creation times out, retry the identical request with the original order ID. Keep credentials, responses and checkout URLs out of logs. [Integration guide](https://www.maestr.com/developers/instapay-api/)
