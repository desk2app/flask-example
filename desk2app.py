"""Minimal desk2app client for Python (requests). Server-side only."""
from __future__ import annotations
import hashlib, hmac, json, os, time

import requests

API = os.environ.get("DESK2APP_API_URL", "https://desk2app.digeo.nl")
session = requests.Session()
session.headers["Authorization"] = f"Bearer {os.environ['DESK2APP_API_KEY']}"


class Desk2AppError(Exception):
    def __init__(self, status: int, code: str):
        super().__init__(f"{status} {code}")
        self.status, self.code = status, code


def call(method: str, path: str, payload: dict | None = None) -> dict:
    r = session.request(method, API + path, json=payload, timeout=10)
    data = r.json() if r.content else {}
    if not r.ok:
        raise Desk2AppError(r.status_code, data.get("error", {}).get("code", "http_error"))
    return data


def create_pairing(user_id: str, display_name: str | None = None) -> dict:
    return call("POST", "/v1/pairing-tokens", {"userId": user_id, "displayName": display_name})


def send_notification(**fields) -> dict:
    return call("POST", "/v1/notifications", fields)


def request_approval(**fields) -> dict:
    return call("POST", "/v1/approvals", fields)


def get_approval(approval_id: str) -> dict:
    return call("GET", f"/v1/approvals/{approval_id}")


def verify_webhook(raw: bytes, header: str, secret: str, tolerance: int = 300) -> dict:
    parts = dict(p.strip().split("=", 1) for p in (header or "").split(",") if "=" in p)
    t, v1 = int(parts.get("t", 0)), parts.get("v1", "")
    if not t or abs(time.time() - t) > tolerance:
        raise ValueError("stale or missing timestamp")
    expected = hmac.new(secret.encode(), f"{t}.".encode() + raw, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, v1):
        raise ValueError("bad signature")
    return json.loads(raw)
