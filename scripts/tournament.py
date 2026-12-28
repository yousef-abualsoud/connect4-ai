#!/usr/bin/env python3
"""Run the 300-game verification tournament and log games/decisions to CSV.

The tournament is evaluation-only: games are never used to train or tune the
engine.  Every game starts from the empty board, the depth-6 AI alternates
colors, and ties are broken with a seeded RNG so the run is reproducible.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from connect4.board import RED, YELLOW  # noqa: E402
from connect4.game import GameRecord, play_game  # noqa: E402
from connect4.game_log import GameLogger  # noqa: E402
from connect4.players import AIPlayer, GreedyPlayer, RandomPlayer  # noqa: E402

DEFAULT_SEED = 2026


@dataclass(frozen=True)
class Matchup:
    """One group of tournament games between depth-6 and an opponent."""

    name: str
    games: int
    ai_depth: int = 6
    opponent: str = "random"
    opponent_depth: int | None = None

    def __post_init__(self) -> None:
        if self.games < 1:
            raise ValueError("games must be at least 1")
        if self.ai_depth < 1:
            raise ValueError("ai_depth must be at least 1")
        if self.opponent not in ("random", "greedy", "ai"):
            raise ValueError("opponent must be 'random', 'greedy', or 'ai'")
        if self.opponent == "ai":
            if self.opponent_depth is None or self.opponent_depth < 1:
                raise ValueError("opponent_depth must be at least 1 for AI opponents")
        elif self.opponent_depth is not None:
            raise ValueError("opponent_depth is only valid for AI opponents")


TOURNAMENT_MATCHUPS: tuple[Matchup, ...] = (
    Matchup("depth6_vs_random", 100, 6, "random"),
    Matchup("depth6_vs_greedy", 100, 6, "greedy"),
    Matchup("depth6_vs_depth2", 50, 6, "ai", 2),
    Matchup("depth6_vs_depth4", 50, 6, "ai", 4),
)


def _make_players(matchup: Matchup, *, ai_is_red: bool):
    ai = AIPlayer(matchup.ai_depth, tie_break="random")
    if matchup.opponent == "random":
        opponent = RandomPlayer()
    elif matchup.opponent == "greedy":
        opponent = GreedyPlayer()
    else:
        opponent = AIPlayer(matchup.opponent_depth or 1, tie_break="random")
    return (ai, opponent) if ai_is_red else (opponent, ai)


def run_matchup(
    matchup: Matchup,
    *,
    logger: GameLogger,
    seed: int = DEFAULT_SEED,
    progress: Callable[[Matchup, int, int, GameRecord], None] | None = None,
) -> dict:
    """Play every game in ``matchup``, log it, and return a small summary."""

    wins = losses = draws = 0
    elapsed = 0.0
    game_ids: list[str] = []

    for index in range(matchup.games):
        ai_is_red = index % 2 == 0
        rng = random.Random(f"{seed}:{matchup.name}:{index}")
        red, yellow = _make_players(matchup, ai_is_red=ai_is_red)
        record = play_game(red, yellow, rng=rng)

        game_id = f"{matchup.name}-{index + 1:03d}"
        logger.log_game(record, game_id=game_id)
        game_ids.append(game_id)

        ai_side = RED if ai_is_red else YELLOW
        if record.winner == 0:
            draws += 1
        elif record.winner == ai_side:
            wins += 1
        else:
            losses += 1

        elapsed += record.elapsed
        if progress is not None:
            progress(matchup, index + 1, matchup.games, record)

    return {
        "name": matchup.name,
        "games": matchup.games,
        "ai_depth": matchup.ai_depth,
        "opponent": matchup.opponent,
        "opponent_depth": matchup.opponent_depth,
        "depth6_wins": wins,
        "depth6_losses": losses,
        "depth6_draws": draws,
        "elapsed_s": round(elapsed, 3),
        "game_ids": game_ids,
    }


def run_tournament(
    *,
    games_path: str | Path,
    decisions_path: str | Path,
    seed: int = DEFAULT_SEED,
    matchups: tuple[Matchup, ...] = TOURNAMENT_MATCHUPS,
    progress: Callable[[Matchup, int, int, GameRecord], None] | None = None,
) -> dict:
    """Run all matchups in order and return the run manifest."""

    logger = GameLogger(games_path, decisions_path)
    start = time.perf_counter()
    results = [
        run_matchup(matchup, logger=logger, seed=seed, progress=progress)
        for matchup in matchups
    ]
    return {
        "seed": seed,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "total_games": sum(result["games"] for result in results),
        "elapsed_s": round(time.perf_counter() - start, 3),
        "matchups": results,
    }


def _clear_logs(paths: tuple[Path, ...]) -> None:
    for path in paths:
        path.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--games",
        default=str(ROOT / "data" / "games.csv"),
        help="path to the games CSV log",
    )
    parser.add_argument(
        "--decisions",
        default=str(ROOT / "data" / "decisions.csv"),
        help="path to the decisions CSV log",
    )
    parser.add_argument(
        "--manifest",
        default=str(ROOT / "results" / "tournament_run.json"),
        help="path to write the run manifest JSON",
    )
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument(
        "--matchups",
        default="",
        help="comma-separated matchup names to run (default: all)",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="replace existing CSV logs instead of refusing to run",
    )
    args = parser.parse_args(argv)

    games_path = Path(args.games)
    decisions_path = Path(args.decisions)

    existing = [
        path
        for path in (games_path, decisions_path)
        if path.exists() and path.stat().st_size > 0
    ]
    if existing and not args.overwrite:
        names = ", ".join(str(path) for path in existing)
        parser.error(
            f"log file(s) already exist ({names}); pass --overwrite to replace them"
        )
    if args.overwrite:
        _clear_logs((games_path, decisions_path))

    by_name = {matchup.name: matchup for matchup in TOURNAMENT_MATCHUPS}
    if args.matchups.strip():
        requested = [name.strip() for name in args.matchups.split(",") if name.strip()]
        unknown = [name for name in requested if name not in by_name]
        if unknown:
            parser.error(
                "unknown matchup(s): "
                + ", ".join(unknown)
                + "; choose from "
                + ", ".join(by_name)
            )
        selected = tuple(by_name[name] for name in requested)
    else:
        selected = TOURNAMENT_MATCHUPS

    def show_progress(
        matchup: Matchup, index: int, total: int, record: GameRecord
    ) -> None:
        if index % 10 == 0 or index == total:
            print(
                f"[{matchup.name}] {index}/{total} "
                f"moves={record.num_moves} result={record.result} "
                f"elapsed={record.elapsed:.2f}s",
                flush=True,
            )

    manifest = run_tournament(
        games_path=games_path,
        decisions_path=decisions_path,
        seed=args.seed,
        matchups=selected,
        progress=show_progress,
    )

    manifest_path = Path(args.manifest)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    print()
    print(f"completed {manifest['total_games']} games in {manifest['elapsed_s']:.1f}s")
    for result in manifest["matchups"]:
        print(
            f"{result['name']}: depth-6 W-L-D "
            f"{result['depth6_wins']}-{result['depth6_losses']}-{result['depth6_draws']} "
            f"({result['elapsed_s']:.1f}s)"
        )
    print(f"wrote {games_path}, {decisions_path}, {manifest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
