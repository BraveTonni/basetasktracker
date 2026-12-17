# Base application

Kanban task tracker. Domain events go to the event bus.

## Event bus

Set env vars (see `.env.example`):

```bash
EVENT_BUS_URL=http://localhost:8000
EVENT_BUS_TOKEN=<jwt from bus cli>
EVENT_BUS_SENDER=kanban
```

Without `EVENT_BUS_TOKEN` the app runs standalone and publishes nothing.

Published kinds:

| Kind | When |
|---|---|
| `kanban.task.created` | task added to column |
| `kanban.task.moved` | task moved between columns |
| `kanban.task.deleted` | task removed |

## Run

Web UI + API (FastAPI):

```bash
uv run uvicorn src.api:app --host 0.0.0.0 --port 8080
```

Open http://localhost:8080 — kanban UI is served from `/`,
REST API lives under `/api` (OpenAPI docs at `/docs`).

Console demo:

```bash
uv run main.py
```

## API

| Method | Path | Description |
|---|---|---|
| GET | `/api/boards` | list boards |
| POST | `/api/boards` | create board `{name, id?, columns?}` |
| GET | `/api/boards/{id}` | board with columns and tasks |
| POST | `/api/boards/{id}/tasks` | create task `{column_id, title, description?}` |
| PATCH | `/api/boards/{id}/tasks/{task_id}` | move task `{column_id}` |
| DELETE | `/api/boards/{id}/tasks/{task_id}` | delete task |
