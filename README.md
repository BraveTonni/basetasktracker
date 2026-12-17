# Base application

Kanban task tracker. Domain events go to the event bus; the web UI
receives them back over SSE for live updates.

## Architecture

Layered, dependencies point inwards only:

```
web  ->  application  ->  domain  <-  infrastructure
```

| Layer | Package | Responsibility |
|---|---|---|
| Domain | `src/domain` | `Board`/`Column`/`Task` invariants, typed errors |
| Application | `src/application` | `KanbanService` use-cases, ports (`BoardRepository`, `EventBus`) |
| Infrastructure | `src/infrastructure` | bus adapters (HTTP/memory), SSE hub, SQLite/in-memory repositories |
| Web | `src/web` | composition root (`create_app`), REST + SSE routes, schemas, presenter, error handlers, static UI |

The composition root is `src/web/app.py::create_app` — it loads
`.env`, picks the bus and storage, and wires everything together.
Routes never contain business logic; the domain never imports
anything from the outer layers.

## Event bus

Local bus (Docker, from `~/Downloads/event-bus (3)/event-bus`):

```bash
make bus-up       # start web + postgres
make bus-token    # issue a fresh JWT for the kanban client
make bus-status   # health check
```

Put the result into `.env` (see `.env.example`):

```bash
EVENT_BUS_URL=http://localhost:8000
EVENT_BUS_TOKEN=<jwt from make bus-token>
EVENT_BUS_SENDER=kanban
```

Without `EVENT_BUS_TOKEN` the app runs standalone and publishes
nothing outside the process.

Published kinds:

| Kind | When |
|---|---|
| `kanban.board.created` | board created |
| `kanban.column.added` | column added to board |
| `kanban.column.removed` | empty column removed |
| `kanban.task.created` | task added to column |
| `kanban.task.moved` | task moved between columns |
| `kanban.task.deleted` | task removed |

Every domain change is also fanned out to `GET /api/v1/events`
(Server-Sent Events), which the UI uses to refresh live.

## Storage

SQLite file at `DATA_DIR/kanban.db` (default `data/kanban.db`).
The schema is created on startup; no migrations needed.

## Run

Web UI + API (FastAPI):

```bash
make run    # or: uv run uvicorn src.web.app:create_app --factory --host 0.0.0.0 --port 8080
```

Open http://localhost:8080 — kanban UI is served from `/`,
REST API lives under `/api/v1` (OpenAPI docs at `/docs`).
`make help` lists all targets (run, test, lint, bus-*).

## Tests

```bash
make test   # or: uv run pytest
```

## API

All endpoints are versioned: `/api/v1`.

| Method | Path | Description |
|---|---|---|
| GET | `/api/v1/health` | liveness check |
| GET | `/api/v1/boards` | list boards |
| POST | `/api/v1/boards` | create board `{name, id?, columns?}` |
| GET | `/api/v1/boards/{id}` | board with columns and tasks |
| POST | `/api/v1/boards/{id}/columns` | add column `{name, id?}` (id = max+1) |
| DELETE | `/api/v1/boards/{id}/columns/{column_id}` | remove empty column |
| POST | `/api/v1/boards/{id}/tasks` | create task `{column_id, title, description?}` |
| PATCH | `/api/v1/boards/{id}/tasks/{task_id}` | move task `{column_id}` |
| DELETE | `/api/v1/boards/{id}/tasks/{task_id}` | delete task |
| GET | `/api/v1/events` | SSE stream of domain events |

Errors: `404` unknown board/column/task, `400` domain rule
violation, `422` invalid payload, `502` event bus unavailable.
