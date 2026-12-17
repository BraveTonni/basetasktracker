import pytest
from fastapi.testclient import TestClient

from src.infrastructure.bus.memory import MemoryEventBus
from src.infrastructure.repository.in_memory import (
    InMemoryBoardRepository,
)
from src.web.app import create_app


@pytest.fixture
def repository() -> InMemoryBoardRepository:
    return InMemoryBoardRepository()


@pytest.fixture
def events() -> MemoryEventBus:
    return MemoryEventBus()


@pytest.fixture
def client(
    repository: InMemoryBoardRepository, events: MemoryEventBus
) -> TestClient:
    app = create_app(
        repository=repository, inner_bus=events, seed=False
    )
    with TestClient(app) as test_client:
        yield test_client
