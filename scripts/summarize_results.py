#!/usr/bin/env python3
"""Summarize tournament games and decisions into JSON and Markdown tables.

Scores in the logs are from the side to move.  For every logged decision with a
search score (or static evaluation), the score sign is normalized against the
moving player's eventual outcome: win = +1, loss = -1.  Draw games are excluded
from the primary agreement rate and counted in a separate bucket.  A zero score
is treated as a disagreement.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean, median
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from connect4.board import RED, YELLOW  # noqa: E402
from connect4.game_log import read_decisions, read_games  # noqa: E402

MATCHUP_ORDER: tuple[str, ...] = (
    "depth6_vs_random",
    "depth6_vs_greedy",
    "depth6_vs_depth2",
    "depth6_vs_depth4",
)


def _to_int(value: str | None) -> int | None:
    if value is None:
        return None
    text = value.strip()
    if not text:
        return None
    try:
        return int(text)
    except ValueError:
        return None


def _to_float(value: str | None) -> float | None:
    if value is None:
        return None
    text = value.strip()
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def _side(row: dict[str, str], color: str) -> tuple[str, int | None]:
    return (
        row.get(f"{color}_player", ""),
        _to_int(row.get(f"{color}_depth")),
    )


def _player_label(name: str, depth: int | None) -> str:
    if name == "ai" and depth is not None:
        return f"depth{depth}"
    return name or "unknown"


def classify_game(row: dict[str, str]) -> str:
    """Return the canonical matchup name for a game row."""

    red = _side(row, "red")
    yellow = _side(row, "yellow")
    red_is_depth6 = red == ("ai", 6)
    yellow_is_depth6 = yellow == ("ai", 6)

    if red_is_depth6 and yellow_is_depth6:
        return "depth6_vs_depth6"

    if red_is_depth6 or yellow_is_depth6:
        other_name, other_depth = yellow if red_is_depth6 else red
        if other_name == "random":
            return "depth6_vs_random"
        if other_name == "greedy":
            return "depth6_vs_greedy"
        if other_name == "ai" and other_depth is not None:
            if other_depth == 6:
                return "depth6_vs_depth6"
            if other_depth > 6:
                return f"depth{other_depth}_vs_depth6"
            return f"depth6_vs_depth{other_depth}"
        return f"depth6_vs_{other_name}"

    left, right = sorted(
        (
            _player_label(*red),
            _player_label(*yellow),
        )
    )
    return f"{left}_vs_{right}"


def focal_side(row: dict[str, str]) -> int:
    """Return the side whose result the summary tracks (depth-6 in the tournament)."""

    red = _side(row, "red")
    yellow = _side(row, "yellow")
    if red == ("ai", 6) and yellow != ("ai", 6):
        return RED
    if yellow == ("ai", 6) and red != ("ai", 6):
        return YELLOW
    return RED


class SignTally:
    """Normalized sign agreement for one group of scored decisions."""

    def __init__(self) -> None:
        self.decisive = 0
        self.agree = 0
        self.positive = 0
        self.negative = 0
        self.zero = 0
        self.draw_decisions = 0

    def add(self, score: int, mover_outcome: int | None) -> None:
        if mover_outcome is None:
            self.draw_decisions += 1
            return

        self.decisive += 1
        if score > 0:
            self.positive += 1
        elif score < 0:
            self.negative += 1
        else:
            self.zero += 1

        if (score > 0 and mover_outcome > 0) or (score < 0 and mover_outcome < 0):
            self.agree += 1

    def to_dict(self) -> dict[str, Any]:
        return {
            "decisions": self.decisive,
            "agree": self.agree,
            "disagree": self.decisive - self.agree,
            "agreement_rate": (
                round(self.agree / self.decisive, 4) if self.decisive else None
            ),
            "positive_scores": self.positive,
            "negative_scores": self.negative,
            "zero_scores": self.zero,
            "draw_decisions_excluded": self.draw_decisions,
        }


class TimingTally:
    """Search timing and node counts for one group of decisions."""

    def __init__(self) -> None:
        self.elapsed_ms: list[float] = []
        self.nodes: list[int] = []

    def add(self, elapsed_ms: float | None, nodes: int | None) -> None:
        if elapsed_ms is not None:
            self.elapsed_ms.append(elapsed_ms)
        if nodes is not None:
            self.nodes.append(nodes)

    def to_dict(self) -> dict[str, Any]:
        if not self.elapsed_ms:
            return {
                "decisions": 0,
                "total_ms": 0.0,
                "avg_ms": None,
                "median_ms": None,
                "max_ms": None,
                "avg_nodes": None,
                "max_nodes": None,
            }
        return {
            "decisions": len(self.elapsed_ms),
            "total_ms": round(sum(self.elapsed_ms), 3),
            "avg_ms": round(mean(self.elapsed_ms), 3),
            "median_ms": round(median(self.elapsed_ms), 3),
            "max_ms": round(max(self.elapsed_ms), 3),
            "avg_nodes": round(mean(self.nodes), 1) if self.nodes else None,
            "max_nodes": max(self.nodes) if self.nodes else None,
        }


class DepthTally:
    def __init__(self) -> None:
        self.timing = TimingTally()
        self.search = SignTally()
        self.static = SignTally()

    def to_dict(self) -> dict[str, Any]:
        data = self.timing.to_dict()
        data["search_score_sign_agreement"] = self.search.to_dict()
        data["static_eval_sign_agreement"] = self.static.to_dict()
        return data


class MatchupTally:
    def __init__(self) -> None:
        self.games = 0
        self.wins = 0
        self.losses = 0
        self.draws = 0
        self.moves: list[int] = []
        self.game_elapsed: list[float] = []
        self.by_color: dict[str, dict[str, int]] = {
            "red": {"wins": 0, "losses": 0, "draws": 0},
            "yellow": {"wins": 0, "losses": 0, "draws": 0},
        }
        self.timing = TimingTally()
        self.search = SignTally()
        self.static = SignTally()
        self.by_depth: dict[int, DepthTally] = defaultdict(DepthTally)

    def to_dict(self) -> dict[str, Any]:
        return {
            "games": self.games,
            "depth6": {
                "wins": self.wins,
                "losses": self.losses,
                "draws": self.draws,
                "win_rate": (
                    round(self.wins / self.games, 4) if self.games else None
                ),
                "score_rate": (
                    round((self.wins + 0.5 * self.draws) / self.games, 4)
                    if self.games
                    else None
                ),
            },
            "by_color": {
                "red": dict(self.by_color["red"]),
                "yellow": dict(self.by_color["yellow"]),
            },
            "avg_moves": round(mean(self.moves), 2) if self.moves else None,
            "avg_game_elapsed_s": (
                round(mean(self.game_elapsed), 4) if self.game_elapsed else None
            ),
            "total_game_elapsed_s": (
                round(sum(self.game_elapsed), 4) if self.game_elapsed else None
            ),
            "timing": self.timing.to_dict(),
            "search_score_sign_agreement": self.search.to_dict(),
            "static_eval_sign_agreement": self.static.to_dict(),
            "by_depth": {
                str(depth): tally.to_dict()
                for depth, tally in sorted(self.by_depth.items())
            },
        }


def _matchup_sort_key(name: str) -> tuple[int, int | str]:
    if name in MATCHUP_ORDER:
        return (0, MATCHUP_ORDER.index(name))
    return (1, name)


def summarize(games_path: str | Path, decisions_path: str | Path) -> dict[str, Any]:
    """Read logs and return the full structured summary."""

    games = read_games(games_path)
    decisions = read_decisions(decisions_path)

    tallies: dict[str, MatchupTally] = {}
    games_by_id: dict[str, dict[str, str]] = {}
    for row in games:
        game_id = row.get("game_id", "")
        if game_id:
            games_by_id[game_id] = row
        name = classify_game(row)
        tally = tallies.setdefault(name, MatchupTally())
        tally.games += 1

        side = focal_side(row)
        winner = _to_int(row.get("winner"))
        color = "red" if side == RED else "yellow"
        if winner == 0:
            tally.draws += 1
            tally.by_color[color]["draws"] += 1
        elif winner == side:
            tally.wins += 1
            tally.by_color[color]["wins"] += 1
        else:
            tally.losses += 1
            tally.by_color[color]["losses"] += 1

        num_moves = _to_int(row.get("num_moves"))
        if num_moves is not None:
            tally.moves.append(num_moves)
        elapsed_s = _to_float(row.get("elapsed_s"))
        if elapsed_s is not None:
            tally.game_elapsed.append(elapsed_s)

    overall = DepthTally()
    overall_by_depth: dict[int, DepthTally] = defaultdict(DepthTally)
    unmatched_decisions = 0

    for row in decisions:
        game_row = games_by_id.get(row.get("game_id", ""))
        if game_row is None:
            unmatched_decisions += 1
            continue

        name = classify_game(game_row)
        tally = tallies[name]
        player = _to_int(row.get("player"))
        if player is None:
            continue
        winner = _to_int(game_row.get("winner"))
        mover_outcome = None if winner == 0 else (1 if winner == player else -1)

        depth = _to_int(row.get("depth"))
        search_score = _to_int(row.get("search_score"))
        static_eval = _to_int(row.get("static_eval"))
        elapsed_ms = _to_float(row.get("elapsed_ms"))
        nodes = _to_int(row.get("nodes"))

        if elapsed_ms is not None or nodes is not None:
            tally.timing.add(elapsed_ms, nodes)
            overall.timing.add(elapsed_ms, nodes)
        if depth is not None:
            tally.by_depth[depth].timing.add(elapsed_ms, nodes)
            overall_by_depth[depth].timing.add(elapsed_ms, nodes)

        if search_score is not None:
            tally.search.add(search_score, mover_outcome)
            overall.search.add(search_score, mover_outcome)
            if depth is not None:
                tally.by_depth[depth].search.add(search_score, mover_outcome)
                overall_by_depth[depth].search.add(search_score, mover_outcome)

        if static_eval is not None:
            tally.static.add(static_eval, mover_outcome)
            overall.static.add(static_eval, mover_outcome)
            if depth is not None:
                tally.by_depth[depth].static.add(static_eval, mover_outcome)
                overall_by_depth[depth].static.add(static_eval, mover_outcome)

    ordered = sorted(tallies.items(), key=lambda item: _matchup_sort_key(item[0]))
    total_wins = sum(tally.wins for tally in tallies.values())
    total_losses = sum(tally.losses for tally in tallies.values())
    total_draws = sum(tally.draws for tally in tallies.values())
    total_games = sum(tally.games for tally in tallies.values())

    overview = {
        "games": total_games,
        "depth6": {
            "wins": total_wins,
            "losses": total_losses,
            "draws": total_draws,
            "win_rate": (
                round(total_wins / total_games, 4) if total_games else None
            ),
            "score_rate": (
                round((total_wins + 0.5 * total_draws) / total_games, 4)
                if total_games
                else None
            ),
        },
        "timing": overall.timing.to_dict(),
        "search_score_sign_agreement": overall.search.to_dict(),
        "static_eval_sign_agreement": overall.static.to_dict(),
        "by_depth": {
            str(depth): tally.to_dict()
            for depth, tally in sorted(overall_by_depth.items())
        },
        "unmatched_decisions": unmatched_decisions,
    }

    return {
        "source": {
            "games": str(games_path),
            "decisions": str(decisions_path),
        },
        "overview": overview,
        "matchups": {name: tally.to_dict() for name, tally in ordered},
    }


def _format_rate(value: float | None) -> str:
    if value is None:
        return "—"
    return f"{value * 100:.1f}%"


def _format_number(value: float | int | None, digits: int = 1) -> str:
    if value is None:
        return "—"
    if isinstance(value, int):
        return str(value)
    return f"{value:.{digits}f}"


def _sign_table(summary: dict[str, Any], key: str) -> list[str]:
    lines = [
        "| Scope | Decisive decisions | Agree | Rate | Zero scores | Draw decisions excluded |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    rows: list[tuple[str, dict[str, Any]]] = [
        ("Overall", summary["overview"][key]),
    ]
    rows.extend(
        (name, matchup[key]) for name, matchup in summary["matchups"].items()
    )
    for name, data in rows:
        lines.append(
            f"| {name} | {data['decisions']} | {data['agree']} | "
            f"{_format_rate(data['agreement_rate'])} | {data['zero_scores']} | "
            f"{data['draw_decisions_excluded']} |"
        )
    return lines


def render_markdown(summary: dict[str, Any]) -> str:
    """Render the summary as Markdown tables for the report."""

    lines: list[str] = ["# Tournament summary", ""]
    overview = summary["overview"]
    lines.append(
        f"Games: {overview['games']} | Depth-6 W-L-D: "
        f"{overview['depth6']['wins']}-{overview['depth6']['losses']}-"
        f"{overview['depth6']['draws']} | Scored decisions: "
        f"{overview['search_score_sign_agreement']['decisions']}"
    )
    lines.append("")
    lines.append(
        "The tournament is evaluation-only: logged games and hand-crafted "
        "positions are never used to train or tune the engine."
    )
    lines.append("")

    lines.append("## Matchup results")
    lines.append("")
    lines.append(
        "| Matchup | Games | Depth-6 W | L | D | Win rate | Score rate | "
        "Avg moves | Avg game (s) | AI move avg (ms) |"
    )
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for name, data in summary["matchups"].items():
        depth6 = data["depth6"]
        lines.append(
            f"| {name} | {data['games']} | {depth6['wins']} | "
            f"{depth6['losses']} | {depth6['draws']} | "
            f"{_format_rate(depth6['win_rate'])} | "
            f"{_format_rate(depth6['score_rate'])} | "
            f"{_format_number(data['avg_moves'], 2)} | "
            f"{_format_number(data['avg_game_elapsed_s'], 3)} | "
            f"{_format_number(data['timing']['avg_ms'], 1)} |"
        )
    lines.append("")
    lines.append(
        "Depth-6 W/L/D are from the depth-6 player's perspective. Score rate is "
        "(wins + 0.5 × draws) / games. Timing covers all logged AI moves in the matchup."
    )
    lines.append("")

    lines.append("## Depth-6 results by color")
    lines.append("")
    lines.append("| Matchup | As Red (W-L-D) | As Yellow (W-L-D) |")
    lines.append("|---|---|---|")
    for name, data in summary["matchups"].items():
        red = data["by_color"]["red"]
        yellow = data["by_color"]["yellow"]
        lines.append(
            f"| {name} | {red['wins']}-{red['losses']}-{red['draws']} | "
            f"{yellow['wins']}-{yellow['losses']}-{yellow['draws']} |"
        )
    lines.append("")

    lines.append("## Evaluation-sign agreement")
    lines.append("")
    lines.append(
        "Scores are from the side to move at each decision. Each scored decision "
        "is normalized against the moving player's eventual outcome (win = +1, "
        "loss = −1). Draw games are excluded from the primary rate and counted "
        "separately. A zero score counts as a disagreement."
    )
    lines.append("")
    lines.append("### Search score")
    lines.append("")
    lines.extend(_sign_table(summary, "search_score_sign_agreement"))
    lines.append("")
    lines.append("### Static evaluation")
    lines.append("")
    lines.extend(_sign_table(summary, "static_eval_sign_agreement"))
    lines.append("")

    lines.append("## Timing and search statistics by depth")
    lines.append("")
    lines.append(
        "| Depth | AI moves | Avg ms | Median ms | Max ms | Avg nodes | Max nodes |"
    )
    lines.append("|---:|---:|---:|---:|---:|---:|---:|")
    for depth, data in summary["overview"]["by_depth"].items():
        lines.append(
            f"| {depth} | {data['decisions']} | "
            f"{_format_number(data['avg_ms'], 1)} | "
            f"{_format_number(data['median_ms'], 1)} | "
            f"{_format_number(data['max_ms'], 1)} | "
            f"{_format_number(data['avg_nodes'], 1)} | "
            f"{_format_number(data['max_nodes'], 0)} |"
        )
    lines.append("")

    depth6_rows = [
        (name, data["by_depth"]["6"])
        for name, data in summary["matchups"].items()
        if "6" in data["by_depth"]
    ]
    if depth6_rows:
        lines.append("## Depth-6 timing by matchup")
        lines.append("")
        lines.append(
            "| Matchup | Depth-6 moves | Avg ms | Median ms | Max ms | Avg nodes | Max nodes |"
        )
        lines.append("|---|---:|---:|---:|---:|---:|---:|")
        for name, data in depth6_rows:
            lines.append(
                f"| {name} | {data['decisions']} | "
                f"{_format_number(data['avg_ms'], 1)} | "
                f"{_format_number(data['median_ms'], 1)} | "
                f"{_format_number(data['max_ms'], 1)} | "
                f"{_format_number(data['avg_nodes'], 1)} | "
                f"{_format_number(data['max_nodes'], 0)} |"
            )
        lines.append("")

    return "\n".join(lines)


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
        "--json",
        dest="json_path",
        default=str(ROOT / "results" / "summary.json"),
        help="path to write the structured summary JSON",
    )
    parser.add_argument(
        "--markdown",
        dest="markdown_path",
        default=str(ROOT / "results" / "summary.md"),
        help="path to write the Markdown summary",
    )
    args = parser.parse_args(argv)

    games_path = Path(args.games)
    if not games_path.exists():
        print(f"error: games log not found: {games_path}", file=sys.stderr)
        return 1

    summary = summarize(games_path, args.decisions)
    if summary["overview"]["games"] == 0:
        print(f"error: no games found in {games_path}", file=sys.stderr)
        return 1

    markdown = render_markdown(summary)

    json_path = Path(args.json_path)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    markdown_path = Path(args.markdown_path)
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.write_text(markdown + "\n", encoding="utf-8")

    print(markdown)
    print()
    print(f"wrote {json_path} and {markdown_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
