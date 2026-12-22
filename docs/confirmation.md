# Confirm an order once

## Store the original order

Use a unique merchant order ID for every purchase in the workspace. These helpers accept 3–96 ASCII letters, digits, hyphens or underscores. Use a stable store prefix if you share a workspace across shops. Store the order and its price in integer piastres before calling the API. Use server-controlled HTTPS return URLs.

When the order is unchanged, retry the identical creation request with the same ID. A timeout can occur after the payment has been created. Changing the price or generating another ID during recovery could leave two payments open. Check the previous attempt first.

Save these fields with the order before sending the browser to the private checkout URL.

| Stored field | Source |
| --- | --- |
| `workspace_id`, `environment` | Your store configuration, scoped to the merchant |
| `merchant_order_id`, `amount`, `currency` | Your authorized order, principal in piastres and EGP |
| `payment_intent_id`, `payment_reference` | The create response’s `id` and `payment_reference` |

Only payment creation returns a usable checkout URL. Status reads in these libraries set `checkout_url` to null. A status response can inform a customer or help investigate a payment. It cannot authorize a new redirect or mark an order paid.

For a new order, check availability with the current principal immediately before creating checkout. Stop if the method is unavailable or the quote has expired. The EGP 70,000 limit applies to the total including customer fees. The clients recheck that total when Maestr returns a pending payment. On a mismatch, keep the order unpaid and check its original reference before starting another checkout.

Use the principal to confirm the order. A customer-paid fee can increase the total charged. The sample libraries set `metadata.maestr_workspace` to bind an intent to the configured store. They deliberately reject older intents that lack this field.

## Receive a notification

1. Configure a dedicated endpoint and signing secret for the workspace. Read the original request bytes and single values for `X-Maestr-Timestamp` and `X-Maestr-Signature`. Do not reserialize JSON or log these values.
2. Verify the signature and five-minute clock window before trusting fields. A verified `endpoint.test` is a setup check only. Acknowledge probes without touching orders. Ignore unrelated events. A failed attempt can leave a payment pending.
3. Only consider `payment.status_changed` with `data.status` equal to `success`. Find the previously saved order by workspace, mode and payment ID. Give its stored fields to the SDK. It verifies the event again and reads current payment state. Never construct the expected order from the webhook.
4. Use a database transaction. Lock the order, recheck its original amount, currency, method, references and unpaid state. Enforce a unique event reference per workspace and environment. Use a unique payment ID and an order-specific fulfillment key as well. The same payment can receive two different events.
5. In that transaction, record the verified receipt, change the order once and queue fulfillment with a unique key. Commit before acknowledging with 2xx. Already handled events get 2xx without another delivery. Run fulfillment from a durable outbox. A fulfilled order cannot be reopened by a late event.

For an asynchronous handler, persist the verified event at receipt time before acknowledging. In a delayed worker, read trusted stored evidence and recheck current payment and order state. A worker cannot use an expired original timestamp with the synchronous helper. Never reset the timestamp to make an old event pass.

### Try the transaction locally

The [Python and SQLite example](../samples/fulfillment.py) stores the signed event reference, updates the order and queues a single fulfillment in one transaction. Run the [concurrency and rollback tests](../tests/README.md) without credentials. The example stops at a queue entry. The worker that delivers goods must also use the order’s unique fulfillment key so retrying a job is safe.

## If something goes wrong

| Situation | Response |
| --- | --- |
| Invalid signature or stale timestamp | Reject without granting access. Verify clock, endpoint and secret. |
| Wrong workspace, amount, currency, payment ID or order | Hold the order for review. Never move funds automatically. |
| Cancelled order, refund or pending refund | Keep the existing state and review the original payment. |
| Unexpected HTTP status, rate limit or network problem | Keep the order pending. On HTTP 429, honor Retry-After when provided. Otherwise use increasing delays with a limit. Retry transient errors with the same request identity. Return a retryable error if the signed receipt has not been saved. |
| Customer returns before delivery | Show pending status. Let the customer refresh. Do not prompt for a second transfer. |
| Duplicate or delayed event | Check the stored receipt and order. Do not dispatch fulfillment again. |

A verified proof is a result for the store to persist. The library has no access to your order database and cannot enforce your database constraints.
