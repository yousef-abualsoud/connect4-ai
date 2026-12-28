#!/usr/bin/env python3
"""Launch the Connect 4 AI Pygame interface."""

from __future__ import annotations

import argparse

from connect4 import __version__
from connect4.players import DIFFICULTY_LEVELS


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--difficulty",
        choices=sorted(DIFFICULTY_LEVELS),
        default="medium",
        help="starting AI difficulty (default: medium)",
    )
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args(argv)

    # Imported lazily so engine-only workflows do not require pygame.
    from connect4.ui import Connect4UI

    ui = Connect4UI(difficulty=args.difficulty)
    ui.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
