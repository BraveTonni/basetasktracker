import re

import pytest

from src.application.kanban import (
    BOARD_CREATED,
    COLUMN_ADDED,
    COLUMN_REMOVED,
    TASK_CREATED,
    TASK_DELETED,
    TASK_MOVED,
    KanbanService,
)
from src.domain.errors import NotFoundError, ValidationError
from src.infrastructure.bus.memory import MemoryEventBus
from src.infrastructure.repository.in_memory import (
    InMemoryBoardRepository,
)


def make_service() -> tuple[KanbanService, MemoryEventBus]:
    events = MemoryEventBus()
    service = KanbanService(InMemoryBoardRepository(), events)
    return service, events


def assert_uuid_event_id(event: dict) -> None:
    assert re.fullmatch(r"[0-9a-f]{32}", event["event_id"])


def test_create_board_publishes_event() -> None:
    service, events = make_service()
    service.create_board("b1", "Board", [(1, "To Do")])

    assert len(events.events) == 1
    event = events.events[0]
    assert event["kind"] == BOARD_CREATED
    assert event["payload"]["board_id"] == "b1"
    assert_uuid_event_id(event)


def test_add_column_autopicks_id_and_publishes() -> None:
    service, events = make_service()
    service.create_board("b1", "Board", [(1, "A")])

    column = service.add_column("b1", "B")

    assert column.id == 2
    event = events.events[-1]
    assert event["kind"] == COLUMN_ADDED
    assert event["payload"]["column_id"] == 2
    assert event["payload"]["name"] == "B"


def test_remove_column_publishes_event() -> None:
    service, events = make_service()
    service.create_board("b1", "Board", [(1, "A"), (2, "B")])

    service.remove_column("b1", 2)

    event = events.events[-1]
    assert event["kind"] == COLUMN_REMOVED
    assert event["payload"]["column_id"] == 2
    assert [c.id for c in service.get_board("b1").columns] == [1]


def test_create_task_publishes_event() -> None:
    service, events = make_service()
    service.create_board("b1", "Board", [(1, "To Do")])
    task = service.create_task("b1", 1, "title", "desc")

    event = events.events[-1]
    assert event["kind"] == TASK_CREATED
    assert event["payload"]["task_id"] == str(task.id)
    assert event["payload"]["title"] == "title"
    assert_uuid_event_id(event)


def test_move_task_publishes_columns() -> None:
    service, events = make_service()
    service.create_board("b1", "Board", [(1, "A"), (2, "B")])
    task = service.create_task("b1", 1, "t")
    service.move_task("b1", task.id, 2)

    event = events.events[-1]
    assert event["kind"] == TASK_MOVED
    assert event["payload"]["from_column_id"] == 1
    assert event["payload"]["to_column_id"] == 2


def test_delete_task_publishes_event() -> None:
    service, events = make_service()
    service.create_board("b1", "Board", [(1, "A")])
    task = service.create_task("b1", 1, "t")
    service.delete_task("b1", task.id)

    event = events.events[-1]
    assert event["kind"] == TASK_DELETED
    assert_uuid_event_id(event)


def test_event_ids_stay_unique_when_column_ids_are_reused() -> None:
    """Regression: recycling a column id must not recycle the
    event_id — the bus answers 409 when a reused id carries a
    different payload."""
    service, events = make_service()
    service.create_board("b1", "Board", [(1, "A"), (2, "B")])
    task = service.create_task("b1", 1, "t")
    service.remove_column("b1", 2)
    service.add_column("b1", "B again", column_id=2)
    service.delete_task("b1", task.id)

    ids = [event["event_id"] for event in events.events]
    assert len(set(ids)) == len(ids)
    for event in events.events:
        assert_uuid_event_id(event)


def test_create_duplicate_board_raises() -> None:
    service, _ = make_service()
    service.create_board("b1", "Board", [(1, "A")])
    with pytest.raises(ValidationError):
        service.create_board("b1", "Other", [(1, "X")])


def test_unknown_board_raises_not_found() -> None:
    service, _ = make_service()
    with pytest.raises(NotFoundError):
        service.get_board("missing")


def test_unknown_column_raises_not_found() -> None:
    service, _ = make_service()
    service.create_board("b1", "Board", [(1, "A")])
    with pytest.raises(NotFoundError):
        service.create_task("b1", 99, "t")
