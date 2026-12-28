"""Unit tests for connect4.board."""

from __future__ import annotations

import pytest

from connect4.board import (
    COLS,
    EMPTY,
    RED,
    ROWS,
    YELLOW,
    Board,
    IllegalMoveError,
)


def test_empty_board() -> None:
    board = Board()
    assert board.current_player == RED
    assert board.legal_moves() == list(range(COLS))
    assert board.winner() == EMPTY
    assert board.is_full() is False
    assert board.is_draw() is False
    assert board.is_terminal() is False
    assert board.last_move is None
    assert board.last_move_won() is False
    assert board.columns == [[] for _ in range(COLS)]


def test_make_move_and_columns_view() -> None:
    board = Board()
    board.make_move(0)
    board.make_move(1)
    board.make_move(0)
    assert board.current_player == YELLOW
    assert board.columns == [[RED, RED], [YELLOW], [], [], [], [], []]
    assert board.cell(0, 0) == RED
    assert board.cell(1, 0) == RED
    assert board.cell(0, 1) == YELLOW
    assert board.cell(5, 6) == EMPTY
    assert board.move_count == 3
    assert board.last_move == 0


def test_invalid_moves_raise() -> None:
    board = Board()
    for col in (-1, 7, 99):
        assert board.is_legal(col) is False
        with pytest.raises(IllegalMoveError):
            board.make_move(col)

    full_column = Board.from_moves([0] * ROWS)
    assert full_column.is_legal(0) is False
    with pytest.raises(IllegalMoveError):
        full_column.make_move(0)


def test_undo_restores_exact_state() -> None:
    board = Board()
    for col in (3, 2, 3, 4, 2, 1):
        before = board.copy()
        board.make_move(col)
        assert board != before
        assert board.undo_move() == col
        assert board == before

    with pytest.raises(IndexError):
        Board().undo_move()


def test_copy_is_independent() -> None:
    board = Board.from_moves([3, 2, 3])
    clone = board.copy()
    assert clone == board
    clone.make_move(4)
    assert clone != board
    assert board.legal_moves() != clone.legal_moves() or board.columns != clone.columns


@pytest.mark.parametrize(
    ("moves", "expected_winner"),
    [
        # Red horizontal on the bottom row.
        ([0, 0, 1, 1, 2, 2, 3], RED),
        # Red vertical in column 0.
        ([0, 1, 0, 1, 0, 1, 0], RED),
        # Red ascending diagonal: (0,0), (1,1), (2,2), (3,3).
        ([0, 1, 1, 2, 6, 2, 2, 3, 6, 3, 6, 3, 3], RED),
        # Red descending diagonal: mirror of the previous sequence.
        ([6, 5, 5, 4, 0, 4, 4, 3, 0, 3, 0, 3, 3], RED),
        # Yellow horizontal on the bottom row.
        ([6, 0, 5, 1, 6, 2, 5, 3], YELLOW),
    ],
)
def test_win_detection_in_all_directions(moves: list[int], expected_winner: int) -> None:
    board = Board.from_moves(moves)
    assert board.winner() == expected_winner
    assert board.is_terminal() is True
    assert board.last_move_won() is True
    assert board.is_draw() is False


def test_non_winning_move_does_not_set_last_move_won() -> None:
    board = Board.from_moves([0, 0, 1, 1, 2, 2])
    assert board.winner() == EMPTY
    assert board.last_move_won() is False
    board.make_move(3)
    assert board.winner() == RED
    assert board.last_move_won() is True
    board.undo_move()
    assert board.winner() == EMPTY
    assert board.last_move_won() is False


DRAW_SEQUENCE = [
    3, 6, 1, 3, 1, 3, 6, 4, 5, 5, 3, 4, 3, 1, 1, 0, 4, 3, 0, 4, 6,
    6, 2, 6, 1, 0, 5, 5, 2, 4, 5, 1, 5, 6, 0, 0, 2, 2, 4, 2, 2, 0,
]


def test_full_board_draw() -> None:
    board = Board.from_moves(DRAW_SEQUENCE)
    assert board.move_count == ROWS * COLS
    assert board.is_full() is True
    assert board.winner() == EMPTY
    assert board.is_draw() is True
    assert board.is_terminal() is True
    assert board.last_move_won() is False
    assert board.legal_moves() == []


def test_immediate_winning_moves() -> None:
    # Red has three on the bottom row; column 3 wins immediately.
    board = Board.from_moves([0, 0, 1, 1, 2, 2])
    assert board.current_player == RED
    assert board.immediate_winning_moves() == [3]
    assert board.immediate_winning_moves(RED) == [3]
    assert board.is_winning_move(3) is True
    assert board.is_winning_move(0) is False
    assert board.is_winning_move(7) is False

    # After red blocks in column 3, it is yellow's turn and red has won.
    board.make_move(3)
    assert board.winner() == RED
    assert board.current_player == YELLOW


def test_immediate_winning_moves_for_opponent() -> None:
    # Yellow has bottom-row stones in columns 4, 5, 6; column 3 completes it.
    board = Board.from_moves([0, 6, 0, 5, 1, 4])
    assert board.current_player == RED
    assert board.immediate_winning_moves(YELLOW) == [3]
    assert board.is_winning_move(3, YELLOW) is True
    assert board.is_winning_move(3, RED) is False


def test_stones_and_invalid_player() -> None:
    board = Board.from_moves([3, 2])
    assert board.stones(RED) == (1 << (3 * 7))
    assert board.stones(YELLOW) == (1 << (2 * 7))
    with pytest.raises(ValueError):
        board.stones(99)


def test_cell_and_column_bounds() -> None:
    board = Board()
    with pytest.raises(IndexError):
        board.cell(-1, 0)
    with pytest.raises(IndexError):
        board.cell(0, 7)
    with pytest.raises(IndexError):
        board.column(7)
