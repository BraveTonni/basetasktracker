"""HTTP endpoints: thin handlers over the application service."""

import json
from uuid import UUID, uuid4

from fastapi import FastAPI
from fastapi.responses import StreamingResponse

from src.application.kanban import KanbanService
from src.config import DEFAULT_COLUMNS
from src.infrastructure.bus.hub import EventHub
from src.web.presenter import board_summary, board_to_dict, task_to_dict
from src.web.schemas import BoardCreate, TaskCreate, TaskMove


def register_routes(
    app: FastAPI, service: KanbanService, hub: EventHub
) -> None:
    """Register every REST and SSE route on the app."""

    @app.get("/api/health")
    def health() -> dict:
        return {"status": "ok"}

    @app.get("/api/boards")
    def list_boards() -> list[dict]:
        return [
            board_summary(board) for board in service.list_boards()
        ]

    @app.post("/api/boards", status_code=201)
    def create_board(payload: BoardCreate) -> dict:
        columns = DEFAULT_COLUMNS
        if payload.columns:
            columns = [(c.id, c.name) for c in payload.columns]
        board_id = payload.id or uuid4().hex[:8]
        board = service.create_board(board_id, payload.name, columns)
        return board_to_dict(board)

    @app.get("/api/boards/{board_id}")
    def get_board(board_id: str) -> dict:
        return board_to_dict(service.get_board(board_id))

    @app.post(
        "/api/boards/{board_id}/tasks", status_code=201
    )
    def create_task(board_id: str, payload: TaskCreate) -> dict:
        task = service.create_task(
            board_id,
            payload.column_id,
            payload.title,
            payload.description,
        )
        return task_to_dict(task)

    @app.patch(
        "/api/boards/{board_id}/tasks/{task_id}"
    )
    def move_task(
        board_id: str, task_id: UUID, payload: TaskMove
    ) -> dict:
        service.move_task(board_id, task_id, payload.column_id)
        return {"status": "ok"}

    @app.delete(
        "/api/boards/{board_id}/tasks/{task_id}"
    )
    def delete_task(board_id: str, task_id: UUID) -> dict:
        service.delete_task(board_id, task_id)
        return {"status": "ok"}

    @app.get("/api/events")
    async def stream_events() -> StreamingResponse:
        """Server-sent events: every domain change, live."""
        queue = hub.subscribe()

        async def generator():
            try:
                while True:
                    event = await queue.get()
                    data = json.dumps(event, ensure_ascii=False)
                    yield f"data: {data}\n\n"
            finally:
                hub.unsubscribe(queue)

        return StreamingResponse(
            generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )
