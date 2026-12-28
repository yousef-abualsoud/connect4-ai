"""Differential test: bitboard Board vs. independent naive ReferenceBoard."""

from __future__ import annotations

import random

from connect4.board import COLS, EMPTY, ROWS, Board
from tests.reference_board import ReferenceBoard


def assert_same_state(board: Board, reference: ReferenceBoard) -> None:
    assert board.columns == reference.columns
    assert board.current_player == reference.current_player
    assert board.legal_moves() == reference.legal_moves()
    assert board.winner() == reference.winner()
    assert board.is_full() == reference.is_full()
    assert board.is_draw() == reference.is_draw()
    assert board.is_terminal() == reference.is_terminal()

    for row in range(ROWS):
        for col in range(COLS):
            assert board.cell(row, col) == reference.cell(row, col)

    if board.history:
        mover = 3 - reference.current_player
        assert board.last_move_won() == (reference.winner() == mover)


def test_random_games_match_reference_after_every_move() -> None:
    rng = random.Random(20261228)
    total_moves = 0
    wins = 0
    draws = 0

    for _ in range(200):
        board = Board()
        reference = ReferenceBoard()
        assert_same_state(board, reference)

        while not reference.is_terminal():
            col = rng.choice(reference.legal_moves())
            board.make_move(col)
            reference.make_move(col)
            total_moves += 1
            assert_same_state(board, reference)

            # Exercise undo/redo in the middle of real games.
            if rng.random() < 0.2:
                board.undo_move()
                reference.undo_move()
                assert_same_state(board, reference)
                board.make_move(col)
                reference.make_move(col)
                assert_same_state(board, reference)

        if reference.winner() == EMPTY:
            draws += 1
        else:
            wins += 1

        # Unwind the entire game and confirm both implementations return to empty.
        while board.history:
            board.undo_move()
            reference.undo_move()
            assert_same_state(board, reference)

    assert total_moves > 4000
    assert wins > 0
    assert draws > 0
