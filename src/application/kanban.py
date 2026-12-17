"""Kanban use-cases: load, apply rules, save, publish events."""

from uuid import UUID, uuid4

from src.application.ports import BoardRepository, EventBus
from src.domain.board import Board
from src.domain.column import Column
from src.domain.errors import NotFoundError
from src.domain.task import Task

BOARD_CREATED = "kanban.board.created"
COLUMN_ADDED = "kanban.column.added"
COLUMN_REMOVED = "kanban.column.removed"
TASK_CREATED = "kanban.task.created"
TASK_MOVED = "kanban.task.moved"
TASK_DELETED = "kanban.task.deleted"


class KanbanService:
    """Application service coordinating boards and tasks."""

    def __init__(self, repository: BoardRepository, events: EventBus):
        self._repository = repository
        self._events = events

    def list_boards(self) -> list[Board]:
        return self._repository.list()

    def get_board(self, board_id: str) -> Board:
        board = self._repository.get(board_id)
        if board is None:
            raise NotFoundError(f"Board {board_id} not found")
        return board

    def create_board(
        self, board_id: str, name: str, columns: list[tuple[int, str]]
    ) -> Board:
        board = Board(board_id, name)
        for column_id, column_name in columns:
            board.add_column(Column(column_id, column_name, column_id))
        self._repository.save(board)
        self._events.publish(
            BOARD_CREATED,
            {"board_id": board.id, "name": board.name},
            event_id=f"board.created:{board.id}",
        )
        return board

    def add_column(
        self, board_id: str, name: str, column_id: int | None = None
    ) -> Column:
        board = self.get_board(board_id)
        if column_id is None:
            column_id = max(
                (column.id for column in board.columns), default=0
            ) + 1
        column = Column(column_id, name, column_id)
        board.add_column(column)
        self._repository.save(board)
        self._events.publish(
            COLUMN_ADDED,
            {
                "board_id": board_id,
                "column_id": column_id,
                "name": name,
            },
            event_id=f"column.added:{board_id}:{column_id}",
        )
        return column

    def remove_column(self, board_id: str, column_id: int) -> None:
        board = self.get_board(board_id)
        board.remove_column(column_id)
        self._repository.save(board)
        self._events.publish(
            COLUMN_REMOVED,
            {"board_id": board_id, "column_id": column_id},
            event_id=f"column.removed:{board_id}:{column_id}",
        )

    def create_task(
        self,
        board_id: str,
        column_id: int,
        title: str,
        description: str = "",
    ) -> Task:
        board = self.get_board(board_id)
        column = board.column(column_id)
        task = Task(id=uuid4(), title=title, description=description)
        column.add_task(task)
        self._repository.save(board)
        self._events.publish(
            TASK_CREATED,
            {
                "board_id": board_id,
                "column_id": column_id,
                "task_id": str(task.id),
                "title": title,
                "description": description,
            },
            event_id=f"task.created:{task.id}",
        )
        return task

    def move_task(
        self, board_id: str, task_id: UUID, new_column_id: int
    ) -> None:
        board = self.get_board(board_id)
        source = board.column_of_task(task_id)
        board.move_task(task_id, new_column_id)
        self._repository.save(board)
        self._events.publish(
            TASK_MOVED,
            {
                "board_id": board_id,
                "task_id": str(task_id),
                "from_column_id": source.id,
                "to_column_id": new_column_id,
            },
        )

    def delete_task(self, board_id: str, task_id: UUID) -> None:
        board = self.get_board(board_id)
        board.delete_task(task_id)
        self._repository.save(board)
        self._events.publish(
            TASK_DELETED,
            {"board_id": board_id, "task_id": str(task_id)},
            event_id=f"task.deleted:{task_id}",
        )
