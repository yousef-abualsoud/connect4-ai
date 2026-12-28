"""Tests for the tournament runner."""

from __future__ import annotations

from connect4.game_log import GameLogger, read_decisions, read_games
from scripts.tournament import Matchup, run_matchup, run_tournament


def test_run_matchup_logs_alternating_colors_and_is_deterministic(tmp_path) -> None:
    matchup = Matchup("smoke_vs_random", 2, 1, "random")
    logger = GameLogger(tmp_path / "games.csv", tmp_path / "decisions.csv")
    result = run_matchup(matchup, logger=logger, seed=7)

    assert result["games"] == 2
    assert result["depth6_wins"] + result["depth6_losses"] + result["depth6_draws"] == 2

    games = read_games(tmp_path / "games.csv")
    assert len(games) == 2
    assert games[0]["red_player"] == "ai"
    assert games[0]["red_depth"] == "1"
    assert games[0]["yellow_player"] == "random"
    assert games[1]["red_player"] == "random"
    assert games[1]["yellow_player"] == "ai"
    assert games[1]["yellow_depth"] == "1"
    assert all(row["opening"] == "" for row in games)

    decisions = read_decisions(tmp_path / "decisions.csv")
    assert decisions
    assert {row["game_id"] for row in decisions} == {row["game_id"] for row in games}
    assert all(row["game_id"].startswith("smoke_vs_random-") for row in games)

    second_dir = tmp_path / "repeat"
    second_dir.mkdir()
    second_logger = GameLogger(second_dir / "games.csv", second_dir / "decisions.csv")
    run_matchup(matchup, logger=second_logger, seed=7)
    repeat_games = read_games(second_dir / "games.csv")
    assert [row["moves"] for row in repeat_games] == [row["moves"] for row in games]


def test_run_tournament_writes_manifest_counts(tmp_path) -> None:
    matchups = (
        Matchup("depth1_vs_random", 2, 1, "random"),
        Matchup("depth1_vs_greedy", 2, 1, "greedy"),
        Matchup("depth1_vs_depth1", 2, 1, "ai", 1),
    )
    games_path = tmp_path / "games.csv"
    decisions_path = tmp_path / "decisions.csv"
    manifest = run_tournament(
        games_path=games_path,
        decisions_path=decisions_path,
        seed=3,
        matchups=matchups,
    )

    assert manifest["seed"] == 3
    assert manifest["total_games"] == 6
    assert [item["name"] for item in manifest["matchups"]] == [
        "depth1_vs_random",
        "depth1_vs_greedy",
        "depth1_vs_depth1",
    ]
    assert len(read_games(games_path)) == 6
    assert len({row["game_id"] for row in read_games(games_path)}) == 6
