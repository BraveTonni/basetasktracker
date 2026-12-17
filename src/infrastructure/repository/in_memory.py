"""Board repository that keeps everything in memory."""

from src.application.ports import BoardRepository
from src.domain.board import Board


class InMemoryBoardRepository(BoardRepository):
    """Dict-backed store; state is lost on process exit."""

    def __init__(self):
        self._storage: dict[str, Board] = {}

    def get(self, board_id: str) -> Board | None:
        return self._storage.get(board_id)

    def list(self) -> list[Board]:
        return list(self._storage.values())

    def save(self, board: Board) -> None:
        self._storage[board.id] = board
