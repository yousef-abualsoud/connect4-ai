"""Headless Pygame UI smoke tests."""

from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from connect4.game_log import GameLogger, read_decisions, read_games
from connect4.ui import (
    BOARD_H,
    BOARD_X,
    BOARD_Y,
    CELL,
    Connect4UI,
    save_screenshot,
)


def make_ui(tmp_path, difficulty: str = "easy") -> Connect4UI:
    logger = GameLogger(tmp_path / "games.csv", tmp_path / "decisions.csv")
    return Connect4UI(difficulty=difficulty, logger=logger)


def column_click(col: int) -> tuple[int, int]:
    return (
        BOARD_X + col * CELL + CELL // 2,
        BOARD_Y + BOARD_H - 20,
    )


def test_ui_smoke_move_and_screenshot(tmp_path) -> None:
    ui = make_ui(tmp_path)
    try:
        ui.render_once()
        screenshot = save_screenshot(ui, tmp_path / "ui.png")
        assert screenshot.exists()
        assert screenshot.stat().st_size > 1000

        result = ui.handle_click(column_click(3))
        assert result == "move"
        assert ui.moves[0] == 3
        assert len(ui.moves) == 2
        assert ui.last_result is not None
        assert ui.last_result.depth == 1
        assert ui.last_static_eval is not None
        assert ui.board.current_player == 1
        ui.render_once()
    finally:
        ui.close()


def test_ui_difficulty_buttons_and_new_game(tmp_path) -> None:
    ui = make_ui(tmp_path)
    try:
        ui.handle_click(column_click(3))
        assert ui.moves

        assert ui.handle_click(ui.difficulty_rects["hard"].center) == "difficulty"
        assert ui.difficulty == "hard"
        assert ui.ai_player.depth == 6
        assert ui.moves == []
        assert ui.last_result is None

        ui.handle_click(column_click(2))
        assert ui.moves
        assert ui.handle_click(ui.new_game_rect.center) == "new_game"
        assert ui.moves == []
        assert ui.board.current_player == 1
    finally:
        ui.close()


def test_ui_logs_completed_game(tmp_path) -> None:
    ui = make_ui(tmp_path, difficulty="easy")
    try:
        for _ in range(42):
            if ui.game_over:
                break
            col = next(
                col for col in (3, 2, 4, 1, 5, 0, 6) if ui.board.is_legal(col)
            )
            assert ui.human_move(col)
        assert ui.game_over
        assert ui.record is not None
        assert ui.record.num_moves == len(ui.moves)
        assert ui.record.winner == ui.board.winner()

        games = read_games(tmp_path / "games.csv")
        assert len(games) == 1
        row = games[0]
        assert row["red_player"] == "human"
        assert row["yellow_player"] == "ai"
        assert row["yellow_depth"] == "1"
        assert row["winner"] == str(ui.record.winner)
        assert row["num_moves"] == str(len(ui.moves))

        decisions = read_decisions(tmp_path / "decisions.csv")
        assert len(decisions) == len(ui.moves)
        assert any(
            row["player_name"] == "ai" and row["search_score"] != ""
            for row in decisions
        )
    finally:
        ui.close()
