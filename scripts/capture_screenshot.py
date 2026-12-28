#!/usr/bin/env python3
"""Capture a representative UI screenshot without opening a window."""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from connect4.game_log import GameLogger  # noqa: E402
from connect4.ui import Connect4UI, save_screenshot  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        default=str(ROOT / "report" / "assets" / "ui_screenshot.png"),
    )
    parser.add_argument(
        "--difficulty",
        choices=("easy", "medium", "hard"),
        default="hard",
    )
    parser.add_argument(
        "--moves",
        default="3,5,2",
        help="comma-separated human moves to play before capturing",
    )
    args = parser.parse_args(argv)

    human_moves = [int(value) for value in args.moves.split(",") if value.strip()]
    with tempfile.TemporaryDirectory() as tmp:
        logger = GameLogger(Path(tmp) / "games.csv", Path(tmp) / "decisions.csv")
        ui = Connect4UI(difficulty=args.difficulty, logger=logger)
        try:
            for col in human_moves:
                if ui.game_over:
                    break
                if ui.board.is_legal(col):
                    ui.human_move(col)
            output = save_screenshot(ui, args.output)
            print(f"wrote {output}")
        finally:
            ui.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
