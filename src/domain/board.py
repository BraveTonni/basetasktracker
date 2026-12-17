from uuid import UUID

from .column import Column
from .errors import NotFoundError, ValidationError


class Board:
    """Board aggregate: owns columns, keeps task invariants."""

    def __init__(self, board_id: str, name: str):
        self.id = board_id
        self.name = name
        self._columns: list[Column] = []

    @property
    def columns(self) -> list[Column]:
        return list(self._columns)

    def add_column(self, column: Column) -> None:
        if any(existing.id == column.id for existing in self._columns):
            raise ValidationError(
                f"Column {column.id} already exists"
            )
        self._columns.append(column)

    def column(self, column_id: int) -> Column:
        for column in self._columns:
            if column.id == column_id:
                return column
        raise NotFoundError(f"Column {column_id} not found")

    def remove_column(self, column_id: int) -> None:
        column = self.column(column_id)
        if column.tasks:
            raise ValidationError(
                f"Column {column_id} still has tasks"
            )
        self._columns = [
            existing
            for existing in self._columns
            if existing.id != column_id
        ]

    def column_of_task(self, task_id: UUID) -> Column:
        for column in self._columns:
            if column.contains(task_id):
                return column
        raise NotFoundError(
            f"Task {task_id} not found on board {self.id}"
        )

    def move_task(self, task_id: UUID, new_column_id: int) -> None:
        source = self.column_of_task(task_id)
        target = self.column(new_column_id)
        target.add_task(source.take_task(task_id))

    def delete_task(self, task_id: UUID) -> None:
        self.column_of_task(task_id).remove_task(task_id)
