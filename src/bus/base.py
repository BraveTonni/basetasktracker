from abc import ABC, abstractmethod
from dataclasses import dataclass


class EventBusError(RuntimeError):
    """Connection or protocol failure on the event bus."""


@dataclass
class BusPage:
    """One page of events plus the cursor for the next read."""

    events: list[dict]
    next: int


class EventBus(ABC):
    """Port for publishing events and reading them back by cursor."""

    @abstractmethod
    def publish(
        self, kind: str, payload: dict, event_id: str | None = None
    ) -> dict:
        ...

    @abstractmethod
    def read(
        self, after: int = 0, limit: int = 100, kind: str | None = None
    ) -> BusPage:
        ...
