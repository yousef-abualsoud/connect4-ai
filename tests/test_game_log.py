"""Tests for CSV game and decision logging."""

from __future__ import annotations

import random

from connect4.game import play_game
from connect4.game_log import (
    DECISION_FIELDS,
    GAME_FIELDS,
    GameLogger,
    moves_from_row,
    read_decisions,
    read_games,
)
from connect4.players import AIPlayer, RandomPlayer


def test_logger_writes_games_and_decisions(tmp_path) -> None:
    games_path = tmp_path / "games.csv"
    decisions_path = tmp_path / "decisions.csv"
    logger = GameLogger(games_path, decisions_path)

    record = play_game(
        AIPlayer(depth=2),
        RandomPlayer(),
        rng=random.Random(11),
    )
    game_id = logger.log_game(
        record,
        game_id="g1",
        timestamp="2026-12-28T00:00:00+00:00",
    )
    assert game_id == "g1"

    games = read_games(games_path)
    assert len(games) == 1
    row = games[0]
    assert tuple(row.keys()) == GAME_FIELDS
    assert row["game_id"] == "g1"
    assert row["timestamp"] == "2026-12-28T00:00:00+00:00"
    assert row["red_player"] == "ai"
    assert row["red_depth"] == "2"
    assert row["yellow_player"] == "random"
    assert row["yellow_depth"] == ""
    assert moves_from_row(row) == record.moves
    assert row["winner"] == str(record.winner)
    assert row["result"] == record.result
    assert row["reason"] == record.reason
    assert row["num_moves"] == str(record.num_moves)

    decisions = read_decisions(decisions_path)
    assert len(decisions) == len(record.decisions)
    assert tuple(decisions[0].keys()) == DECISION_FIELDS
    assert all(decision["game_id"] == "g1" for decision in decisions)

    ai_rows = [row for row in decisions if row["player_name"] == "ai"]
    random_rows = [row for row in decisions if row["player_name"] == "random"]
    assert ai_rows
    assert random_rows
    assert all(row["depth"] == "2" for row in ai_rows)
    assert all(row["search_score"] != "" for row in ai_rows)
    assert all(row["nodes"] != "" for row in ai_rows)
    assert all(row["static_eval"] != "" for row in ai_rows)
    assert all(row["search_score"] == "" for row in random_rows)
    assert all(row["static_eval"] == "" for row in random_rows)


def test_logger_appends_without_duplicate_header(tmp_path) -> None:
    logger = GameLogger(tmp_path / "games.csv", tmp_path / "decisions.csv")
    for index in range(2):
        record = play_game(
            AIPlayer(depth=1),
            AIPlayer(depth=1),
            rng=random.Random(index),
        )
        logger.log_game(
            record,
            game_id=f"g{index}",
            timestamp=f"2026-12-28T00:00:0{index}+00:00",
        )

    games = read_games(tmp_path / "games.csv")
    assert [row["game_id"] for row in games] == ["g0", "g1"]
    lines = (tmp_path / "games.csv").read_text(encoding="utf-8").splitlines()
    assert sum(1 for line in lines if line.startswith("game_id,")) == 1

    decisions = read_decisions(tmp_path / "decisions.csv")
    assert {row["game_id"] for row in decisions} == {"g0", "g1"}


def test_missing_logs_return_empty_lists(tmp_path) -> None:
    assert read_games(tmp_path / "missing.csv") == []
    assert read_decisions(tmp_path / "missing.csv") == []
