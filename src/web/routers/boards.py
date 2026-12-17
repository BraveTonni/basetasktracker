"""Board and task endpoints."""

from uuid import UUID, uuid4

from fastapi import APIRouter

from src.application.kanban import KanbanService
from src.config import DEFAULT_COLUMNS
from src.web.presenter import (
    board_summary,
    board_to_dict,
    task_to_dict,
)
from src.web.schemas import BoardCreate, ColumnAdd, TaskCreate, TaskMove


def boards_router(service: KanbanService) -> APIRouter:
    """Build the /api/v1/boards router bound to a service."""
    router = APIRouter(prefix="/api/v1", tags=["boards"])

    @router.get("/boards")
    def list_boards() -> list[dict]:
        return [
            board_summary(board) for board in service.list_boards()
        ]

    @router.post("/boards", status_code=201)
    def create_board(payload: BoardCreate) -> dict:
        columns = DEFAULT_COLUMNS
        if payload.columns:
            columns = [(c.id, c.name) for c in payload.columns]
        board_id = payload.id or uuid4().hex[:8]
        board = service.create_board(
            board_id, payload.name, columns
        )
        return board_to_dict(board)

    @router.get("/boards/{board_id}")
    def get_board(board_id: str) -> dict:
        return board_to_dict(service.get_board(board_id))

    @router.post(
        "/boards/{board_id}/columns", status_code=201
    )
    def add_column(board_id: str, payload: ColumnAdd) -> dict:
        service.add_column(board_id, payload.name, payload.id)
        return board_to_dict(service.get_board(board_id))

    @router.delete("/boards/{board_id}/columns/{column_id}")
    def remove_column(board_id: str, column_id: int) -> dict:
        service.remove_column(board_id, column_id)
        return {"status": "ok"}

    @router.post(
        "/boards/{board_id}/tasks", status_code=201
    )
    def create_task(board_id: str, payload: TaskCreate) -> dict:
        task = service.create_task(
            board_id,
            payload.column_id,
            payload.title,
            payload.description,
        )
        return task_to_dict(task)

    @router.patch("/boards/{board_id}/tasks/{task_id}")
    def move_task(
        board_id: str, task_id: UUID, payload: TaskMove
    ) -> dict:
        service.move_task(board_id, task_id, payload.column_id)
        return {"status": "ok"}

    @router.delete("/boards/{board_id}/tasks/{task_id}")
    def delete_task(board_id: str, task_id: UUID) -> dict:
        service.delete_task(board_id, task_id)
        return {"status": "ok"}

    return router
