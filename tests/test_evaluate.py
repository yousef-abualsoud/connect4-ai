"""Tests for the 69-window evaluation function and difficulty levels."""

from __future__ import annotations

import random

from connect4.board import PLAYABLE_MASK, RED, YELLOW, Board
from connect4.evaluate import (
    DEFAULT_CENTER_COLUMNS,
    FOUR_SCORE,
    WINDOW_CELLS,
    WINDOW_COUNT,
    WINDOWS,
    EvalWeights,
    Evaluator,
    evaluate,
)
from connect4.game import play_game
from connect4.players import DIFFICULTY_LEVELS, AIPlayer


def test_window_inventory() -> None:
    assert WINDOW_COUNT == 69
    assert len(WINDOW_CELLS) == 69
    assert len(set(WINDOWS)) == 69
    assert all(mask.bit_count() == 4 for mask in WINDOWS)
    assert sum(1 for mask in WINDOWS if mask) == 69
    union = 0
    for mask in WINDOWS:
        union |= mask
    assert union == PLAYABLE_MASK


def test_empty_board_evaluates_to_zero() -> None:
    assert evaluate(Board()) == 0


def test_two_stone_window_and_center_bonus() -> None:
    # Red at (0,2) and (0,3); yellow fillers at the outer columns.
    # The red pair appears in two horizontal windows: +10 each.
    # Two red discs in center columns 2 and 3: +3 each.
    board = Board.from_moves([2, 0, 3, 6])
    assert board.current_player == RED
    assert evaluate(board) == 10 + 10 + 3 + 3


def test_three_stone_window_for_opponent() -> None:
    # Yellow has three in row 0 (columns 2, 3, 4).  Red's stone in column 1
    # blocks the left window, leaving one live triple (-120) and the yellow
    # center bonus (-3 x 3).
    board = Board.from_moves([0, 2, 6, 3, 1, 4])
    assert board.current_player == RED
    assert evaluate(board) == -120 - 9


def test_three_stone_window_for_side_to_move() -> None:
    # Red has three in row 0 (columns 2, 3, 4); it is yellow's turn.
    board = Board.from_moves([2, 0, 3, 6, 4])
    assert board.current_player == YELLOW
    assert evaluate(board) == -120 - 120 - 9


def test_blocked_window_scores_zero() -> None:
    # Row 0 is R, Y, R, Y in columns 0-3: blocked, and center bonuses cancel.
    board = Board.from_moves([0, 1, 2, 3])
    assert evaluate(board) == 0


def test_single_center_disc_bonus() -> None:
    board = Board.from_moves([3, 6])
    assert evaluate(board) == 3


def test_center_columns_are_configurable() -> None:
    assert DEFAULT_CENTER_COLUMNS == (2, 3, 4)
    board = Board.from_moves([3, 0])
    assert evaluate(board) == 3
    custom = Evaluator(center_columns=(0, 6))
    assert custom.evaluate(board) == -3


def test_custom_weights() -> None:
    board = Board.from_moves([2, 0, 3, 6])
    custom = Evaluator(EvalWeights(two=1, center=0))
    assert custom.evaluate(board) == 2


def test_terminal_board_returns_four_score() -> None:
    board = Board.from_moves([0, 0, 1, 1, 2, 2, 3])
    assert board.winner() == RED
    assert board.current_player == YELLOW
    assert evaluate(board) == -FOUR_SCORE


def test_horizontal_mirror_symmetry() -> None:
    board = Board.from_moves([2, 0, 3, 6])
    mirrored = Board.from_moves([4, 6, 3, 0])
    assert evaluate(board) == evaluate(mirrored)


def test_difficulty_levels() -> None:
    assert DIFFICULTY_LEVELS == {"easy": 1, "medium": 4, "hard": 6}
    assert AIPlayer.from_difficulty("easy").depth == 1
    assert AIPlayer.from_difficulty("medium").depth == 4
    assert AIPlayer.from_difficulty("hard").depth == 6
    try:
        AIPlayer.from_difficulty("impossible")
    except ValueError:
        pass
    else:
        raise AssertionError("unknown difficulty should raise")


def test_depth_6_beats_depth_4_in_self_play() -> None:
    depth6_wins = 0
    depth4_wins = 0
    draws = 0

    for game_index in range(10):
        depth6 = AIPlayer(6, tie_break="random")
        depth4 = AIPlayer(4, tie_break="random")
        if game_index % 2 == 0:
            red, yellow = depth6, depth4
        else:
            red, yellow = depth4, depth6

        record = play_game(
            red,
            yellow,
            rng=random.Random(2026 * 100 + game_index),
        )
        depth6_color = RED if depth6 is red else YELLOW
        if record.winner == depth6_color:
            depth6_wins += 1
        elif record.winner == 0:
            draws += 1
        else:
            depth4_wins += 1

    assert depth6_wins > depth4_wins
    assert depth6_wins >= 6, (
        f"depth 6 won {depth6_wins}/10 (depth 4 wins={depth4_wins}, draws={draws})"
    )
