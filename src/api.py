import os
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from src.app import Application
from src.bus.http import HttpEventPublisher

STATIC_DIR = Path(__file__).parent / "static"

DEFAULT_COLUMNS = [
    (1, "To Do"),
    (2, "In Progress"),
    (3, "Done"),
]


class ColumnCreate(BaseModel):
    id: int = Field(ge=1)
    name: str = Field(min_length=1, max_length=100)


class BoardCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    id: str | None = Field(default=None, max_length=100, pattern=r"[\w-]+")
    columns: list[ColumnCreate] | None = None


class TaskCreate(BaseModel):
    column_id: int
    title: str = Field(min_length=1, max_length=300)
    description: str = Field(default="", max_length=2000)


class TaskMove(BaseModel):
    column_id: int


def build_application() -> Application:
    events = None
    if os.environ.get("EVENT_BUS_TOKEN"):
        events = HttpEventPublisher.from_env()
    return Application(events=events)


def _seed(application: Application) -> None:
    if application.list_boards():
        return
    application.create_board("board-1", "My Kanban", DEFAULT_COLUMNS)
    application.create_task("board-1", 1, "Write DDD example")


def _as_http_error(error: ValueError) -> HTTPException:
    status = 404 if "not found" in str(error) else 400
    return HTTPException(status_code=status, detail=str(error))


def create_app(application: Application | None = None) -> FastAPI:
    application = application or build_application()

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        _seed(application)
        yield

    app = FastAPI(title="Task Tracker", version="0.1.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/api/health")
    def health() -> dict:
        return {"status": "ok"}

    @app.get("/api/boards")
    def list_boards() -> list[dict]:
        return application.list_boards()

    @app.post("/api/boards", status_code=201)
    def create_board(payload: BoardCreate) -> dict:
        columns = None
        if payload.columns:
            columns = [(c.id, c.name) for c in payload.columns]
        board_id = payload.id or uuid.uuid4().hex[:8]
        try:
            application.create_board(
                board_id, payload.name, columns or DEFAULT_COLUMNS
            )
        except ValueError as error:
            raise _as_http_error(error) from error
        return application.get_board(board_id)

    @app.get("/api/boards/{board_id}")
    def get_board(board_id: str) -> dict:
        try:
            return application.get_board(board_id)
        except ValueError as error:
            raise _as_http_error(error) from error

    @app.post("/api/boards/{board_id}/tasks", status_code=201)
    def create_task(board_id: str, payload: TaskCreate) -> dict:
        try:
            return application.create_task(
                board_id,
                payload.column_id,
                payload.title,
                payload.description,
            )
        except ValueError as error:
            raise _as_http_error(error) from error

    @app.patch("/api/boards/{board_id}/tasks/{task_id}")
    def move_task(board_id: str, task_id: str, payload: TaskMove) -> dict:
        try:
            return application.move_task(board_id, task_id, payload.column_id)
        except ValueError as error:
            raise _as_http_error(error) from error

    @app.delete("/api/boards/{board_id}/tasks/{task_id}")
    def delete_task(board_id: str, task_id: str) -> dict:
        try:
            return application.delete_task(board_id, task_id)
        except ValueError as error:
            raise _as_http_error(error) from error

    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("src.api:app", host="0.0.0.0", port=8080, reload=True)
