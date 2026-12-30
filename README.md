# Maestr Developers

Use **InstaPay by Maestr** to take one-time payments in Egyptian pounds. Start with a [Postman checkout](postman/README.md), integrate a [server example](samples/README.md) and [confirm an order](docs/confirmation.md) after a signed webhook.

## About Maestr

**Maestr is a licensed Egyptian payment company. It gives businesses one integration to the ways Egypt pays.**

Maestr is licensed by the Central Bank of Egypt as a payment service provider, a payment facilitator and a technical payment aggregator. It has been in licensed operation since 2021. Its clients include Jumia, valU, Aman and MTI University.

### What Maestr connects

- Cards: Visa, Mastercard and Meeza
- InstaPay by Maestr
- Meeza digital wallets
- Instalments from licensed consumer finance providers

Maestr connects, routes, processes and reports. Regulated third parties provide any financing.

### InstaPay by Maestr

InstaPay by Maestr has taken payments for businesses since September 2026. The customer sees the exact amount and pays in the InstaPay app, from any account in Egypt connected through InstaPay. Maestr matches the transfer to its order against the bank record, then confirms it to your system. One transfer can be up to EGP 70,000, including any fee the payer bears. There is no setup fee and no monthly fee.

You can start with a payment link, a hosted checkout in English and Arabic, or the API. The code in these repositories covers one-time InstaPay payments.

### Security and registration

Maestr holds a PCI DSS v4.0.1 certificate of compliance as a service provider, issued by SISA on 30 October 2026 and valid until 29 October 2027. Maestr is the trading name of Jumia Electronic Payment Services, commercial registration 159570, New Cairo, Egypt.

### A note on names

InstaPay is the app of Egypt’s Instant Payment Network, operated by the Egyptian Banks Company and supervised by the Central Bank of Egypt. InstaPay by Maestr is the acceptance service Maestr provides to businesses on that network. Maestr is a separate company and does not speak for InstaPay.

