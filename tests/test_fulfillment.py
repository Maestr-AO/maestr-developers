"""Exercise real signature verification and a real SQLite transaction with no external traffic."""
import concurrent.futures
import hashlib
import hmac
import json
import secrets
import sqlite3
import tempfile
import time
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from samples.fulfillment import NeedsReview, SCHEMA, receive
from maestr_checkout import Maestr, MaestrError


class ReceiptChecks(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.file = Path(self.directory.name) / "orders.sqlite"
        self.client = Maestr(api_key=secrets.token_hex(24), workspace_id="shop")
        self.secret = secrets.token_hex(32)
        self.id = str(uuid4())
        self.ref = "MSTR-20261201-0123456789AB"
        self.data = dict(status="success", amount=12535, currency="EGP", payment_intent_id=self.id,
                         payment_reference=self.ref, merchant_order_id="shop-1", metadata={"maestr_workspace": "shop"})
        self.payment = dict(self.data, id=self.id, payment_environment="test", payment_methods=["instapay"],
                            refunded_amount=0, pending_refund_amount=0)
        self.event = dict(source="maestr", type="payment.status_changed", environment="test", livemode=False,
                          payment_intent_id=self.id, payment_reference=self.ref, data=self.data)
        with closing(sqlite3.connect(self.file)) as db:
            db.executescript(SCHEMA)
            db.execute("INSERT INTO orders VALUES ('shop','test','shop-1',12535,'EGP',?,?,'pending')", (self.id, self.ref))
            db.commit()

    def signed(self, reference="MWE-20261201-0123456789AB", **changes):
        raw = json.dumps(dict(self.event, id=reference, event_reference=reference, **changes)).encode()
        stamp = str(int(time.time()))
        sig = hmac.new(self.secret.encode(), stamp.encode() + b"." + raw, hashlib.sha256).hexdigest()
        return raw, stamp, "sha256=" + sig

    def handle(self, args):
        with closing(sqlite3.connect(self.file)) as db:
            return receive(db, self.client, "shop", self.secret, *args)

    def assert_result(self, state, receipts, tasks):
        with closing(sqlite3.connect(self.file)) as db:
            self.assertEqual(db.execute("SELECT state FROM orders").fetchall(), [(state,)])
            self.assertEqual(db.execute("SELECT COUNT(*) FROM receipts").fetchone(), (receipts,))
            self.assertEqual(db.execute("SELECT COUNT(*) FROM fulfillment_outbox").fetchone(), (tasks,))

    def test_concurrent_and_different_event_ids(self):
        args = self.signed()
        with patch.object(Maestr, "_request", return_value=self.payment):
            with concurrent.futures.ThreadPoolExecutor(max_workers=6) as workers:
                results = list(workers.map(self.handle, [args] * 12))
            self.assertEqual(results.count("queued"), 1)
            self.assertEqual(results.count("duplicate"), 11)
            self.assertEqual(self.handle(self.signed("MWE-20261201-1123456789AB")), "duplicate")
        self.assert_result("paid", 2, 1)

    def test_outbox_failure_rolls_back(self):
        with closing(sqlite3.connect(self.file)) as db:
            db.executescript("CREATE TRIGGER fail_job BEFORE INSERT ON fulfillment_outbox "
                             "BEGIN SELECT RAISE(ABORT, 'storage unavailable'); END;")
        with patch.object(Maestr, "_request", return_value=self.payment):
            with self.assertRaises(sqlite3.IntegrityError):
                self.handle(self.signed())
            self.assert_result("pending", 0, 0)
            with closing(sqlite3.connect(self.file)) as db:
                db.executescript("DROP TRIGGER fail_job")
            self.assertEqual(self.handle(self.signed()), "queued")
            self.assert_result("paid", 1, 1)

    def test_price_changed_during_api_request(self):
        def update(*_):
            with closing(sqlite3.connect(self.file)) as db:
                db.execute("UPDATE orders SET amount=15000")
                db.commit()
            return self.payment

        with patch.object(Maestr, "_request", side_effect=update), self.assertRaises(NeedsReview):
            self.handle(self.signed())
        self.assert_result("pending", 0, 0)

    def test_cancelled_order(self):
        with closing(sqlite3.connect(self.file)) as db:
            db.execute("UPDATE orders SET state='cancelled'")
            db.commit()
        with patch.object(Maestr, "_request", return_value=self.payment), self.assertRaises(NeedsReview):
            self.handle(self.signed())
        self.assert_result("cancelled", 0, 0)

    def test_failed_and_invalid_events(self):
        with patch.object(Maestr, "_request") as request:
            self.assertEqual(self.handle(self.signed(type="endpoint.test")), "probe")
            self.assertEqual(self.handle(self.signed(data={"status": "pending"})), "ignored")
            with self.assertRaises(MaestrError):
                self.handle(self.signed(data={**self.data, "amount": 12000}))
            with self.assertRaises(NeedsReview):
                self.handle(self.signed(environment="live", livemode=True))
            raw, stamp, sig = self.signed()
            with self.assertRaises(MaestrError):
                self.handle((raw + b" ", stamp, sig))
            request.assert_not_called()
        self.assert_result("pending", 0, 0)
