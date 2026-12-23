# InstaPay by Maestr for Node.js

Use Node.js 22 or later with ES modules. Install the [npm preview](https://www.npmjs.com/package/@maestr/checkout/v/0.1.0-preview.1) in your server project using the exact version below.

```sh
npm install @maestr/checkout@0.1.0-preview.1
```

If you use TypeScript, install the `@types/node` version that matches your runtime.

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

## تثبيت مكتبة Node.js

استخدم Node.js 22 أو أحدث مع وحدات ES. لتثبيت الإصدار التجريبي من npm، شغّل الأمر التالي في مجلد مشروع الخادم مع تحديد رقم الإصدار.

```sh
npm install @maestr/checkout@0.1.0-preview.1
```

إذا كنت تستخدم TypeScript، فثبّت الإصدار المناسب من `@types/node` لإصدار Node.js لديك. استخدم بيانات مساحة العمل التجريبية في المثال أعلاه، واحتفظ بمفتاح واجهة البرمجة على الخادم. لا تعتبر عودة العميل إلى المتجر تأكيدًا للدفع. تحقّق من توقيع الإشعار وطابق بيانات الدفع مع الطلب قبل تنفيذه.
