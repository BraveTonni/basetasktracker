"""Composition root: wires configuration, infrastructure and web."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from src import config
from src.application.kanban import KanbanService
from src.application.ports import BoardRepository, EventBus, EventBusError
from src.config import load_env
from src.infrastructure.bus import bus_from_env
from src.infrastructure.bus.fanout import FanOutBus
from src.infrastructure.bus.hub import EventHub
from src.infrastructure.repository.sqlite import SqliteBoardRepository
from src.web.errors import register_error_handlers
from src.web.routers.boards import boards_router
from src.web.routers.events import events_router
from src.web.routers.health import health_router

STATIC_DIR = Path(__file__).parent / "static"


def create_app(
    repository: BoardRepository | None = None,
    inner_bus: EventBus | None = None,
    seed: bool = True,
) -> FastAPI:
    """Build the application.

    Defaults: SQLite storage and the bus picked from the
    environment. ``repository`` and ``inner_bus`` exist so tests
    can inject in-process doubles.
    """
    load_env()
    hub = EventHub()
    bus = FanOutBus(inner_bus or bus_from_env(), hub)

    if repository is None:
        config.data_dir().mkdir(parents=True, exist_ok=True)
        repository = SqliteBoardRepository(config.db_path())
    service = KanbanService(repository, bus)

    app = FastAPI(title="Task Tracker", version="0.2.0")
    register_error_handlers(app)
    app.include_router(health_router())
    app.include_router(boards_router(service))
    app.include_router(events_router(hub))
    if seed:
        _seed(service)
    app.mount(
        "/", StaticFiles(directory=STATIC_DIR, html=True), name="static"
    )
    return app


def _seed(service: KanbanService) -> None:
    """Create a demo board so the UI is not empty on first run."""
    if service.list_boards():
        return
    try:
        service.create_board(
            "board-1", "My Kanban", config.DEFAULT_COLUMNS
        )
        service.create_task(
            "board-1", 1, "Write DDD example"
        )
    except EventBusError as error:
        # Best-effort bootstrap: start even if the bus is down.
        print(f"seed: event bus unavailable: {error}")
