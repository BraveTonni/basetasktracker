from src.bus.base import BusPage, EventBus


class NullEventBus(EventBus):
    """Bus that stores nothing: used when no delivery is needed."""

    def publish(
        self, kind: str, payload: dict, event_id: str | None = None
    ) -> dict:
        return {}

    def read(
        self, after: int = 0, limit: int = 100, kind: str | None = None
    ) -> BusPage:
        return BusPage(events=[], next=after)
