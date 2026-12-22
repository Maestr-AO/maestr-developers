"""A small SQLite example for processing a signed checkout once.

The caller supplies a connection dedicated to this request, a test client bound
to one merchant, that endpoint's secret and the untouched HTTP request bytes.
Only trusted application code creates and prices orders. Use a separate worker
to deliver outbox entries with the same idempotency key at the destination.
"""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager

from maestr_checkout import Maestr, verify_webhook

SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (
  workspace_id TEXT NOT NULL,
  environment TEXT NOT NULL CHECK (environment IN ('test', 'live')),
  merchant_order_id TEXT NOT NULL,
  amount INTEGER NOT NULL CHECK (typeof(amount) = 'integer' AND amount > 0),
  currency TEXT NOT NULL CHECK (currency = 'EGP'),
  payment_intent_id TEXT NOT NULL,
  payment_reference TEXT NOT NULL,
  state TEXT NOT NULL DEFAULT 'pending' CHECK (state IN ('pending', 'cancelled', 'paid')),
  PRIMARY KEY (workspace_id, environment, merchant_order_id),
  UNIQUE (workspace_id, environment, payment_intent_id),
  UNIQUE (workspace_id, environment, payment_reference)
);
CREATE TABLE IF NOT EXISTS receipts (
  workspace_id TEXT NOT NULL, environment TEXT NOT NULL,
  event_reference TEXT NOT NULL, payment_intent_id TEXT NOT NULL,
  PRIMARY KEY (workspace_id, environment, event_reference)
);
CREATE TABLE IF NOT EXISTS fulfillment_outbox (
  workspace_id TEXT NOT NULL, environment TEXT NOT NULL,
  merchant_order_id TEXT NOT NULL, payment_intent_id TEXT NOT NULL,
  delivered INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (workspace_id, environment, merchant_order_id),
  UNIQUE (workspace_id, environment, payment_intent_id)
);
"""


class NeedsReview(Exception):
    """Stop automatic fulfillment. Investigate the saved order and payment."""


@contextmanager
def transaction(db):
    db.execute("BEGIN IMMEDIATE")
    try:
        yield
        db.commit()
    except BaseException:
        db.rollback()
        raise


def load_order(db, scope, payment_id):
    row = db.execute(
        "SELECT * FROM orders WHERE workspace_id=? AND environment=? AND payment_intent_id=?",
        (*scope, payment_id),
    ).fetchone()
    if row is None:
        raise NeedsReview("No matching stored order")
    return dict(row)


def receive(db: sqlite3.Connection, client: Maestr, workspace_id: str, secret: str,
            raw: bytes, timestamp: str, signature: str) -> str:
    """Acknowledge only a returned result. A thrown exception requires handling."""
    event = verify_webhook(raw, timestamp, signature, secret)
    if event["type"] == "endpoint.test":
        return "probe"
    if event["type"] != "payment.status_changed" or event["data"].get("status") != "success":
        return "ignored"
    if event["environment"] != "test":
        raise NeedsReview("Use the dedicated test workspace")
    db.row_factory = sqlite3.Row
    scope = (workspace_id, "test")
    order = load_order(db, scope, event.get("payment_intent_id"))
    # Complete the API read before taking a write lock. Verify the same stored
    # fields again after acquiring it, since staff can change a pending order.
    proof = client.confirm_payment(raw, timestamp, signature, secret, order)
    intent = proof["payment_intent_id"]
    receipt = (*scope, proof["event_reference"])
    with transaction(db):
        current = load_order(db, scope, intent)
        if any(current[k] != order[k] for k in order if k != "state"):
            raise NeedsReview("The order changed while checking the payment")
        prior = db.execute(
            "SELECT payment_intent_id FROM receipts WHERE workspace_id=? AND environment=? AND event_reference=?",
            receipt,
        ).fetchone()
        if prior:
            if prior[0] != intent or current["state"] != "paid":
                raise NeedsReview("This event conflicts with a stored receipt")
            return "duplicate"
        if current["state"] == "cancelled":
            raise NeedsReview("Success received on a cancelled order")
        db.execute("INSERT INTO receipts VALUES (?,?,?,?)", (*receipt, intent))
        if current["state"] == "paid":
            return "duplicate"
        result = db.execute(
            "UPDATE orders SET state='paid' WHERE workspace_id=? AND environment=? "
            "AND payment_intent_id=? AND state='pending'", (*scope, intent),
        )
        if result.rowcount != 1:
            raise NeedsReview("Expected exactly one pending order")
        db.execute(
            "INSERT INTO fulfillment_outbox (workspace_id,environment,merchant_order_id,payment_intent_id) "
            "VALUES (?,?,?,?)", (*scope, current["merchant_order_id"], intent),
        )
        return "queued"
