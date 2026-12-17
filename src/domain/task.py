from dataclasses import dataclass
from uuid import UUID


@dataclass
class Task:
    """A single card on the board."""

    id: UUID
    title: str
    description: str
    order: int = 0
