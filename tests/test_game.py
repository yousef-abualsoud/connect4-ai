"""Tests for the headless game runner and game records."""

from __future__ import annotations

import random

from connect4.board import RED, YELLOW, Board
from connect4.game import play_game
from connect4.players import AIPlayer, GreedyPlayer, RandomPlayer


def test_play_game_records_moves_and_decisions() -> None:
    red = AIPlayer(depth=2)
    yellow = RandomPlayer()
    record = play_game(red, yellow, rng=random.Random(123))

    assert record.red_name == "ai"
    assert record.yellow_name == "random"
    assert record.red_depth == 2
    assert record.yellow_depth is None
    assert record.num_moves == len(record.moves)
    assert record.num_moves == len(record.decisions)
    assert record.reason in ("win", "draw")
    assert record.winner in (0, RED, YELLOW)
    assert record.elapsed >= 0.0

    board = Board.from_moves(record.moves)
    assert board.is_terminal()
    assert board.winner() == record.winner

    for decision in record.decisions:
        assert decision.player in (RED, YELLOW)
        assert 0 <= decision.move < 7


def test_opening_moves_are_applied_before_play() -> None:
    record = play_game(
        AIPlayer(depth=1),
        AIPlayer(depth=1),
        rng=random.Random(9),
        opening_moves=[3, 2],
    )
    assert record.moves[:2] == [3, 2]
    assert record.opening_moves == [3, 2]
    assert len(record.decisions) == len(record.moves) - 2


def test_ai_vs_ai_has_ai_decisions_with_search_stats() -> None:
    record = play_game(
        AIPlayer(depth=2),
        GreedyPlayer(),
        rng=random.Random(4),
    )
    ai_decisions = [d for d in record.decisions if d.player_name == "ai"]
    assert ai_decisions
    assert all(d.search_score is not None for d in ai_decisions)
    assert all(d.nodes is not None and d.nodes > 0 for d in ai_decisions)
    assert all(d.depth == 2 for d in ai_decisions)
