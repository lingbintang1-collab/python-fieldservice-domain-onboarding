from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Callable


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.status = status
        self.detail = detail


@dataclass(frozen=True)
class WorkOrder:
    work_order_id: str
    technician: str
    photos: tuple[str, ...]
    dispatch_status: str
    customer_email: str


@dataclass(frozen=True)
class FollowUp:
    should_send: bool
    subject: str
    text: str


def decide_follow_up(order: WorkOrder) -> FollowUp:
    ready = order.dispatch_status == "dispatched" and len(order.photos) > 0
    subject = f"Work order {order.work_order_id} follow-up"
    text = (
        f"Technician {order.technician} completed dispatch for {order.work_order_id}. "
        f"Photo count: {len(order.photos)}."
    )
    return FollowUp(ready, subject, text)


class InfraiClient:
    def __init__(self, key: str | None = None, opener: Callable[..., Any] | None = None):
        self.key = key or os.environ["INFRAI_API_KEY"]
        self.opener = opener or urllib.request.urlopen
        self.base_url = "https://api.infrai.cc"

    def _request(self, method: str, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        body = json.dumps(payload).encode("utf-8")
        for attempt in range(3):
            request = urllib.request.Request(
                self.base_url + path,
                data=body,
                method=method,
                headers={
                    "Authorization": f"Bearer {self.key}",
                    "Content-Type": "application/json",
                    "Idempotency-Key": f"fieldservice-{payload.get('work_order_id', payload.get('domain', 'request'))}",
                },
            )
            try:
                response = self.opener(request, timeout=20)
                status = getattr(response, "status", 200)
                headers = getattr(response, "headers", {})
                envelope = json.loads(response.read().decode("utf-8"))
            except urllib.error.HTTPError as exc:
                status = exc.code
                headers = exc.headers or {}
                envelope = json.loads(exc.read().decode("utf-8"))
            if status == 429:
                if attempt < 2:
                    retry_after = float(headers.get("Retry-After", 0) or 0)
                    time.sleep(retry_after or 2**attempt)
                continue
            if not envelope.get("ok"):
                error = envelope.get("error", {})
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            return envelope
        raise InfraiError("RATE_LIMITED", {"path": path}, 429)

    def verify_domain(self, domain: str) -> str:
        envelope = self._request("POST", "/v1/email/domain/verify", {"domain": domain})
        return envelope["data"]["verification"]["status"]

    def send_follow_up(self, order: WorkOrder, follow_up: FollowUp) -> str:
        # infrai.email.send
        envelope = self._request(
            "POST",
            "/v1/email/send",
            {"to": order.customer_email, "subject": follow_up.subject, "body": follow_up.text},
        )
        return envelope["data"]["message_id"]


def onboard_and_follow_up(client: InfraiClient, domain: str, order: WorkOrder) -> dict[str, str]:
    verification = client.verify_domain(domain)
    follow_up = decide_follow_up(order)
    if not follow_up.should_send:
        return {"verification_status": verification, "dispatch": "held"}
    return {"verification_status": verification, "dispatch": client.send_follow_up(order, follow_up)}
