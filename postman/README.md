# One test checkout in Postman

1. Import [the v2.1 collection](maestr.postman_collection.json) and [the blank environment](maestr.postman_environment.json) into a private workspace. Select that environment.
2. Enter your test workspace key as the local, secret value of `maestr_api_key`. Keep its shared value empty. Never export a populated environment, response bodies or checkout URLs.
3. Choose **Run collection** starting at **Verify test workspace**. The following requests use the test check from that run. Sending a later request on its own intentionally skips it.
4. The example checks availability, then creates an EGP 125.35 checkout. An unavailable result stops the flow. A new order reference is generated if the field is blank. To keep generated values between runs, enable the runner’s option to persist local values, or set your own unique `order_reference` first.
5. Open the private `checkout_url` from request 4 on your test device and simulate a payment. The example uses the reserved address `merchant.example`. Set your staging return URLs before the first request to test a real return.
6. Repeat the run with the same order and payload to check the payment and attempts. For a new purchase, clear `order_reference`, `last_order` and `test_payment_id`. Clear all local values after testing.

The collection rejects a live or inactive workspace. The exported files contain no API key, webhook secret, payment token or real checkout session. Use the dashboard to register and test your HTTPS webhook endpoint. The collection cannot confirm an order on behalf of your store.
