"""Connect 4 board representation and rules.

The board is a 7-column by 6-row grid.  Internally it uses a bitboard with
seven bits per column: six playable cells plus one unused sentinel bit at the
top.  The sentinel bit prevents horizontal and diagonal bit shifts from
wrapping between columns.

Two integers describe a position:

``position``
    Stones belonging to the player whose turn it is.
``mask``
    All stones on the board.

The public API also exposes the familiar list-of-columns view used in the
Phase 2 design.  Moves are made and unmade in place; the search never copies
the board.
"""

from __future__ import annotations

from typing import Iterable, Iterator

ROWS = 6
COLS = 7
WIN_LENGTH = 4
EMPTY = 0
RED = 1
YELLOW = 2

COLUMN_BITS = ROWS + 1  # 6 playable rows + 1 sentinel bit

# Center-first column preference used by move ordering.
CENTER_ORDER: tuple[int, ...] = (3, 2, 4, 1, 5, 0, 6)

BOTTOM_MASK: tuple[int, ...] = tuple(1 << (COLUMN_BITS * col) for col in range(COLS))
COLUMN_MASK: tuple[int, ...] = tuple(
    ((1 << ROWS) - 1) << (COLUMN_BITS * col) for col in range(COLS)
)
TOP_MASK: tuple[int, ...] = tuple(
    1 << (COLUMN_BITS * col + ROWS - 1) for col in range(COLS)
)
PLAYABLE_MASK: int = sum(COLUMN_MASK)

# Four-bit line checks: vertical, horizontal, and the two diagonals.
_WIN_SHIFTS: tuple[int, ...] = (1, COLUMN_BITS, COLUMN_BITS - 1, COLUMN_BITS + 1)


class IllegalMoveError(ValueError):
    """Raised when a move targets a full column or an invalid column."""


def _has_four(stones: int) -> bool:
    """Return True if ``stones`` contains four in a row."""

    for shift in _WIN_SHIFTS:
        pairs = stones & (stones >> shift)
        if pairs & (pairs >> (2 * shift)):
            return True
    return False


