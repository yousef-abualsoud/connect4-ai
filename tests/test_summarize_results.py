"""Tests for the tournament summary script."""

from __future__ import annotations

from connect4.board import RED, YELLOW
from connect4.game import Decision, GameRecord
from connect4.game_log import GameLogger
from scripts.summarize_results import render_markdown, summarize


def _decision(
    *,
    ply: int,
    player: int,
    depth: int | None,
    move: int,
    search_score: int | None,
    static_eval: int | None,
    elapsed: float | None,
    nodes: int | None,
) -> Decision:
    return Decision(
        ply=ply,
        player=player,
        player_name="ai" if depth is not None else "random",
        depth=depth,
        move=move,
        search_score=search_score,
        static_eval=static_eval,
        nodes=nodes,
        elapsed=elapsed,
    )


def _record(
    *,
    red_name: str,
    red_depth: int | None,
    yellow_name: str,
    yellow_depth: int | None,
    winner: int,
    decisions: list[Decision],
) -> GameRecord:
    return GameRecord(
        red_name=red_name,
        yellow_name=yellow_name,
        red_depth=red_depth,
        yellow_depth=yellow_depth,
        moves=[0] * len(decisions),
        winner=winner,
        reason="win" if winner else "draw",
        decisions=decisions,
        elapsed=0.5,
        opening_moves=[],
    )


def _build_logs(tmp_path):
    games_path = tmp_path / "games.csv"
    decisions_path = tmp_path / "decisions.csv"
    logger = GameLogger(games_path, decisions_path)

    logger.log_game(
        _record(
            red_name="ai",
            red_depth=6,
            yellow_name="random",
            yellow_depth=None,
            winner=RED,
            decisions=[
                _decision(
                    ply=1,
                    player=RED,
                    depth=6,
                    move=3,
                    search_score=100,
                    static_eval=10,
                    elapsed=0.010,
                    nodes=1000,
                ),
                _decision(
                    ply=2,
                    player=YELLOW,
                    depth=None,
                    move=2,
                    search_score=None,
                    static_eval=None,
                    elapsed=None,
                    nodes=None,
                ),
                _decision(
                    ply=3,
                    player=RED,
                    depth=6,
                    move=3,
                    search_score=-50,
                    static_eval=-5,
                    elapsed=0.020,
                    nodes=2000,
                ),
            ],
        ),
        game_id="depth6_vs_random-001",
        timestamp="2026-12-28T00:00:00+00:00",
    )
    logger.log_game(
        _record(
            red_name="random",
            red_depth=None,
            yellow_name="ai",
            yellow_depth=6,
            winner=RED,
            decisions=[
                _decision(
                    ply=1,
                    player=YELLOW,
                    depth=6,
                    move=3,
                    search_score=-200,
                    static_eval=-20,
                    elapsed=0.030,
                    nodes=3000,
                ),
                _decision(
                    ply=2,
                    player=YELLOW,
                    depth=6,
                    move=4,
                    search_score=10,
                    static_eval=2,
                    elapsed=0.040,
                    nodes=4000,
                ),
            ],
        ),
        game_id="depth6_vs_random-002",
        timestamp="2026-12-28T00:00:01+00:00",
    )
    logger.log_game(
        _record(
            red_name="ai",
            red_depth=6,
            yellow_name="ai",
            yellow_depth=4,
            winner=0,
            decisions=[
                _decision(
                    ply=1,
                    player=RED,
                    depth=6,
                    move=3,
                    search_score=5,
                    static_eval=1,
                    elapsed=0.050,
                    nodes=5000,
                ),
                _decision(
                    ply=2,
                    player=YELLOW,
                    depth=4,
                    move=2,
                    search_score=-5,
                    static_eval=-1,
                    elapsed=0.060,
                    nodes=6000,
                ),
            ],
        ),
        game_id="depth6_vs_depth4-001",
        timestamp="2026-12-28T00:00:02+00:00",
    )
    logger.log_game(
        _record(
            red_name="ai",
            red_depth=4,
            yellow_name="ai",
            yellow_depth=6,
            winner=YELLOW,
            decisions=[
                _decision(
                    ply=1,
                    player=RED,
                    depth=4,
                    move=3,
                    search_score=-3,
                    static_eval=-3,
                    elapsed=0.070,
                    nodes=7000,
                ),
                _decision(
                    ply=2,
                    player=YELLOW,
                    depth=6,
                    move=3,
                    search_score=3,
                    static_eval=3,
                    elapsed=0.080,
                    nodes=8000,
                ),
            ],
        ),
        game_id="depth6_vs_depth4-002",
        timestamp="2026-12-28T00:00:03+00:00",
    )
    return games_path, decisions_path


