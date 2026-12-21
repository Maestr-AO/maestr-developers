"""InstaPay by Maestr. Server side only. No automatic fulfillment."""
from __future__ import annotations

import hashlib
import hmac
import http.client
import json
import re
import time
from datetime import datetime
from typing import Any
from urllib.parse import urlsplit

__all__ = ["Maestr", "MaestrError", "verify_webhook"]
_HOST = "pay.maestr.com"
_MAX = 1024 * 1024
_ID = r"[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}"
_REF = r"MSTR-[0-9]{8}-[A-F0-9]{12}"
_ORDER = r"[A-Za-z0-9_-]{3,96}"
_SECRET = r"[!-~]{1,512}"
_STATES = ("pending", "success", "failed", "canceled", "refunded")


class MaestrError(Exception):
    """Stable code and optional status. API response bodies are never used as messages."""

    def __init__(self, code: str, status: int | None = None) -> None:
        super().__init__("Maestr " + code)
        self.code = code
        self.status = status
        self.retryable = code == "network" or status in (408, 429) or (status or 0) >= 500


def _check(condition: object, reason: str = "mismatch") -> None:
    if not condition:
        raise MaestrError(reason)


def _valid(value: object, pattern: str) -> bool:
    return isinstance(value, str) and re.fullmatch(pattern, value) is not None


def _minor(value: object) -> bool:
    return type(value) is int and 0 < value <= 7_000_000


def _return(value: Any) -> str:
    _check(isinstance(value, str) and len(value) <= 2048 and value.startswith("https://")
           and not re.search(r"[\x00-\x20\x7f\\#]", value), "input")
    try:
        parts = urlsplit(value)
        _check(parts.hostname and parts.username is None and parts.password is None, "input")
        _ = parts.port
    except ValueError:
        raise MaestrError("input") from None
    return value


def _object(raw: bytes, code: str) -> dict[str, Any]:
    try:
        result = json.loads(raw.decode("utf-8"))
    except (ValueError, RecursionError):
        raise MaestrError(code) from None
    _check(isinstance(result, dict), code)
    return result


def verify_webhook(raw: bytes, timestamp: str, signature: str, secret: str) -> dict[str, Any]:
    """Authenticate the untouched HTTP body before parsing it. A valid event may be a probe."""
    _check(isinstance(raw, bytes) and 0 < len(raw) <= _MAX and _valid(timestamp, r"[0-9]{1,12}")
           and abs(int(time.time()) - int(timestamp)) <= 300 and _valid(signature, r"sha256=[0-9a-f]{64}")
           and _valid(secret, _SECRET), "signature")
    expected = hmac.new(secret.encode(), timestamp.encode() + b"." + raw, hashlib.sha256).hexdigest()
    _check(hmac.compare_digest("sha256=" + expected, signature), "signature")
    event = _object(raw, "event")
    _check(event.get("source") == "maestr" and event.get("event_reference") == event.get("id")
           and _valid(event.get("id"), r"MWE-[0-9]{8}-[A-F0-9]{12}") and isinstance(event.get("type"), str)
           and event.get("environment") in ("test", "live")
           and event.get("livemode") is (event["environment"] == "live")
           and isinstance(event.get("data"), dict), "event")
    return event


def _workspace(data: dict[str, Any]) -> Any:
    metadata = data.get("metadata")
    return metadata.get("maestr_workspace") if isinstance(metadata, dict) else None


