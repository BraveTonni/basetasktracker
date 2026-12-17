from uuid import uuid4

import pytest

from src.domain.board import Board
from src.domain.column import Column
from src.domain.errors import NotFoundError, ValidationError
from src.domain.task import Task


def make_board() -> Board:
    board = Board("b1", "Board")
    board.add_column(Column(1, "To Do", 1))
    board.add_column(Column(2, "Done", 2))
    return board


def add_task(board: Board, column_id: int = 1) -> Task:
    task = Task(id=uuid4(), title="t", description="")
    board.column(column_id).add_task(task)
    return task


def test_add_column_rejects_duplicates() -> None:
    board = make_board()
    with pytest.raises(ValidationError):
        board.add_column(Column(1, "Other", 1))


def test_move_task_changes_column_and_order() -> None:
    board = make_board()
    first = add_task(board)
    second = add_task(board)
    assert first.order == 1
    assert second.order == 2

    board.move_task(first.id, 2)

    assert board.column_of_task(first.id).id == 2
    assert first.order == 1
    assert board.column(1).tasks == [second]


def test_move_unknown_task_raises() -> None:
    board = make_board()
    with pytest.raises(NotFoundError):
        board.move_task(uuid4(), 2)


def test_move_to_unknown_column_raises() -> None:
    board = make_board()
    task = add_task(board)
    with pytest.raises(NotFoundError):
        board.move_task(task.id, 99)


def test_delete_unknown_task_raises() -> None:
    board = make_board()
    with pytest.raises(NotFoundError):
        board.delete_task(uuid4())


def test_column_take_task_rejects_duplicates() -> None:
    board = make_board()
    task = add_task(board)
    with pytest.raises(ValidationError):
        board.column(1).add_task(task)


def test_unknown_column_lookup_raises() -> None:
    with pytest.raises(NotFoundError):
        make_board().column(42)


def test_remove_empty_column() -> None:
    board = make_board()
    board.remove_column(2)
    assert [column.id for column in board.columns] == [1]


def test_remove_column_with_tasks_raises() -> None:
    board = make_board()
    add_task(board, column_id=2)
    with pytest.raises(ValidationError):
        board.remove_column(2)


def test_remove_unknown_column_raises() -> None:
    with pytest.raises(NotFoundError):
        make_board().remove_column(99)