def test_summary_results_and_normalized_sign_agreement(tmp_path) -> None:
    games_path, decisions_path = _build_logs(tmp_path)
    summary = summarize(games_path, decisions_path)

    overview = summary["overview"]
    assert overview["games"] == 4
    assert overview["depth6"] == {
        "wins": 2,
        "losses": 1,
        "draws": 1,
        "win_rate": 0.5,
        "score_rate": 0.625,
    }

    random_match = summary["matchups"]["depth6_vs_random"]
    assert random_match["games"] == 2
    assert random_match["depth6"]["wins"] == 1
    assert random_match["depth6"]["losses"] == 1
    assert random_match["depth6"]["draws"] == 0
    assert random_match["by_color"] == {
        "red": {"wins": 1, "losses": 0, "draws": 0},
        "yellow": {"wins": 0, "losses": 1, "draws": 0},
    }

    depth4_match = summary["matchups"]["depth6_vs_depth4"]
    assert depth4_match["games"] == 2
    assert depth4_match["depth6"]["wins"] == 1
    assert depth4_match["depth6"]["losses"] == 0
    assert depth4_match["depth6"]["draws"] == 1
    assert depth4_match["by_color"] == {
        "red": {"wins": 0, "losses": 0, "draws": 1},
        "yellow": {"wins": 1, "losses": 0, "draws": 0},
    }

    # Random decisions have no score and are skipped. In game 1, +100 agrees
    # with a win and -50 disagrees; in game 2, -200 agrees with a loss and +10
    # disagrees. In game 4, +3 agrees with a win and -3 agrees with a loss.
    random_sign = random_match["search_score_sign_agreement"]
    assert random_sign["decisions"] == 4
    assert random_sign["agree"] == 2
    assert random_sign["agreement_rate"] == 0.5
    assert random_sign["zero_scores"] == 0
    assert random_sign["draw_decisions_excluded"] == 0

    depth4_sign = depth4_match["search_score_sign_agreement"]
    assert depth4_sign["decisions"] == 2
    assert depth4_sign["agree"] == 2
    assert depth4_sign["agreement_rate"] == 1.0
    assert depth4_sign["draw_decisions_excluded"] == 2

    overall_sign = overview["search_score_sign_agreement"]
    assert overall_sign["decisions"] == 6
    assert overall_sign["agree"] == 4
    assert overall_sign["agreement_rate"] == round(4 / 6, 4)
    assert overall_sign["draw_decisions_excluded"] == 2

    static_sign = overview["static_eval_sign_agreement"]
    assert static_sign["decisions"] == 6
    assert static_sign["agree"] == 4
    assert static_sign["draw_decisions_excluded"] == 2

    depth6_stats = overview["by_depth"]["6"]
    assert depth6_stats["decisions"] == 6
    assert depth6_stats["avg_ms"] == round(230 / 6, 3)
    assert depth6_stats["max_nodes"] == 8000
    assert depth6_stats["search_score_sign_agreement"]["decisions"] == 5
    assert depth6_stats["search_score_sign_agreement"]["agree"] == 3
    assert depth6_stats["search_score_sign_agreement"]["draw_decisions_excluded"] == 1

    depth4_stats = overview["by_depth"]["4"]
    assert depth4_stats["decisions"] == 2
    assert depth4_stats["avg_ms"] == 65.0
    assert depth4_stats["search_score_sign_agreement"]["decisions"] == 1
    assert depth4_stats["search_score_sign_agreement"]["agree"] == 1
    assert depth4_stats["search_score_sign_agreement"]["draw_decisions_excluded"] == 1

    timing = overview["timing"]
    assert timing["decisions"] == 8
    assert timing["avg_ms"] == 45.0
    assert timing["median_ms"] == 45.0
    assert timing["max_ms"] == 80.0
    assert timing["avg_nodes"] == 4500.0
    assert timing["max_nodes"] == 8000

    markdown = render_markdown(summary)
    assert "depth6_vs_random" in markdown
    assert "66.7%" in markdown
    assert "50.0%" in markdown
    assert "Depth-6 timing by matchup" in markdown
