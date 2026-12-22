#!/usr/bin/env sh
# Run in a private server shell. Never enable shell tracing with secrets in scope.
set -eu
set +x
fail() { printf '%s\n' "$1" >&2; exit 1; }
[ -n "${MAESTR_API_KEY:-}" ] && [ -n "${MAESTR_WORKSPACE_ID:-}" ] && [ -n "${MAESTR_ORDER_ID:-}" ] || fail 'Set the three server variables.'
key=$MAESTR_API_KEY
unset MAESTR_API_KEY
export LC_ALL=C
case "$key" in *[![:graph:]]*) fail 'Invalid key format.';; esac
case "$MAESTR_ORDER_ID" in *[!A-Za-z0-9_-]*|?|??) fail 'Use a unique order ID.';; esac
[ "$(printf '%s' "$MAESTR_ORDER_ID" | wc -c)" -le 96 ] || fail 'Use an order ID of up to 96 characters.'
base='https://pay.maestr.com/api/v1'
request() {
    # -q disables local curl configuration. The API key goes through stdin.
    code=$(printf 'X-API-Key: %s\n' "$key" | curl -q --silent --show-error --proto '=https' \
        --header @- --header 'Accept: application/json' --connect-timeout 5 --max-time 15 \
        --output "$reply" --write-out '%{http_code}' "$@") || fail 'Network error. Keep the same order ID on retry.'
    case "$code" in 200|201) ;; *) fail 'Request stopped. Check the test workspace and order before retrying.';; esac
}
umask 077
reply=$(mktemp)
trap 'rm -f "$reply"' EXIT
trap 'exit 1' HUP INT TERM
request "$base/merchant"
jq -e --arg id "$MAESTR_WORKSPACE_ID" '.id == $id and .is_active == true and
    .payment_environment == "test" and .currency == "EGP" and
    (.allowed_payment_methods | type == "array" and index("instapay") != null)' "$reply" >/dev/null ||
    fail 'Choose an active EGP test workspace with InstaPay by Maestr enabled.'
request "$base/payment-methods/instapay/availability" --header 'Content-Type: application/json' \
    --data-binary '{"amount":12535,"currency":"EGP"}'
jq -e '
    def whole: type == "number" and . >= 0 and floor == .;
    .payment_environment == "test" and .method == "instapay" and
    .currency == "EGP" and .principal_amount == 12535 and .available == true and .reasons == [] and
    (.processing_fee_amount | whole) and (.max_amount | whole) and
    .amount == (.principal_amount + .processing_fee_amount) and
    .amount <= .max_amount and .amount <= 7000000 and
    (.expires_at | sub("(\\.[0-9]+)?(Z|\\+00:00)$"; "Z") | fromdateiso8601) > now' \
    "$reply" >/dev/null || fail 'Checkout is unavailable. No payment was requested.'
payload=$(jq -cn --arg id "$MAESTR_ORDER_ID" --arg workspace "$MAESTR_WORKSPACE_ID" '{
    merchant_order_id:$id,amount:12535,currency:"EGP",locale:"en",payment_methods:["instapay"],
    metadata:{maestr_workspace:$workspace},
    success_url:("https://merchant.example/orders/"+$id),cancel_url:("https://merchant.example/orders/"+$id)
}')
request "$base/payment-intents" --header 'Content-Type: application/json' \
    --header "Idempotency-Key: maestr:$MAESTR_ORDER_ID:create:v1" --data-binary "$payload"
jq -e --arg id "$MAESTR_ORDER_ID" --arg workspace "$MAESTR_WORKSPACE_ID" '
    select(.payment_environment == "test" and .amount == 12535 and .currency == "EGP" and
        .merchant_order_id == $id and .metadata.maestr_workspace == $workspace and
        .payment_methods == ["instapay"] and .id and .payment_reference and
        (.status != "pending" or
          ((.processing_fee_amount | type == "number" and . >= 0 and floor == .) and
           .amount_charged == (.amount + .processing_fee_amount) and .amount_charged <= 7000000))) |
    {merchant_order_id, payment_reference, id, status, amount, currency}' "$reply" ||
    fail 'Response did not match. Keep the order pending.'
