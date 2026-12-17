"""Maps domain objects to the JSON shapes returned by the API."""

from src.domain.board import Board
from src.domain.task import Task


def task_to_dict(task: Task) -> dict:
    return {
        "id": str(task.id),
        "title": task.title,
        "description": task.description,
    }


def board_to_dict(board: Board) -> dict:
    return {
        "id": board.id,
        "name": board.name,
        "columns": [
            {
                "id": column.id,
                "name": column.name,
                "tasks": [
                    task_to_dict(task) for task in column.tasks
                ],
            }
            for column in board.columns
        ],
    }


def board_summary(board: Board) -> dict:
    return {"id": board.id, "name": board.name}
