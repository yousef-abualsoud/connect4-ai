"""CSV logging for games and per-move decisions."""

from __future__ import annotations

import csv
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from connect4.game import Decision, GameRecord

GAME_FIELDS: tuple[str, ...] = (
    "game_id",
    "timestamp",
    "red_player",
    "red_depth",
    "yellow_player",
    "yellow_depth",
    "opening",
    "moves",
    "winner",
    "result",
    "reason",
    "num_moves",
    "elapsed_s",
)

DECISION_FIELDS: tuple[str, ...] = (
    "game_id",
    "ply",
    "player",
    "player_name",
    "depth",
    "move",
    "search_score",
    "static_eval",
    "nodes",
    "elapsed_ms",
)


def _format_optional(value: Any) -> Any:
    return "" if value is None else value


def _format_moves(moves: list[int]) -> str:
    return " ".join(str(move) for move in moves)


def _parse_moves(value: str) -> list[int]:
    return [int(token) for token in value.split()] if value else []


def _append_rows(path: Path, fields: tuple[str, ...], rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    needs_header = not path.exists() or path.stat().st_size == 0
    with path.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        if needs_header:
            writer.writeheader()
        writer.writerows(rows)


class GameLogger:
    """Append game and decision rows to CSV files."""

    def __init__(
        self,
        games_path: str | Path = "data/games.csv",
        decisions_path: str | Path = "data/decisions.csv",
    ) -> None:
        self.games_path = Path(games_path)
        self.decisions_path = Path(decisions_path)

    def log_game(
        self,
        record: GameRecord,
        *,
        game_id: str | None = None,
        timestamp: str | None = None,
    ) -> str:
        if game_id is None:
            now = datetime.now(timezone.utc)
            game_id = now.strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8]
        if timestamp is None:
            timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")

        game_row = {
            "game_id": game_id,
            "timestamp": timestamp,
            "red_player": record.red_name,
            "red_depth": _format_optional(record.red_depth),
            "yellow_player": record.yellow_name,
            "yellow_depth": _format_optional(record.yellow_depth),
            "opening": _format_moves(record.opening_moves),
            "moves": _format_moves(record.moves),
            "winner": record.winner,
            "result": record.result,
            "reason": record.reason,
            "num_moves": record.num_moves,
            "elapsed_s": f"{record.elapsed:.6f}",
        }
        _append_rows(self.games_path, GAME_FIELDS, [game_row])

        decision_rows = [
            {
                "game_id": game_id,
                "ply": decision.ply,
                "player": decision.player,
                "player_name": decision.player_name,
                "depth": _format_optional(decision.depth),
                "move": decision.move,
                "search_score": _format_optional(decision.search_score),
                "static_eval": _format_optional(decision.static_eval),
                "nodes": _format_optional(decision.nodes),
                "elapsed_ms": (
                    f"{decision.elapsed * 1000:.3f}"
                    if decision.elapsed is not None
                    else ""
                ),
            }
            for decision in record.decisions
        ]
        if decision_rows:
            _append_rows(self.decisions_path, DECISION_FIELDS, decision_rows)
        return game_id


def read_games(path: str | Path = "data/games.csv") -> list[dict[str, str]]:
    path = Path(path)
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def read_decisions(path: str | Path = "data/decisions.csv") -> list[dict[str, str]]:
    path = Path(path)
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def moves_from_row(row: dict[str, str]) -> list[int]:
    return _parse_moves(row.get("moves", ""))


def opening_from_row(row: dict[str, str]) -> list[int]:
    return _parse_moves(row.get("opening", ""))
