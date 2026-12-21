import hashlib
import hmac
import json
import secrets
import time
import unittest
import uuid
from unittest.mock import patch

from maestr_checkout import Maestr, MaestrError, verify_webhook


class ClientChecks(unittest.TestCase):
    def setUp(self):
        self.secret = secrets.token_hex(32)
        self.key = secrets.token_hex(24)
        self.client = Maestr(api_key=self.key, workspace_id="shop")
        self.merchant = dict(id="shop", payment_environment="test", currency="EGP",
                             is_active=True, allowed_payment_methods=["instapay"])
        self.request = dict(amount=12535, merchant_order_id="ORDER123", locale="en",
                            success_url="https://store.example/done", cancel_url="https://store.example/back")
        identity = str(uuid.uuid4())
        ref = "MSTR-20261201-A1B2C3D4E5F6"
        self.order = dict(environment="test", workspace_id="shop", payment_intent_id=identity,
                          payment_reference=ref, merchant_order_id="ORDER123", amount=12535, currency="EGP")
        self.payment = dict(id=identity, amount_charged=12535, payment_reference=ref, payment_environment="test",
                            metadata=dict(maestr_workspace="shop"), payment_methods=["instapay"],
                            currency="EGP", status="pending", checkout_url="https://pay.maestr.com/checkout/" + identity,
                            refunded_amount=0, pending_refund_amount=0, **self.request)
        self.settled = {**self.payment, "status": "success"}
        self.event = dict(id="MWE-20261201-012345ABCDEF", event_reference="MWE-20261201-012345ABCDEF",
                          source="maestr", type="payment.status_changed", environment="test", livemode=False,
                          payment_reference=ref, payment_intent_id=identity, data={
                              **self.order, "metadata": dict(maestr_workspace="shop"), "status": "success",
                          })

    def sign(self, event=None, shift=0):
        raw = json.dumps(event or self.event).encode()
        stamp = str(int(time.time()) + shift)
        mac = hmac.new(self.secret.encode(), stamp.encode() + b"." + raw, hashlib.sha256)
        return raw, stamp, "sha256=" + mac.hexdigest(), self.secret

    def test_create_twice(self):
        with patch.object(Maestr, "_request", side_effect=[self.merchant, self.payment]*2) as mock:
            a = self.client.create_payment(**self.request)
            b = self.client.create_payment(**self.request)
            self.assertEqual(a["id"], b["id"])
            self.assertEqual(mock.call_args_list[1], mock.call_args_list[3])
            self.assertEqual(mock.call_args.args[2], "maestr:ORDER123:create:v1")
            self.assertEqual(mock.call_args.args[1]["amount"], 12535)

    def test_status_is_never_a_redirect(self):
        for url in (self.payment["checkout_url"], "https://foreign.invalid/"):
            with patch.object(Maestr, "_request", return_value={**self.payment, "checkout_url": url}):
                self.assertIsNone(self.client.get_payment(self.payment["id"])["checkout_url"])

    def test_input_validation(self):
        with patch.object(Maestr, "_request") as mock:
            for delta in ({"amount": True}, {"amount": 0}, {"amount": 7000001}, {"amount": 1.5},
                          {"merchant_order_id": "order\nid"}, {"success_url": "https://a:b@store.example"},
                          {"cancel_url": "https://[bad"}, {"locale": "xx"}):
                with self.subTest(delta=delta), self.assertRaises(MaestrError):
                    self.client.create_payment(**{**self.request, **delta})
            mock.assert_not_called()

    def test_current_quote_and_exact_limit(self):
        quote = dict(payment_environment="test", principal_amount=12535, amount=12635, currency="EGP",
                     processing_fee_amount=100, available=True, reasons=[], max_amount=7_000_000,
                     method="instapay", expires_at="2099-01-01T00:00:00Z")
        with patch.object(Maestr, "_request", side_effect=[self.merchant, quote]):
            self.assertEqual(self.client.availability(12535)["amount"], 12635)
        for change in (dict(max_amount=12634), dict(max_amount=None), dict(method="card"),
                       dict(reasons=["outside_hours"]), dict(expires_at="2001-01-01T00:00:00Z"),
                       dict(expires_at="later"), dict(expires_at=None)):
            with self.subTest(change=change), patch.object(Maestr, "_request", side_effect=[self.merchant, {**quote, **change}]):
                with self.assertRaises(MaestrError):
                    self.client.availability(12535)
        exact = {**self.payment, "processing_fee_amount": 100, "amount": 6_999_900, "amount_charged": 7_000_000}
        with patch.object(Maestr, "_request", side_effect=[self.merchant, exact]):
            self.assertEqual(self.client.create_payment(**{**self.request, "amount": exact["amount"]})["amount_charged"], 7_000_000)

    def test_refuse_redirect_with_inconsistent_fees(self):
        for edit in (dict(amount_charged=12536), dict(amount_charged=None), dict(processing_fee_amount=None),
                     dict(processing_fee_amount=-1, amount_charged=12534), dict(processing_fee_amount="0"),
                     dict(processing_fee_amount=False),
                     dict(amount=6_999_900, processing_fee_amount=101, amount_charged=7_000_001)):
            with self.subTest(change=edit), patch.object(Maestr, "_request", side_effect=[self.merchant, {**self.payment, **edit}]):
                with self.assertRaises(MaestrError):
                    self.client.create_payment(**{**self.request, "amount": edit.get("amount", 12535)})

    def test_availability(self):
        data = dict(payment_environment="test", principal_amount=12535, amount=12635, currency="EGP",
                    processing_fee_amount=100, available=False, reasons=["outside_hours"])
        with patch.object(Maestr, "_request", side_effect=[self.merchant, data]):
            self.assertEqual(self.client.availability(12535), data)

    def test_http_errors_are_sanitized(self):
        for status in (302, 401, 429, 500):
            with self.subTest(status=status), patch("http.client.HTTPSConnection") as transport:
                conn = transport.return_value
                reply = conn.getresponse.return_value
                reply.status = status
                reply.read.return_value = b"sensitive details"
                with self.assertRaises(MaestrError) as error:
                    self.client.workspace()
                self.assertNotIn("sensitive", str(error.exception))
                self.assertEqual(error.exception.status, status)
                self.assertEqual(error.exception.retryable, status >= 429)
                self.assertEqual(conn.request.call_count, 1)
                conn.close.assert_called_once()

    def test_malformed_and_oversized(self):
        for body in (b"not-json", b"[]", b"x"*1048577):
            with patch("http.client.HTTPSConnection") as transport:
                reply = transport.return_value.getresponse.return_value
                reply.status = 200
                reply.read.return_value = body
                with self.assertRaisesRegex(MaestrError, "response"):
                    self.client.workspace()

    def test_workspace(self):
        for delta in ({"id": "foreign"}, {"payment_environment": "live"}, {"is_active": False},
                      {"currency": "USD"}, {"allowed_payment_methods": []}):
            with patch.object(Maestr, "_request", return_value={**self.merchant, **delta}) as mock:
                with self.assertRaisesRegex(MaestrError, "workspace"):
                    self.client.create_payment(**self.request)
                mock.assert_called_once_with("merchant")

    def test_redirect_validation(self):
        for url in ("https://pay.maestr.com.example", None, "https://pay.maestr.com/checkout/wrong"):
            with patch.object(Maestr, "_request", side_effect=[self.merchant, {**self.payment, "checkout_url": url}]):
                with self.assertRaisesRegex(MaestrError, "checkout"):
                    self.client.create_payment(**self.request)

    def test_raw_signature(self):
        b, stamp, sig, key = self.sign()
        self.assertEqual(verify_webhook(b, stamp, sig, key), self.event)
        for args in ((b+b" ", stamp, sig, key), (b, stamp, sig, "wrong"), (b, stamp, sig+"\n", key),
                     self.sign(shift=-310), self.sign(shift=310), (b, stamp, "", key)):
            with self.assertRaisesRegex(MaestrError, "signature"):
                verify_webhook(*args)

    def test_no_status_request_for_other_events(self):
        with patch.object(Maestr, "_request") as mock:
            for delta in ({"type": "endpoint.test"}, {"source": "foreign"}, {"environment": "live"},
                          {"payment_reference": "other"}, {"livemode": 0}, {"data": None}):
                with self.assertRaises(MaestrError):
                    self.client.confirm_payment(*self.sign({**self.event, **delta}), self.order)
            for delta in ({"status": "failed"}, {"metadata": None}, {"amount": 12536}, {"currency": "USD"}):
                event = {**self.event, "data": {**self.event["data"], **delta}}
                with self.assertRaises(MaestrError):
                    self.client.confirm_payment(*self.sign(event), self.order)
            mock.assert_not_called()

    def test_current_state(self):
        for delta in ({"refunded_amount": 100}, {"refunded_amount": False}, {"pending_refund_amount": 10},
                      {"pending_refund_amount": None}, {"amount": 12536}, {"currency": "USD"},
                      {"status": "refunded"}, {"status": "pending"}, {"metadata": None}, {"payment_methods": ["card"]}):
            with patch.object(Maestr, "_request", return_value={**self.settled, **delta}):
                with self.assertRaises(MaestrError):
                    self.client.confirm_payment(*self.sign(), self.order)

    def test_redelivery_returns_stable_proof(self):
        with patch.object(Maestr, "_request", return_value=self.settled):
            proof = self.client.confirm_payment(*self.sign(), self.order)
            self.assertEqual(proof["event_reference"], self.event["event_reference"])
            self.assertEqual(proof, self.client.confirm_payment(*self.sign(), self.order))
