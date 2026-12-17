from datetime import datetime, timezone
from uuid import uuid4

from src.bus.base import BusPage, EventBus


class MemoryEventBus(EventBus):
    """In-process bus with the same cursor semantics as the HTTP one."""

    def __init__(self, sender_id: str = "kanban"):
        self._sender_id = sender_id
        self._events: list[dict] = []
        self._seq = 0

    def publish(
        self, kind: str, payload: dict, event_id: str | None = None
    ) -> dict:
        self._seq += 1
        event = {
            "seq": self._seq,
            "event_id": event_id or uuid4().hex,
            "kind": kind,
            "sender_id": self._sender_id,
            "payload": payload,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self._events.append(event)
        return event

    def read(
        self, after: int = 0, limit: int = 100, kind: str | None = None
    ) -> BusPage:
        matched = [
            event
            for event in self._events
            if event["seq"] > after
            and (kind is None or event["kind"] == kind)
        ]
        page = matched[:limit]
        next_cursor = page[-1]["seq"] if page else after
        return BusPage(events=page, next=next_cursor)
