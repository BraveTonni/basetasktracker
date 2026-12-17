import json
import os
import urllib.error
import urllib.parse
import urllib.request

from src.bus.base import BusPage, EventBus, EventBusError


class HttpEventBus(EventBus):
    """Connection to an external event bus over HTTP."""

    def __init__(self, base_url: str, token: str, sender_id: str):
        self._base_url = base_url.rstrip("/")
        self._token = token
        self._sender_id = sender_id

    @property
    def sender_id(self) -> str:
        return self._sender_id

    @classmethod
    def from_env(cls) -> HttpEventBus:
        base_url = os.environ.get("EVENT_BUS_URL", "http://localhost:8000")
        token = os.environ.get("EVENT_BUS_TOKEN", "")
        sender_id = os.environ.get("EVENT_BUS_SENDER", "kanban")
        if not token:
            raise EventBusError("EVENT_BUS_TOKEN is not set")
        return cls(base_url, token, sender_id)

    def _request(
        self,
        method: str,
        path: str,
        body: dict | None = None,
        query: dict | None = None,
    ) -> dict:
        url = f"{self._base_url}{path}"
        if query:
            url = f"{url}?{urllib.parse.urlencode(query)}"
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
        request = urllib.request.Request(
            url,
            data=data,
            headers={
                "Authorization": f"Bearer {self._token}",
                "Content-Type": "application/json",
            },
            method=method,
        )
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                raw = response.read().decode("utf-8")
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")
            raise EventBusError(
                f"{method} {path} rejected: {error.code} {detail}"
            ) from error
        except urllib.error.URLError as error:
            raise EventBusError(
                f"{method} {path} unreachable: {error.reason}"
            ) from error
        try:
            return json.loads(raw)
        except json.JSONDecodeError as error:
            raise EventBusError(f"{method} {path}: invalid JSON") from error

    def publish(
        self, kind: str, payload: dict, event_id: str | None = None
    ) -> dict:
        body: dict = {
            "kind": kind,
            "sender_id": self._sender_id,
            "payload": payload,
        }
        if event_id is not None:
            body["event_id"] = event_id
        return self._request("POST", "/v1/events", body=body)

    def read(
        self, after: int = 0, limit: int = 100, kind: str | None = None
    ) -> BusPage:
        query: dict = {"after": after, "limit": limit}
        if kind is not None:
            query["kind"] = kind
        data = self._request("GET", "/v1/events", query=query)
        return BusPage(
            events=data.get("events", []),
            next=int(data.get("next", after)),
        )