[Website](https://maestr.com/) · [Create an account](https://pay.maestr.com/signup) · [Developer pages](https://maestr.com/developers/) · [Pricing](https://maestr.com/pricing/) · [support@maestr.com](mailto:support@maestr.com)

## Install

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

### Odoo

If your store runs on Odoo, install the [Maestr module from Odoo Apps](https://apps.odoo.com/apps/modules/20.0/payment_maestr) instead of writing an integration. It adds InstaPay by Maestr to Odoo 18, 19 and 20 on your own server. Odoo Online does not support it. The [Odoo guide](https://maestr.com/integrations/odoo/) covers setup and testing.

[Product overview](https://www.maestr.com/instapay/) · [Developer guide](https://www.maestr.com/developers/instapay-api/) · [Account support](mailto:support@maestr.com)

## Open the checkout

To open the checkout, send the buyer to the `checkout_url`. For live InstaPay orders on your website, use the Pay button from the [InstaPay guide](https://pay.maestr.com/docs/instapay#instapay-pay-button). On an iPhone, in Chrome, Firefox, Edge or Opera, the button opens the checkout in Safari. In other browsers it works as an ordinary link. In test mode, use the ordinary link.

## Go live

Testing is open to everyone. Live payments need Maestr’s review of your documents, then activation by Maestr. Individuals without a commercial register can apply, for InstaPay only.

## Merchant API

The [OpenAPI 3.1 document](api/openapi.json) covers 41 paths and 49 operations for general merchant integrations. This snapshot is based on the [API definition](https://pay.maestr.com/openapi.json) from 22 December 2026 and was updated on 29 December 2026 to exclude withdrawn operations and merchant-specific fields. The API origin is `https://pay.maestr.com`. Merchant requests use `X-API-Key`. Always keep the key on your server. The examples cover one-time InstaPay payments. The API definition covers additional operations.

See [the local checks](tests/README.md) and [changes](CHANGELOG.md).

## Getting help

Open an issue in this repository for a reproducible problem with the examples. For account questions, email [support@maestr.com](mailto:support@maestr.com). Leave credentials, customer details, request bodies and checkout links out of issues and screenshots.

---

# مطورو Maestr

استخدم خدمة **إنستاباي من Maestr** لقبول المدفوعات بالجنيه المصري. ابدأ [بتجربة عملية دفع في Postman](postman/README.md)، ثم اختر [مثالًا يناسب خادمك](samples/README.md). [أكّد الطلب](docs/confirmation.md) بعد التحقق من توقيع الإشعار ومطابقة بيانات الدفع مع الطلب. عودة العميل إلى المتجر وحدها لا تؤكد الدفع.

## من هي Maestr

**‏Maestr شركة مدفوعات مصرية مرخّصة، تتيح للشركات ربطًا واحدًا بوسائل الدفع في مصر.**

‏Maestr مرخّصة من البنك المركزي المصري كمقدم خدمات الدفع، وميسر عمليات الدفع، ومقدم الخدمات التكنولوجية للمدفوعات. وتعمل بترخيص منذ 2021. ومن عملائها جوميا وڤاليو وأمان وجامعة MTI.

### وسائل الدفع التي تربطها Maestr

- البطاقات: فيزا وماستركارد وميزة
- إنستاباي من Maestr
- محافظ ميزة الرقمية
- التقسيط من شركات تمويل استهلاكي مرخّصة

‏Maestr تربط وتوجّه وتعالج وتصدر التقارير. أما التمويل فتقدمه جهات مرخّصة أخرى.

### إنستاباي من Maestr

يقبل إنستاباي من Maestr المدفوعات للشركات منذ سبتمبر 2026. يرى العميل المبلغ المطلوب بالضبط ويدفع من تطبيق إنستاباي، من أي حساب في مصر متصل بإنستاباي. تطابق Maestr التحويل مع طلبه في سجل البنك، ثم تؤكده لنظامك. يصل التحويل الواحد إلى 70,000 جنيه، شاملة أي رسوم يتحملها الدافع. بلا رسوم تأسيس وبلا رسوم شهرية.

يمكنك أن تبدأ برابط دفع، أو بصفحة دفع مستضافة بالعربية والإنجليزية، أو عبر API. ويغطي الكود في هذه المستودعات دفعات إنستاباي التي تُسدَّد مرة واحدة.

### الأمان والتسجيل

تحمل Maestr شهادة امتثال لمعيار PCI DSS v4.0.1 كمقدّم خدمة. أصدرتها SISA في 30 أكتوبر 2026، وتسري حتى 29 أكتوبر 2027. وMaestr هو الاسم التجاري لشركة جوميا لخدمات الدفع الالكتروني، سجل تجاري رقم 159570، القاهرة الجديدة، مصر.

### توضيح للأسماء

إنستاباي هو تطبيق شبكة المدفوعات اللحظية في مصر. تشغّل الشبكة والتطبيق شركة بنوك مصر تحت إشراف البنك المركزي المصري. أما إنستاباي من Maestr فهي خدمة القبول التي تقدمها Maestr للشركات على هذه الشبكة. وشركة Maestr مستقلة، ولا تتحدث باسم إنستاباي.

[الموقع](https://maestr.com/ar/) · [أنشئ حسابًا](https://pay.maestr.com/signup?lang=ar) · [صفحات المطوّرين](https://maestr.com/ar/developers/) · [الأسعار](https://maestr.com/ar/pricing/) · [support@maestr.com](mailto:support@maestr.com)

## التثبيت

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

## ابدأ بعملية شراء تجريبية

1. [أنشئ حسابًا](https://pay.maestr.com/signup?lang=ar) باستخدام Google وأنشئ مساحة عمل تجريبية، أو اختر مساحة عمل تجريبية مفعّلًا فيها إنستاباي من Maestr. استخدم متجرًا منفصلًا للاختبار، واجعل البريد والتوصيل والتذاكر والمحاسبة فيه على وضع الاختبار.
2. اختر [Postman](postman/README.md) أو [مثالًا للخادم](samples/README.md). تستخدم أمثلة Postman وcURL مبلغ **125.35 جنيه**، أي **12,535 قرشًا**. وفي الربط على خادمك، اقرأ السعر من قاعدة بيانات الطلبات.
3. لربط متجرك، سجّل رابطًا عامًا عبر HTTPS لاستقبال الإشعارات في صفحة إشعارات الويب قبل إنشاء الدفعة. احتفظ بسر التوقيع منفصلًا عن مفتاح API. أرسل إشعارًا تجريبيًا وتحقّق من توقيعه. ويمكن لأمثلة Postman وcURL اختبار الـ API من دون هذا الرابط.
4. أنشئ الدفعة واحفظ معرّفها ومرجعها مع الطلب قبل توجيه العميل. تعامل مع رابط صفحة الدفع كرمز سري. اختر النتيجة في محاكي الدفع، ولا تحوّل أي أموال أثناء هذه التجارب.
5. لا تؤكد الطلب إلا بعد التحقق من [إشعار الدفع](docs/confirmation.md) ومطابقة الدفعة مع طلبك. عودة العميل إلى المتجر تعرض الحالة الحالية فقط.

تحقّق من إتاحة الدفع قبل إنشاء الدفعة. يشمل إجمالي ما يدفعه العميل أي رسوم معالجة، ويجب ألا يتجاوز حد التحويل الحالي. ولتأكيد الطلب، قارن مبلغه الأصلي وعملته بالإشعار الموقّع وباستعلام جديد عن الدفعة. راجع [كيف تؤكد الطلب مرة واحدة](docs/confirmation.md).

| الخادم | المكتبة | المثال |
| --- | --- | --- |
| Node.js 22 أو أحدث وTypeScript | [مكتبة Node](libraries/node/README.md) | [الدفع والتأكيد](samples/node.mjs) |
| Python 3.10 أو أحدث | [مكتبة Python](libraries/python/README.md) | [الدفع والتأكيد](samples/python_example.py) |
| PHP 8.2 أو أحدث مع cURL | [مكتبة PHP](libraries/php/README.md) | [الدفع والتأكيد](samples/php.php) |
| Laravel 12 أو 13 | [مزوّد Laravel](libraries/laravel/README.md) | [معالجة الطلبات](samples/laravel.php) |
| Shell وcURL وjq | من دون مكتبة | [دفعة تجريبية](samples/curl/test-checkout.sh) |

### متاجر Odoo

إذا كان متجرك يعمل على Odoo، فثبّت [إضافة Maestr من Odoo Apps](https://apps.odoo.com/apps/modules/20.0/payment_maestr) بدلًا من كتابة الربط بنفسك. تضيف إنستاباي من Maestr إلى Odoo 18 و19 و20 على خادمك الخاص. ولا يدعم Odoo Online هذه الإضافة. يشرح [دليل Odoo](https://maestr.com/ar/integrations/odoo/) الإعداد والاختبار.

[نظرة على الخدمة](https://maestr.com/ar/instapay/) · [دليل المطوّرين](https://maestr.com/ar/developers/instapay-api/) · [دعم الحسابات](mailto:support@maestr.com)

## افتح صفحة الدفع

لفتح صفحة الدفع، وجّه العميل إلى الرابط `checkout_url`. وفي طلبات إنستاباي الفعلية على موقعك، استخدم زر الدفع من [دليل إنستاباي](https://pay.maestr.com/docs/instapay#instapay-pay-button). على iPhone، في متصفحات Chrome وFirefox وEdge وOpera، يفتح الزر صفحة الدفع في Safari. وفي المتصفحات الأخرى يعمل كرابط عادي. وفي بيئة الاختبار، استخدم الرابط العادي.

## التشغيل الفعلي

الاختبار متاح للجميع. أما المدفوعات الفعلية فتحتاج إلى مراجعة Maestr لمستنداتك ثم تفعيلها من Maestr. ويمكن للأفراد من دون سجل تجاري التقديم، لقبول إنستاباي فقط.

## واجهة برمجة التجار

يغطي [ملف OpenAPI 3.1](api/openapi.json) عدد 41 مسارًا و49 عملية للربط العام مع التجار. تستند هذه النسخة إلى [تعريف الـ API](https://pay.maestr.com/openapi.json) بتاريخ 22 ديسمبر 2026، وحُدّثت في 29 ديسمبر 2026 لاستبعاد العمليات المسحوبة والحقول الخاصة بتجار بعينهم. عنوان الـ API هو `https://pay.maestr.com`، وتستخدم طلبات التجار `X-API-Key`. احتفظ بالمفتاح على خادمك دائمًا. تغطي الأمثلة دفعات إنستاباي التي تُسدَّد مرة واحدة، ويغطي تعريف الـ API عمليات أخرى.

راجع [الاختبارات المحلية](tests/README.md) و[التغييرات](CHANGELOG.md).

## المساعدة والرخصة

كل ما في المستودع متاح بموجب [رخصة MIT](LICENSE). وتبقى شيفرة منصة Maestr خاصة.

للمساعدة في الأمثلة، افتح بلاغًا في هذا المستودع. للاستفسار عن حسابك، راسلنا على [support@maestr.com](mailto:support@maestr.com). لا تشارك مفاتيح الوصول أو بيانات العملاء أو روابط الدفع في البلاغات أو لقطات الشاشة.