class Maestr:
    """Pin to a single active workspace and environment, defaulting to test."""

    __slots__ = ("_key", "_id", "_mode")

    def __init__(self, *, api_key: str, workspace_id: str, environment: str = "test") -> None:
        _check(_valid(api_key, _SECRET) and _valid(workspace_id, r"[a-zA-Z0-9_-]{1,120}")
               and environment in ("test", "live"), "configuration")
        self._key, self._id, self._mode = api_key, workspace_id, environment

    def _request(self, path: str, body: dict | None = None, idempotency: str | None = None) -> dict:
        headers = {"X-API-Key": self._key, "Accept": "application/json"}
        if idempotency:
            headers["Idempotency-Key"] = idempotency
        if body is not None:
            headers["Content-Type"] = "application/json"
        connection = http.client.HTTPSConnection(_HOST, timeout=15)
        try:
            # http.client never follows HTTP redirects.
            connection.request("GET" if body is None else "POST", "/api/v1/" + path,
                               None if body is None else json.dumps(body).encode(), headers)
            response = connection.getresponse()
            if not 200 <= response.status < 300:
                raise MaestrError("http", response.status)
            raw = response.read(_MAX + 1)
            _check(len(raw) <= _MAX, "response")
            return _object(raw, "response")
        except (http.client.HTTPException, OSError):
            raise MaestrError("network") from None
        finally:
            connection.close()

    def workspace(self) -> dict:
        current = self._request("merchant")
        methods = current.get("allowed_payment_methods")
        _check(current.get("id") == self._id and current.get("payment_environment") == self._mode
               and current.get("is_active") is True and current.get("currency") == "EGP"
               and isinstance(methods, list) and "instapay" in methods, "workspace")
        return current

    def availability(self, amount: int) -> dict:
        _check(type(amount) is int and 0 < amount <= 9_007_199_254_740_991, "input")
        self.workspace()
        result = self._request("payment-methods/instapay/availability", {"amount": amount, "currency": "EGP"})
        fee = result.get("processing_fee_amount")
        _check(type(result.get("available")) is bool and result.get("payment_environment") == self._mode
               and type(result.get("principal_amount")) is int and result["principal_amount"] == amount
               and type(fee) is int and fee >= 0 and type(result.get("amount")) is int
               and result["amount"] == amount + fee and result.get("currency") == "EGP"
               and isinstance(result.get("reasons"), list), "response")
        if result["available"]:
            limit = result.get("max_amount", 7_000_000)
            expiry = result.get("expires_at")
            _check(result.get("method", "instapay") == "instapay" and not result["reasons"]
                   and _minor(result["amount"]) and type(limit) is int and result["amount"] <= limit
                   and _valid(expiry, r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:\d\d)"), "response")
            try:
                deadline = datetime.fromisoformat(expiry.replace("Z", "+00:00"))
            except ValueError:
                raise MaestrError("response") from None
            _check(deadline.timestamp() > time.time(), "response")
        return result

    def _matches(self, payment: dict, merchant_order_id: str, amount: int) -> bool:
        return (payment.get("payment_environment") == self._mode and payment.get("currency") == "EGP"
                and payment.get("merchant_order_id") == merchant_order_id and _minor(payment.get("amount"))
                and payment["amount"] == amount and _workspace(payment) == self._id
                and payment.get("payment_methods") == ["instapay"])

    def create_payment(self, *, merchant_order_id: str, amount: int, success_url: str,
                       cancel_url: str, locale: str = "en") -> dict:
        _check(_valid(merchant_order_id, _ORDER) and _minor(amount) and locale in ("ar", "en"), "input")
        body = {
            "merchant_order_id": merchant_order_id, "amount": amount, "currency": "EGP", "locale": locale,
            "payment_methods": ["instapay"], "success_url": _return(success_url), "cancel_url": _return(cancel_url),
            "metadata": {"maestr_workspace": self._id},
        }
        self.workspace()
        p = self._request("payment-intents", body, f"maestr:{merchant_order_id}:create:v1")
        _check(_valid(p.get("id"), _ID) and _valid(p.get("payment_reference"), _REF)
               and self._matches(p, merchant_order_id, amount))
        _check(p.get("status") == "pending", "closed")
        # Recheck the buyer's total before exposing a hosted payment link.
        fee, total = p.get("processing_fee_amount", 0), p.get("amount_charged")
        _check(type(fee) is int and fee >= 0 and _minor(total) and amount + fee == total, "response")
        base = f"https://{_HOST}/checkout/{p['id']}"
        url = p.get("checkout_url")
        _check(isinstance(url, str) and len(url) <= 4096 and not re.search(r"[\x00-\x20\x7f#\\]", url)
               and (url == base or url.startswith(base + "?")), "checkout")
        return p

    def get_payment(self, payment_intent_id: str) -> dict:
        _check(_valid(payment_intent_id, _ID), "input")
        p = self._request("payment-intents/" + payment_intent_id)
        _check(p.get("id") == payment_intent_id and p.get("payment_environment") == self._mode
               and p.get("currency") == "EGP" and _workspace(p) == self._id
               and _valid(p.get("payment_reference"), _REF) and _minor(p.get("amount"))
               and _valid(p.get("merchant_order_id"), _ORDER) and p.get("status") in _STATES)
        return {**p, "checkout_url": None}

    def confirm_payment(self, raw: bytes, timestamp: str, signature: str, secret: str, order: dict) -> dict:
        """Return evidence for the store's atomic checkout update. Never changes an order."""
        event = verify_webhook(raw, timestamp, signature, secret)
        _check(isinstance(order, dict) and order.get("workspace_id") == self._id
               and _valid(order.get("merchant_order_id"), _ORDER) and _valid(order.get("payment_intent_id"), _ID)
               and _valid(order.get("payment_reference"), _REF) and _minor(order.get("amount"))
               and order.get("currency") == "EGP" and order.get("environment") == self._mode, "order")
        order = order.copy()
        data = event["data"]
        _check(event["type"] == "payment.status_changed" and event["environment"] == self._mode
               and event.get("payment_intent_id") == order["payment_intent_id"]
               and event.get("payment_reference") == order["payment_reference"] and data.get("status") == "success"
               and _workspace(data) == self._id and _minor(data.get("amount"))
               and all(data.get(k) == order[k] for k in (
                   "payment_intent_id", "payment_reference", "merchant_order_id", "amount", "currency")), "event")
        payment = self.get_payment(order["payment_intent_id"])
        _check(self._matches(payment, order["merchant_order_id"], order["amount"])
               and payment["payment_reference"] == order["payment_reference"] and payment["status"] == "success"
               and all(type(payment.get(k)) is int and payment[k] == 0
                       for k in ("refunded_amount", "pending_refund_amount")), "review")
        return {"event_reference": event["event_reference"], "payment_reference": payment["payment_reference"],
                "payment_intent_id": payment["id"], "merchant_order_id": order["merchant_order_id"]}
