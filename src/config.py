import os
from pathlib import Path

DEFAULT_COLUMNS: list[tuple[int, str]] = [
    (1, "To Do"),
    (2, "In Progress"),
    (3, "Done"),
]


def load_env(path: str | Path = ".env") -> None:
    """Load KEY=VALUE lines from a .env file into os.environ.

    Existing environment variables are never overridden.
    """
    file = Path(path)
    if not file.is_file():
        return
    for line in file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def data_dir() -> Path:
    return Path(os.environ.get("DATA_DIR", "data"))


def db_path() -> Path:
    """Path of the SQLite database file inside the data directory."""
    return data_dir() / "kanban.db"
