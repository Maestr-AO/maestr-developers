"""Test workspace adapter. Call these functions from your server."""
import os

from maestr_checkout import Maestr, verify_webhook

workspace = os.environ["MAESTR_WORKSPACE_ID"]
client = Maestr(api_key=os.environ["MAESTR_API_KEY"], workspace_id=workspace, environment="test")


def start(stored_order):
    quote = client.availability(stored_order["amount"])
    if not quote["available"]:
        return {"available": False, "reasons": quote["reasons"]}
    # Persist the returned identity before giving the checkout URL to the buyer.
    return {"available": True, "payment": client.create_payment(**stored_order)}


def notification(raw, timestamp, signature, find_stored_order):
    secret = os.environ["MAESTR_WEBHOOK_SECRET"]
    event = verify_webhook(raw, timestamp, signature, secret)
    if event["type"] != "payment.status_changed" or event["data"].get("status") != "success":
        return None
    order = find_stored_order(workspace, "test", event["payment_intent_id"])
    return client.confirm_payment(raw, timestamp, signature, secret, order)
