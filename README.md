# Maestr Developers

Use **InstaPay by Maestr** to take one-time payments in Egyptian pounds. Start with a [Postman checkout](postman/README.md), integrate a [server example](samples/README.md) and [confirm an order](docs/confirmation.md) after a signed webhook.

Install the [Python preview](https://pypi.org/project/maestr/0.1.0a1/) from PyPI in a virtual environment.

```sh
python -m pip install maestr==0.1.0a1
```

Import it as `maestr_checkout`.

[PHP](libraries/php/README.md)

```sh
composer require maestr/checkout:0.1.0-alpha1
```

[Laravel](libraries/laravel/README.md)

```sh
composer require maestr/checkout:0.1.0-alpha1 maestr/laravel:0.1.0-alpha1
```

[Node.js 22+](libraries/node/README.md) · [npm preview](https://www.npmjs.com/package/@maestr/checkout/v/0.1.0-preview.1)

```sh
npm install @maestr/checkout
```

The [MIT licence](LICENSE) applies to the files here. The Maestr platform code stays private.

## Start with a simulated purchase

1. [Create an account](https://pay.maestr.com/signup) with Google and set up a Test workspace, or select an existing Test workspace with InstaPay by Maestr enabled. Use a separate staging store with its email, delivery, tickets and accounting integrations in test mode.
2. Choose [Postman](postman/README.md) or a [server example](samples/README.md). The Postman and cURL examples use **EGP 125.35**, or **12,535 piastres**. In your own server integration, load the price from the order database.
3. For a store integration, register a public HTTPS endpoint in Webhooks before creating the payment. Keep its signing secret separate from the API key. Send a test notification and verify its signature. The Postman and cURL examples can check the API without an endpoint.
4. Create a payment and save its ID and reference with your order before redirecting the buyer. Treat the checkout URL as a private token. In the simulator, choose a test outcome. Never send money during these checks.
5. Confirm an order only after verifying the [payment notification](docs/confirmation.md) and checking the payment against your order. Returning to the store only displays the current status.

Check availability before creating a payment. The buyer’s total includes any processing fee and must fit the current transfer limit. To confirm the order, compare its original amount and currency with the signed notification and a fresh payment lookup. See [how to confirm an order once](docs/confirmation.md).

| Server | Package | Example |
| --- | --- | --- |
| Node.js 22+ and TypeScript | [Node library](libraries/node/README.md) | [Checkout and confirmation](samples/node.mjs) |
| Python 3.10+ | [Python library](libraries/python/README.md) | [Checkout and confirmation](samples/python_example.py) |
| PHP 8.2+ with cURL | [PHP library](libraries/php/README.md) | [Checkout and confirmation](samples/php.php) |
| Laravel 12 or 13 | [Laravel provider](libraries/laravel/README.md) | [Request adapter](samples/laravel.php) |
| Shell, cURL and jq | No SDK | [Test checkout](samples/curl/test-checkout.sh) |

[Product overview](https://www.maestr.com/instapay/) · [Developer guide](https://www.maestr.com/developers/instapay-api/) · [Account support](mailto:support@maestr.com)

## Merchant API

The [OpenAPI 3.1 document](api/openapi.json) covers 41 paths and 49 operations for general merchant integrations. This snapshot is based on the [API definition](https://pay.maestr.com/openapi.json) from 22 December 2026 and was updated on 29 December 2026 to exclude withdrawn operations and merchant-specific fields. The API origin is `https://pay.maestr.com`. Merchant requests use `X-API-Key`. Always keep the key on your server. The examples cover one-time InstaPay payments. The API definition covers additional operations.

See [the local checks](tests/README.md) and [changes](CHANGELOG.md).

## Getting help

Open an issue in this repository for a reproducible problem with the examples. For account questions, email [support@maestr.com](mailto:support@maestr.com). Leave credentials, customer details, request bodies and checkout links out of issues and screenshots.

---

# مطورو Maestr

استخدم خدمة **إنستاباي من Maestr** لقبول المدفوعات بالجنيه المصري. ابدأ [بتجربة عملية دفع في Postman](postman/README.md)، ثم اختر [مثالًا يناسب خادمك](samples/README.md). [أكّد الطلب](docs/confirmation.md) بعد التحقق من توقيع الإشعار ومطابقة بيانات الدفع مع الطلب. عودة العميل إلى المتجر وحدها لا تؤكد الدفع.

[أنشئ حسابًا](https://pay.maestr.com/signup?lang=ar) باستخدام Google وأنشئ مساحة عمل تجريبية، أو اختر مساحة عمل تجريبية مفعّلًا فيها إنستاباي من Maestr. قبل إنشاء دفعة من متجرك، سجّل رابط استقبال الإشعارات عبر HTTPS وتحقّق من توقيع إشعار تجريبي. اختر النتيجة في محاكي الدفع من دون تحويل أي أموال.

لتثبيت [الإصدار التجريبي لمكتبة Python](https://pypi.org/project/maestr/0.1.0a1/) من PyPI، شغّل الأمر التالي في بيئة افتراضية.

```sh
python -m pip install maestr==0.1.0a1
```

استخدم الاسم `maestr_checkout` عند استيراد المكتبة.

[PHP](libraries/php/README.md)

```sh
composer require maestr/checkout:0.1.0-alpha1
```

[Laravel](libraries/laravel/README.md)

```sh
composer require maestr/checkout:0.1.0-alpha1 maestr/laravel:0.1.0-alpha1
```

لتثبيت [الإصدار التجريبي لمكتبة Node.js](libraries/node/README.md) من [npm](https://www.npmjs.com/package/@maestr/checkout/v/0.1.0-preview.1)، استخدم Node.js 22 أو أحدث وشغّل الأمر التالي في مجلد مشروعك.

```sh
npm install @maestr/checkout
```

كل ما في المستودع متاح بموجب [رخصة MIT](LICENSE). وتبقى شيفرة منصة Maestr خاصة.

للمساعدة في الأمثلة، افتح بلاغًا في هذا المستودع. للاستفسار عن حسابك، راسلنا على [support@maestr.com](mailto:support@maestr.com). لا تشارك مفاتيح الوصول أو بيانات العملاء أو روابط الدفع في البلاغات أو لقطات الشاشة.
