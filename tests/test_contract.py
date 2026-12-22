"""Check the shareable API snapshot and Postman examples without a network call."""
import json
import unittest
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


class KitContract(unittest.TestCase):
    def setUp(self):
        self.schema = read("api/openapi.json")
        self.collection = read("postman/maestr.postman_collection.json")

    def test_blank_secrets(self):
        values = read("postman/maestr.postman_environment.json")["values"]
        self.assertTrue(all(item["value"] == "" for item in values))
        self.assertEqual({item["key"] for item in values if item["type"] == "secret"}, {"maestr_api_key"})
        self.assertEqual(self.collection["auth"]["type"], "noauth")

    def test_public_contract(self):
        self.assertTrue(self.schema["openapi"].startswith("3.1."))
        self.assertEqual(len(self.collection["item"]), 7)
        for item in self.collection["item"]:
            with self.subTest(name=item["name"]):
                request = item["request"]
                location = urlsplit(request["url"])
                self.assertEqual((location.scheme, location.netloc), ("https", "pay.maestr.com"))
                self.assertIs(item["protocolProfileBehavior"]["followRedirects"], False)
                path = location.path.replace("{{safe_payment_id}}", "{payment_intent_id}")
                verb = request["method"].lower()
                operation = self.schema["paths"][path][verb]
                self.assertTrue(any(p.get("name") == "X-API-Key" and p.get("in") == "header"
                                    for p in operation.get("parameters", [])))
                self.assertFalse(item.get("response"))
                if verb != "get":
                    self.assertEqual(verb, "post")
                    self.assertIn(path, ("/api/v1/payment-intents", "/api/v1/payment-methods/instapay/availability"))

    def test_create(self):
        create = self.collection["item"][3]["request"]
        self.assertEqual(create["url"], "https://pay.maestr.com/api/v1/payment-intents")
        body = json.loads(create["body"]["raw"])
        self.assertEqual((body["amount"], body["currency"]), (12535, "EGP"))
        self.assertEqual(body["payment_methods"], ["instapay"])
        self.assertEqual(body["merchant_order_id"], "{{safe_order}}")
        for field in ("success_url", "cancel_url"):
            address = urlsplit(body[field])
            self.assertEqual((address.scheme, address.netloc), ("https", "merchant.example"))
