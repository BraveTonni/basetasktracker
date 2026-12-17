"""SQLite board repository on the standard library driver."""

import sqlite3
from pathlib import Path
from uuid import UUID

from src.application.ports import BoardRepository
from src.domain.board import Board
from src.domain.column import Column
from src.domain.task import Task

_SCHEMA = """
CREATE TABLE IF NOT EXISTS boards (
    id   TEXT PRIMARY KEY,
    name TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS columns (
    board_id  TEXT NOT NULL,
    id        INTEGER NOT NULL,
    name      TEXT NOT NULL,
    position  INTEGER NOT NULL,
    PRIMARY KEY (board_id, id)
);
CREATE TABLE IF NOT EXISTS tasks (
    id          TEXT PRIMARY KEY,
    board_id    TEXT NOT NULL,
    column_id   INTEGER NOT NULL,
    title       TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    position    INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_tasks_board
    ON tasks (board_id, column_id, position);
"""


class SqliteBoardRepository(BoardRepository):
    """Persists boards in SQLite.

    ``save`` replaces the whole aggregate in one transaction:
    simple, correct for a kanban-sized dataset, no ORM.
    A fresh connection per call keeps it thread-safe under the
    FastAPI threadpool.
    """

    def __init__(self, path: str | Path):
        self._path = str(path)
        with self._connect() as conn:
            conn.executescript(_SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self._path)

    def get(self, board_id: str) -> Board | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT name FROM boards WHERE id = ?", (board_id,)
            ).fetchone()
            if row is None:
                return None
            board = Board(board_id, row[0])
            columns = conn.execute(
                "SELECT id, name, position FROM columns "
                "WHERE board_id = ? ORDER BY position, id",
                (board_id,),
            ).fetchall()
            for column_id, name, position in columns:
                board.add_column(Column(column_id, name, position))
            tasks = conn.execute(
                "SELECT id, column_id, title, description, position "
                "FROM tasks WHERE board_id = ? "
                "ORDER BY position, id",
                (board_id,),
            ).fetchall()
            for task_id, column_id, title, description, position in tasks:
                board.column(column_id).tasks.append(
                    Task(
                        id=UUID(task_id),
                        title=title,
                        description=description,
                        order=position,
                    )
                )
            return board

    def list(self) -> list[Board]:
        with self._connect() as conn:
            ids = [
                row[0]
                for row in conn.execute(
                    "SELECT id FROM boards ORDER BY id"
                ).fetchall()
            ]
        return [
            board
            for board_id in ids
            if (board := self.get(board_id)) is not None
        ]

    def save(self, board: Board) -> None:
        with self._connect() as conn:
            conn.execute(
                "DELETE FROM tasks WHERE board_id = ?", (board.id,)
            )
            conn.execute(
                "DELETE FROM columns WHERE board_id = ?", (board.id,)
            )
            conn.execute(
                "INSERT OR REPLACE INTO boards (id, name) VALUES (?, ?)",
                (board.id, board.name),
            )
            for column in board.columns:
                conn.execute(
                    "INSERT INTO columns "
                    "(board_id, id, name, position) VALUES (?, ?, ?, ?)",
                    (board.id, column.id, column.name, column.order),
                )
                for task in column.tasks:
                    conn.execute(
                        "INSERT INTO tasks "
                        "(id, board_id, column_id, title, description, "
                        "position) VALUES (?, ?, ?, ?, ?, ?)",
                        (
                            str(task.id),
                            board.id,
                            column.id,
                            task.title,
                            task.description,
                            task.order,
                        ),
                    )
