"""Naive reference implementation of Connect 4 rules.

This module deliberately shares no code with ``connect4.board``.  It stores a
plain 6x7 grid and rescans the whole board after every move to detect a win.
The differential test plays random games with both implementations and
compares their state after every move.
"""

from __future__ import annotations

ROWS = 6
COLS = 7
EMPTY = 0
RED = 1
YELLOW = 2


class ReferenceBoard:
    def __init__(self) -> None:
        self.grid = [[EMPTY for _ in range(COLS)] for _ in range(ROWS)]
        self.current_player = RED
        self.history: list[tuple[int, int]] = []

    def legal_moves(self) -> list[int]:
        return [col for col in range(COLS) if self.grid[ROWS - 1][col] == EMPTY]

    def is_full(self) -> bool:
        return all(self.grid[ROWS - 1][col] != EMPTY for col in range(COLS))

    def cell(self, row: int, col: int) -> int:
        return self.grid[row][col]

    @property
    def columns(self) -> list[list[int]]:
        result = []
        for col in range(COLS):
            column = []
            for row in range(ROWS):
                value = self.grid[row][col]
                if value == EMPTY:
                    break
                column.append(value)
            result.append(column)
        return result

    def make_move(self, col: int) -> None:
        if col not in self.legal_moves():
            raise ValueError(f"illegal column: {col}")
        for row in range(ROWS):
            if self.grid[row][col] == EMPTY:
                self.grid[row][col] = self.current_player
                self.history.append((col, row))
                self.current_player = YELLOW if self.current_player == RED else RED
                return
        raise AssertionError("unreachable")

    def undo_move(self) -> int:
        col, row = self.history.pop()
        self.grid[row][col] = EMPTY
        self.current_player = YELLOW if self.current_player == RED else RED
        return col

    def winner(self) -> int:
        for row in range(ROWS):
            for col in range(COLS):
                player = self.grid[row][col]
                if player == EMPTY:
                    continue
                for dr, dc in ((1, 0), (0, 1), (1, 1), (1, -1)):
                    if all(
                        0 <= row + k * dr < ROWS
                        and 0 <= col + k * dc < COLS
                        and self.grid[row + k * dr][col + k * dc] == player
                        for k in range(4)
                    ):
                        return player
        return EMPTY

    def is_draw(self) -> bool:
        return self.is_full() and self.winner() == EMPTY

    def is_terminal(self) -> bool:
        return self.winner() != EMPTY or self.is_full()

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, ReferenceBoard):
            return NotImplemented
        return (
            self.grid == other.grid
            and self.current_player == other.current_player
            and self.history == other.history
        )
