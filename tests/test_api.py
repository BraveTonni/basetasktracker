from fastapi.testclient import TestClient

from src.application.ports import EventBus, EventBusError
from src.infrastructure.repository.in_memory import (
    InMemoryBoardRepository,
)
from src.web.app import create_app

COLUMNS = [{"id": 1, "name": "To Do"}, {"id": 2, "name": "Done"}]


def test_health(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_task_lifecycle(client: TestClient) -> None:
    created = client.post(
        "/api/v1/boards", json={"name": "QA", "columns": COLUMNS}
    )
    assert created.status_code == 201
    board_id = created.json()["id"]

    task = client.post(
        f"/api/v1/boards/{board_id}/tasks",
        json={"column_id": 1, "title": "first"},
    )
    assert task.status_code == 201
    task_id = task.json()["id"]

    moved = client.patch(
        f"/api/v1/boards/{board_id}/tasks/{task_id}",
        json={"column_id": 2},
    )
    assert moved.status_code == 200

    board = client.get(f"/api/v1/boards/{board_id}").json()
    assert board["columns"][1]["tasks"][0]["id"] == task_id

    deleted = client.delete(
        f"/api/v1/boards/{board_id}/tasks/{task_id}"
    )
    assert deleted.status_code == 200

    board = client.get(f"/api/v1/boards/{board_id}").json()
    assert all(not column["tasks"] for column in board["columns"])


def test_list_boards(client: TestClient) -> None:
    client.post("/api/v1/boards", json={"name": "One"})
    client.post("/api/v1/boards", json={"name": "Two"})
    boards = client.get("/api/v1/boards").json()
    assert sorted(b["name"] for b in boards) == ["One", "Two"]


def test_column_lifecycle(client: TestClient) -> None:
    created = client.post(
        "/api/v1/boards", json={"name": "QA", "columns": COLUMNS}
    )
    board_id = created.json()["id"]

    added = client.post(
        f"/api/v1/boards/{board_id}/columns",
        json={"name": "Review"},
    )
    assert added.status_code == 201
    ids = [column["id"] for column in added.json()["columns"]]
    assert 3 in ids

    removed = client.delete(
        f"/api/v1/boards/{board_id}/columns/3"
    )
    assert removed.status_code == 200
    ids = [
        column["id"]
        for column in client.get(
            f"/api/v1/boards/{board_id}"
        ).json()["columns"]
    ]
    assert 3 not in ids


def test_delete_non_empty_column_returns_400(
    client: TestClient,
) -> None:
    created = client.post(
        "/api/v1/boards", json={"name": "QA", "columns": COLUMNS}
    )
    board_id = created.json()["id"]
    client.post(
        f"/api/v1/boards/{board_id}/tasks",
        json={"column_id": 1, "title": "t"},
    )

    response = client.delete(
        f"/api/v1/boards/{board_id}/columns/1"
    )
    assert response.status_code == 400


def test_delete_unknown_column_returns_404(
    client: TestClient,
) -> None:
    created = client.post(
        "/api/v1/boards", json={"name": "QA", "columns": COLUMNS}
    )
    board_id = created.json()["id"]

    response = client.delete(
        f"/api/v1/boards/{board_id}/columns/99"
    )
    assert response.status_code == 404


def test_unknown_board_returns_404(client: TestClient) -> None:
    response = client.get("/api/v1/boards/nope")
    assert response.status_code == 404


def test_unknown_task_returns_404(client: TestClient) -> None:
    created = client.post(
        "/api/v1/boards", json={"name": "QA", "columns": COLUMNS}
    )
    board_id = created.json()["id"]
    response = client.patch(
        f"/api/v1/boards/{board_id}/tasks/"
        "11111111-1111-1111-1111-111111111111",
        json={"column_id": 2},
    )
    assert response.status_code == 404


def test_duplicate_columns_return_400(client: TestClient) -> None:
    response = client.post(
        "/api/v1/boards",
        json={
            "name": "broken",
            "columns": [
                {"id": 1, "name": "A"},
                {"id": 1, "name": "B"},
            ],
        },
    )
    assert response.status_code == 400


def test_empty_title_returns_422(client: TestClient) -> None:
    created = client.post(
        "/api/v1/boards", json={"name": "QA", "columns": COLUMNS}
    )
    board_id = created.json()["id"]
    response = client.post(
        f"/api/v1/boards/{board_id}/tasks",
        json={"column_id": 1, "title": ""},
    )
    assert response.status_code == 422


class FailingBus(EventBus):
    def publish(
        self, kind: str, payload: dict, event_id: str | None = None
    ) -> dict:
        raise EventBusError("boom")


def test_bus_failure_returns_502() -> None:
    app = create_app(
        repository=InMemoryBoardRepository(),
        inner_bus=FailingBus(),
        seed=False,
    )
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/boards", json={"name": "QA"}
        )
    assert response.status_code == 502
