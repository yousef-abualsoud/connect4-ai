"""Tests for negamax, alpha-beta pruning, move ordering, and players."""

from __future__ import annotations

import random

from connect4.board import CENTER_ORDER, RED, YELLOW, Board
from connect4.game import play_game
from connect4.players import AIPlayer, GreedyPlayer, RandomPlayer
from connect4.search import (
    INF,
    WIN_SCORE,
    baseline_evaluate,
    order_moves,
    search,
)


def plain_minimax(board: Board, depth: int, evaluate_fn, ply: int = 0) -> int:
    """Reference minimax without alpha-beta pruning or move ordering."""

    if board.is_full():
        return 0
    if depth == 0:
        return evaluate_fn(board)

    best = -INF
    win_here = WIN_SCORE - (ply + 1)
    for col in board.legal_moves():
        board.make_move(col)
        if board.last_move_won():
            score = win_here
        else:
            score = -plain_minimax(board, depth - 1, evaluate_fn, ply + 1)
        board.undo_move()
        best = max(best, score)
    return best


def test_order_moves_empty_board_is_center_first() -> None:
    assert order_moves(Board()) == list(CENTER_ORDER)


def test_order_moves_immediate_win_first() -> None:
    # Red can win immediately in column 3.
    board = Board.from_moves([0, 0, 1, 1, 2, 2])
    ordered = order_moves(board)
    assert ordered[0] == 3


def test_order_moves_immediate_block_before_center() -> None:
    # Yellow threatens the non-center column 0.  Red must block there, before
    # any center move such as column 3.
    board = Board.from_moves([4, 1, 6, 2, 5, 3])
    assert board.current_player == RED
    assert board.immediate_winning_moves(YELLOW) == [0]
    assert board.immediate_winning_moves(RED) == []
    ordered = order_moves(board)
    assert ordered[0] == 0
    assert 3 in ordered[1:]


def test_search_finds_immediate_win() -> None:
    board = Board.from_moves([0, 0, 1, 1, 2, 2])
    for depth in (1, 2, 4):
        result = search(board, depth)
        assert result.best_move == 3
        assert result.score == WIN_SCORE - 1


def test_search_finds_immediate_block() -> None:
    board = Board.from_moves([4, 1, 6, 2, 5, 3])
    result = search(board, 2)
    assert result.best_move == 0
    # Blocking avoids an immediate loss, so the score must be far from -WIN.
    assert result.score > -WIN_SCORE // 2


def test_search_matches_plain_minimax() -> None:
    rng = random.Random(77)
    checked = 0
    for _ in range(30):
        board = Board()
        for _ in range(rng.randint(1, 10)):
            if board.is_terminal():
                break
            board.make_move(rng.choice(board.legal_moves()))
        if board.is_terminal():
            continue
        for depth in (2, 3):
            expected = plain_minimax(board, depth, baseline_evaluate)
            result = search(board, depth, evaluate_fn=baseline_evaluate)
            assert result.score == expected
            assert result.best_move in result.root_scores
            checked += 1
    assert checked >= 30


def test_search_does_not_mutate_board() -> None:
    board = Board.from_moves([3, 2, 4, 3, 2])
    before = board.copy()
    result = search(board, 4)
    assert board == before
    assert result.best_move is not None
    assert set(result.root_scores) == set(board.legal_moves())
    assert result.nodes > 0
    assert result.elapsed >= 0.0


def test_search_rejects_bad_depth_or_tie_break() -> None:
    board = Board()
    try:
        search(board, 0)
    except ValueError:
        pass
    else:
        raise AssertionError("depth=0 should raise")

    try:
        search(board, 1, tie_break="random")
    except ValueError:
        pass
    else:
        raise AssertionError("random tie-break without rng should raise")


def test_random_tie_break_is_reproducible() -> None:
    board = Board()
    result_a = search(board, 2, rng=random.Random(5), tie_break="random")
    result_b = search(board, 2, rng=random.Random(5), tie_break="random")
    assert result_a.best_move == result_b.best_move


def test_greedy_player_takes_win_and_block() -> None:
    win_board = Board.from_moves([0, 0, 1, 1, 2, 2])
    assert GreedyPlayer().choose_move(win_board) == 3

    block_board = Board.from_moves([4, 1, 6, 2, 5, 3])
    assert GreedyPlayer().choose_move(block_board) == 0


def test_random_player_returns_legal_move() -> None:
    board = Board.from_moves([3, 3, 3])
    move = RandomPlayer(seed=1).choose_move(board, random.Random(1))
    assert board.is_legal(move)


def test_depth_4_ai_beats_random() -> None:
    wins = 0
    losses = 0
    draws = 0

    for game_index in range(20):
        ai = AIPlayer(depth=4)
        random_player = RandomPlayer()
        if game_index % 2 == 0:
            red, yellow = ai, random_player
        else:
            red, yellow = random_player, ai

        record = play_game(
            red,
            yellow,
            rng=random.Random(10_000 + game_index),
        )
        ai_color = RED if ai is red else YELLOW
        if record.winner == ai_color:
            wins += 1
        elif record.winner == 0:
            draws += 1
        else:
            losses += 1

    assert wins > losses
    assert wins >= 18, f"AI only won {wins}/20 (draws={draws}, losses={losses})"
