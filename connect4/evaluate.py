"""Hand-written evaluation function for Connect 4.

The evaluator scans all 69 four-cell windows on the board:

* 24 horizontal,
* 21 vertical,
* 24 diagonal.

A window that contains stones of both colours can never become a line, so it
scores zero.  The remaining windows use the five Phase 2 weights:

    3 ours + 1 empty   +100
    3 theirs + 1 empty -120
    2 ours + 2 empty   +10
    2 theirs + 2 empty -12
    centre disc bonus  +3 per disc

The centre bonus is applied to zero-indexed columns (2, 3, 4).  Phase 2
described "four middle columns", but a seven-column board has no symmetric set
of four; the three true centre columns are used instead and the set is kept
configurable.
"""

from __future__ import annotations

from dataclasses import dataclass

from connect4.board import COLUMN_BITS, COLUMN_MASK, COLS, ROWS, Board

WINDOW_SIZE = 4
DEFAULT_CENTER_COLUMNS: tuple[int, ...] = (2, 3, 4)
FOUR_SCORE = 1_000_000


def _build_window_cells() -> tuple[tuple[tuple[int, int], ...], ...]:
    cells: list[tuple[tuple[int, int], ...]] = []

    # Horizontal: 6 rows x 4 starting columns = 24.
    for row in range(ROWS):
        for col in range(COLS - WINDOW_SIZE + 1):
            cells.append(tuple((row, col + i) for i in range(WINDOW_SIZE)))

    # Vertical: 7 columns x 3 starting rows = 21.
    for col in range(COLS):
        for row in range(ROWS - WINDOW_SIZE + 1):
            cells.append(tuple((row + i, col) for i in range(WINDOW_SIZE)))

    # Diagonal up-right: 3 starting rows x 4 starting columns = 12.
    for row in range(ROWS - WINDOW_SIZE + 1):
        for col in range(COLS - WINDOW_SIZE + 1):
            cells.append(tuple((row + i, col + i) for i in range(WINDOW_SIZE)))

    # Diagonal down-right: 3 starting rows (top end) x 4 columns = 12.
    for row in range(WINDOW_SIZE - 1, ROWS):
        for col in range(COLS - WINDOW_SIZE + 1):
            cells.append(tuple((row - i, col + i) for i in range(WINDOW_SIZE)))

    return tuple(cells)


WINDOW_CELLS = _build_window_cells()
WINDOWS: tuple[int, ...] = tuple(
    sum(1 << (COLUMN_BITS * col + row) for row, col in cells)
    for cells in WINDOW_CELLS
)
WINDOW_COUNT = len(WINDOWS)


@dataclass(frozen=True)
class EvalWeights:
    three: int = 100
    three_opponent: int = -120
    two: int = 10
    two_opponent: int = -12
    center: int = 3


class Evaluator:
    """Configurable evaluator with precomputed window and centre masks."""

    def __init__(
        self,
        weights: EvalWeights | None = None,
        center_columns: tuple[int, ...] = DEFAULT_CENTER_COLUMNS,
    ) -> None:
        columns = tuple(center_columns)
        for col in columns:
            if not 0 <= col < COLS:
                raise ValueError(f"invalid center column: {col}")
        self.weights = weights or EvalWeights()
        self.center_columns = columns
        self.center_mask = sum(COLUMN_MASK[col] for col in columns)

    def evaluate(self, board: Board) -> int:
        """Score ``board`` from the perspective of the player to move."""

        ours = board.stones(board.current_player)
        theirs = board.stones(board.opponent)
        winner = board.winner()
        if winner:
            return FOUR_SCORE if winner == board.current_player else -FOUR_SCORE

        score = 0
        w = self.weights
        for window in WINDOWS:
            mine = (ours & window).bit_count()
            other = (theirs & window).bit_count()
            if mine and other:
                continue  # blocked window
            if mine == 3:
                score += w.three
            elif other == 3:
                score += w.three_opponent
            elif mine == 2:
                score += w.two
            elif other == 2:
                score += w.two_opponent

        score += w.center * (
            (ours & self.center_mask).bit_count()
            - (theirs & self.center_mask).bit_count()
        )
        return score

    __call__ = evaluate


DEFAULT_EVALUATOR = Evaluator()


def evaluate(board: Board) -> int:
    """Evaluate ``board`` with the default Phase 2 weights."""

    return DEFAULT_EVALUATOR.evaluate(board)
