from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class MaintenanceRequest:
    request_id: str
    description: str
    urgency: str


@dataclass(frozen=True)
class TenantDocument:
    document_id: str
    document_type: str
    tenant_name: str


@dataclass(frozen=True)
class InspectionReminder:
    reminder_id: str
    due_date: str
    assignee: str


@dataclass(frozen=True)
class PropertySession:
    property_id: str
    maintenance: MaintenanceRequest
    document: TenantDocument
    reminder: InspectionReminder


@dataclass(frozen=True)
class PollOutcome:
    yes_votes: int
    no_votes: int
    decision: str


def decide_inspection(yes_votes: int, no_votes: int, threshold: int = 5) -> PollOutcome:
    decision = "schedule_inspection" if yes_votes >= threshold else "keep_under_review"
    return PollOutcome(yes_votes, no_votes, decision)


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"Infrai request rejected ({code})")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiRealtime:
    def __init__(self, api_key: str | None = None, base_url: str | None = None):
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]
        base_url = base_url or "https://api.infrai.cc/v1"
        self.base_url = base_url

    def _request(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = None if body is None else json.dumps(body).encode("utf-8")
        headers = {"Authorization": f"Bearer {self.api_key}", "Accept": "application/json"}
        if payload is not None:
            headers["Content-Type"] = "application/json"
        for attempt in range(4):
            request = urllib.request.Request(self.base_url + path, data=payload, headers=headers, method=method)
            try:
                with urllib.request.urlopen(request, timeout=20) as response:
                    status = response.status
                    raw = response.read()
            except urllib.error.HTTPError as exc:
                status = exc.code
                raw = exc.read()
                retry_after = exc.headers.get("Retry-After")
                if status == 429 and attempt < 3:
                    time.sleep(float(retry_after) if retry_after else 2**attempt)
                    continue
            except urllib.error.URLError as exc:
                raise RuntimeError(f"transport error: {exc.reason}") from exc
            envelope = json.loads(raw.decode("utf-8"))
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            return envelope
        raise RuntimeError("request retry budget exhausted")

    def create_channel(self, channel: str) -> dict[str, Any]:
        return self._request("POST", "/realtime/channel/create", {"channel": channel, "type": "presence", "vendor": "pusher"})

    def publish_poll(self, channel: str, account_id: str, session: PropertySession, outcome: PollOutcome) -> dict[str, Any]:
        data = {"session": asdict(session), "outcome": asdict(outcome)}
        return self._request("POST", "/realtime/publish", {"channel": channel, "event": "maintenance.poll.updated", "data": data, "account_id": account_id})

    def presence(self, channel: str) -> dict[str, Any]:
        return self._request("GET", f"/realtime/presence/get/{channel}")


def example_session() -> tuple[PropertySession, PollOutcome]:
    session = PropertySession(
        property_id="building-17",
        maintenance=MaintenanceRequest("maint-104", "Leaking boiler in basement", "high"),
        document=TenantDocument("doc-22", "lease", "Mina Chen"),
        reminder=InspectionReminder("inspect-9", "2026-11-03", "property-manager"),
    )
    return session, decide_inspection(5, 1)
