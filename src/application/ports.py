from abc import ABC, abstractmethod

from src.domain.board import Board


class EventBusError(RuntimeError):
    """Connection or protocol failure on the event bus."""


class BoardRepository(ABC):
    """Storage port for board aggregates."""

    @abstractmethod
    def get(self, board_id: str) -> Board | None:
        """Return the board or None when it does not exist."""

    @abstractmethod
    def list(self) -> list[Board]:
        """Return every stored board."""

    @abstractmethod
    def save(self, board: Board) -> None:
        """Persist the whole board aggregate."""


class EventBus(ABC):
    """Outbound port used to publish domain events.

    ``kind`` identifies what happened; ``event_id`` is only a
    unique handle. Adapters mint a random uuid4 hex per publish
    when the caller omits it. Never derive event_id from domain
    state: the bus rejects a reused id paired with a different
    payload (409).
    """

    @abstractmethod
    def publish(
        self, kind: str, payload: dict, event_id: str | None = None
    ) -> dict:
        """Deliver one event; returns the stored event representation."""