class Board:
    """Mutable Connect 4 position with make/unmake support."""

    __slots__ = ("position", "mask", "current_player", "heights", "history")

    def __init__(self) -> None:
        self.position: int = 0
        self.mask: int = 0
        self.current_player: int = RED
        self.heights: list[int] = [0] * COLS
        # Each entry is (column, move_bit).  The move bit is the exact cell
        # occupied, which makes undo an XOR operation.
        self.history: list[tuple[int, int]] = []

    # ------------------------------------------------------------------
    # Constructors / copies
    # ------------------------------------------------------------------
    @classmethod
    def from_moves(cls, moves: Iterable[int]) -> "Board":
        """Build a board by playing ``moves`` from the empty position."""

        board = cls()
        for col in moves:
            board.make_move(col)
        return board

    def copy(self) -> "Board":
        board = Board()
        board.position = self.position
        board.mask = self.mask
        board.current_player = self.current_player
        board.heights = self.heights.copy()
        board.history = self.history.copy()
        return board

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------
    @property
    def opponent(self) -> int:
        return YELLOW if self.current_player == RED else RED

    @property
    def move_count(self) -> int:
        return len(self.history)

    @property
    def last_move(self) -> int | None:
        return self.history[-1][0] if self.history else None

    def stones(self, player: int) -> int:
        """Return the bitboard of stones belonging to ``player``."""

        if player == self.current_player:
            return self.position
        if player == self.opponent:
            return self.mask ^ self.position
        raise ValueError(f"invalid player: {player!r}")

    def is_legal(self, col: int) -> bool:
        return isinstance(col, int) and 0 <= col < COLS and self.heights[col] < ROWS

    def legal_moves(self) -> list[int]:
        """Return legal columns in ascending order."""

        return [col for col in range(COLS) if self.heights[col] < ROWS]

    def is_full(self) -> bool:
        return self.mask.bit_count() == ROWS * COLS

    def cell(self, row: int, col: int) -> int:
        """Return EMPTY, RED, or YELLOW at ``row`` (0 = bottom), ``col``."""

        if not (0 <= row < ROWS and 0 <= col < COLS):
            raise IndexError(f"cell out of range: row={row}, col={col}")
        bit = 1 << (COLUMN_BITS * col + row)
        if not (self.mask & bit):
            return EMPTY
        return self.current_player if (self.position & bit) else self.opponent

    def column(self, col: int) -> list[int]:
        """Return one column from bottom to top."""

        if not 0 <= col < COLS:
            raise IndexError(f"column out of range: {col}")
        return [self.cell(row, col) for row in range(self.heights[col])]

    @property
    def columns(self) -> list[list[int]]:
        """List-of-columns view (bottom to top) matching the Phase 2 design."""

        return [self.column(col) for col in range(COLS)]

    def winner(self) -> int:
        """Return RED, YELLOW, or EMPTY if nobody has four in a row."""

        if _has_four(self.position):
            return self.current_player
        if _has_four(self.mask ^ self.position):
            return self.opponent
        return EMPTY

    def last_move_won(self) -> bool:
        """Return True if the player who made the most recent move won."""

        if not self.history:
            return False
        mover = self.opponent  # current_player already switched after the move
        return _has_four(self.stones(mover))

    def is_draw(self) -> bool:
        return self.is_full() and self.winner() == EMPTY

    def is_terminal(self) -> bool:
        return self.winner() != EMPTY or self.is_full()

    def _move_bit(self, col: int) -> int:
        return (self.mask + BOTTOM_MASK[col]) & COLUMN_MASK[col]

    def is_winning_move(self, col: int, player: int | None = None) -> bool:
        """Return True if ``player`` would win immediately by playing ``col``."""

        if not self.is_legal(col):
            return False
        player = self.current_player if player is None else player
        return _has_four(self.stones(player) | self._move_bit(col))

    def immediate_winning_moves(self, player: int | None = None) -> list[int]:
        """Return legal columns that win immediately for ``player``."""

        player = self.current_player if player is None else player
        stones = self.stones(player)
        return [
            col
            for col in self.legal_moves()
            if _has_four(stones | self._move_bit(col))
        ]

    # ------------------------------------------------------------------
    # Mutation
    # ------------------------------------------------------------------
    def make_move(self, col: int) -> None:
        """Drop the current player's disc into ``col``."""

        if not self.is_legal(col):
            raise IllegalMoveError(f"column {col} is full or invalid")
        move = self._move_bit(col)
        # Switch perspective: the old opponent becomes the player to move.
        self.position ^= self.mask
        self.mask |= move
        self.history.append((col, move))
        self.heights[col] += 1
        self.current_player = self.opponent

    def undo_move(self) -> int:
        """Undo the most recent move and return its column."""

        if not self.history:
            raise IndexError("no moves to undo")
        col, move = self.history.pop()
        self.mask ^= move
        self.position ^= self.mask
        self.heights[col] -= 1
        self.current_player = self.opponent
        return col

    # ------------------------------------------------------------------
    # Convenience helpers
    # ------------------------------------------------------------------
    def iter_cells(self) -> Iterator[tuple[int, int, int]]:
        """Yield ``(row, col, value)`` for all playable cells."""

        for row in range(ROWS):
            for col in range(COLS):
                yield row, col, self.cell(row, col)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Board):
            return NotImplemented
        return (
            self.position == other.position
            and self.mask == other.mask
            and self.current_player == other.current_player
            and self.heights == other.heights
            and self.history == other.history
        )

    def __str__(self) -> str:
        symbols = ".RY"
        lines = []
        for row in range(ROWS - 1, -1, -1):
            lines.append(" ".join(symbols[self.cell(row, col)] for col in range(COLS)))
        lines.append(" ".join(str(col) for col in range(COLS)))
        return "\n".join(lines)

    def __repr__(self) -> str:
        moves = [col for col, _ in self.history]
        return f"Board.from_moves({moves!r})"
