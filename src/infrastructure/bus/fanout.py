"""Broadcast decorator: local SSE hub plus the outer bus."""

from src.application.ports import EventBus
from src.infrastructure.bus.hub import EventHub


class FanOutBus(EventBus):
    """Sends every event to the in-process hub and the outer bus.

    The hub is notified first so local subscribers learn about a
    change even when the outer bus is unavailable.
    """

    def __init__(self, inner: EventBus, hub: EventHub):
        self._inner = inner
        self._hub = hub

    def publish(
        self, kind: str, payload: dict, event_id: str | None = None
    ) -> dict:
        self._hub.publish(
            {"kind": kind, "payload": payload, "event_id": event_id}
        )
        return self._inner.publish(kind, payload, event_id)
