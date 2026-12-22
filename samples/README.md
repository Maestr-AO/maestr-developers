# Run the server examples

For Python, run `python -m pip install maestr==0.1.0a1` in a virtual environment. For other runtimes, follow the installation instructions in the corresponding library README. These small adapters accept an authorized order from your application. Only the cURL example runs a standalone test. Supply a test API key, the expected workspace ID and a separate webhook signing secret from your server’s secret manager. No example requires pasting a credential in a browser.

| Variable | Meaning |
| --- | --- |
| `MAESTR_API_KEY` | Server key for one test workspace |
| `MAESTR_WORKSPACE_ID` | The expected ID from your workspace, verified against the merchant API |
| `MAESTR_WEBHOOK_SECRET` | Secret shown when creating the HTTPS webhook endpoint |
| `MAESTR_ORDER_ID` | Unique test order ID for the shell example |

Use a checkout input with `merchant_order_id`, `amount`, `success_url`, `cancel_url` and optional `locale` set to `en` or `ar`. The fixed currency is EGP. Pass only values loaded from your order database and your server configuration.

[Save the payment identity with the order](../docs/confirmation.md) before redirecting. The callback examples return verified evidence for your own transactional order handler. They do not issue tickets, send emails or grant purchases.

The [SQLite receipt handler](fulfillment.py) shows how to use a signed proof with a database. See the [test instructions](../tests/README.md) to exercise competing deliveries and a failed queue write.

For the shell example, use `sh samples/curl/test-checkout.sh`. The script prints identifiers and status and leaves out the private checkout URL. To inspect that URL interactively, use the [Postman walkthrough](../postman/README.md).
