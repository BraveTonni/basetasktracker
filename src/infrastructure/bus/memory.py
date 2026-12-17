"""In-process bus for tests and standalone runs."""

from datetime import UTC, datetime
from uuid import uuid4

from src.application.ports import EventBus


class MemoryEventBus(EventBus):
    """Keeps every published event in a list, in publish order."""

    def __init__(self, sender_id: str = "kanban"):
        self._sender_id = sender_id
        self._events: list[dict] = []
        self._seq = 0

    @property
    def events(self) -> list[dict]:
        return list(self._events)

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
            "created_at": datetime.now(UTC).isoformat(),
        }
        self._events.append(event)
        return event
