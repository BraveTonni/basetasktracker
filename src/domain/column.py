from dataclasses import dataclass, field
from uuid import UUID

from .errors import NotFoundError, ValidationError
from .task import Task


@dataclass
class Column:
    """Ordered list of tasks inside a board column."""

    id: int
    name: str
    order: int
    tasks: list[Task] = field(default_factory=list)

    def contains(self, task_id: UUID) -> bool:
        return any(task.id == task_id for task in self.tasks)

    def add_task(self, task: Task) -> None:
        if self.contains(task.id):
            raise ValidationError(
                f"task {task.id} already exists in column {self.id}"
            )
        task.order = len(self.tasks) + 1
        self.tasks.append(task)

    def take_task(self, task_id: UUID) -> Task:
        for index, task in enumerate(self.tasks):
            if task.id == task_id:
                return self.tasks.pop(index)
        raise NotFoundError(
            f"task {task_id} not found in column {self.id}"
        )

    def remove_task(self, task_id: UUID) -> None:
        self.take_task(task_id)
