"""Pygame interface for playing Connect 4 against the AI."""

from __future__ import annotations

import time
from pathlib import Path

import pygame

from connect4.board import COLS, EMPTY, RED, ROWS, YELLOW, Board
from connect4.game import Decision, GameRecord
from connect4.game_log import GameLogger
from connect4.players import DIFFICULTY_LEVELS, AIPlayer
from connect4.search import SearchResult

WINDOW_W = 1060
WINDOW_H = 700
CELL = 82
BOARD_X = 40
BOARD_Y = 120
BOARD_W = COLS * CELL
BOARD_H = ROWS * CELL
SIDEBAR_X = 648
SIDEBAR_W = WINDOW_W - SIDEBAR_X - 28

# Colours
BG = (16, 20, 32)
PANEL = (27, 33, 52)
PANEL_EDGE = (46, 56, 84)
BOARD_BG = (28, 91, 168)
BOARD_EDGE = (17, 61, 120)
EMPTY_COLOR = (11, 18, 31)
RED_DISC = (229, 72, 77)
RED_HIGHLIGHT = (255, 138, 138)
YELLOW_DISC = (245, 197, 66)
YELLOW_HIGHLIGHT = (255, 231, 139)
TEXT = (236, 240, 248)
MUTED = (156, 167, 190)
ACCENT = (92, 170, 255)
BUTTON = (39, 47, 72)
BUTTON_HOVER = (51, 61, 92)
SUCCESS = (100, 215, 155)
WARNING = (255, 180, 90)

DIFFICULTY_LABELS = {
    "easy": "Easy  |  depth 1",
    "medium": "Medium  |  depth 4",
    "hard": "Hard  |  depth 6",
}


class Connect4UI:
    """Human (Red) vs AI (Yellow) Pygame application."""

    def __init__(
        self,
        *,
        difficulty: str = "medium",
        logger: GameLogger | None = None,
    ) -> None:
        pygame.display.init()
        pygame.font.init()
        self.screen = pygame.display.set_mode((WINDOW_W, WINDOW_H))
        pygame.display.set_caption("Connect 4 AI")
        self.clock = pygame.time.Clock()

        self._fonts = {
            "title": pygame.font.Font(None, 42),
            "heading": pygame.font.Font(None, 30),
            "body": pygame.font.Font(None, 24),
            "small": pygame.font.Font(None, 20),
            "tiny": pygame.font.Font(None, 17),
        }

        self.logger = logger if logger is not None else GameLogger()
        self.difficulty = difficulty.lower()
        if self.difficulty not in DIFFICULTY_LEVELS:
            raise ValueError(f"unknown difficulty: {difficulty!r}")
        self.ai_player = AIPlayer.from_difficulty(self.difficulty)

        self.mouse_pos = (0, 0)
        self.hover_col: int | None = None
        self.frame_count = 0
        self._build_layout()
        self.new_game()

    # ------------------------------------------------------------------
    # Layout
    # ------------------------------------------------------------------
    def _build_layout(self) -> None:
        self.difficulty_rects: dict[str, pygame.Rect] = {}
        y = 132
        for name in ("easy", "medium", "hard"):
            self.difficulty_rects[name] = pygame.Rect(SIDEBAR_X, y, SIDEBAR_W, 40)
            y += 48
        self.new_game_rect = pygame.Rect(SIDEBAR_X, 286, SIDEBAR_W, 44)
        self.thinking_rect = pygame.Rect(SIDEBAR_X - 4, 346, SIDEBAR_W + 8, 328)

    # ------------------------------------------------------------------
    # Game state
    # ------------------------------------------------------------------
    def new_game(self) -> None:
        self.board = Board()
        self.moves: list[int] = []
        self.decisions: list[Decision] = []
        self.game_over = False
        self.game_logged = False
        self.result_text = ""
        self.last_result: SearchResult | None = None
        self.last_static_eval: int | None = None
        self.thinking = False
        self.hover_col = None
        self.record: GameRecord | None = None
        self.game_start = time.perf_counter()

    def set_difficulty(self, difficulty: str) -> None:
        key = difficulty.lower()
        if key not in DIFFICULTY_LEVELS:
            raise ValueError(f"unknown difficulty: {difficulty!r}")
        self.difficulty = key
        self.ai_player = AIPlayer.from_difficulty(key)
        self.new_game()

    @property
    def human_turn(self) -> bool:
        return (
            not self.game_over
            and not self.thinking
            and self.board.current_player == RED
        )

    def _record_decision(
        self,
        player: int,
        player_name: str,
        depth: int | None,
        move: int,
        *,
        search_score: int | None = None,
        static_eval: int | None = None,
        nodes: int | None = None,
        elapsed: float | None = None,
    ) -> None:
        self.decisions.append(
            Decision(
                ply=len(self.moves) + 1,
                player=player,
                player_name=player_name,
                depth=depth,
                move=move,
                search_score=search_score,
                static_eval=static_eval,
                nodes=nodes,
                elapsed=elapsed,
            )
        )

    def human_move(self, col: int) -> bool:
        if not self.human_turn or not self.board.is_legal(col):
            return False
        self._record_decision(RED, "human", None, col)
        self.board.make_move(col)
        self.moves.append(col)
        if self._check_game_end():
            return True
        self.ai_turn()
        return True

    def ai_turn(self) -> bool:
        if self.game_over or self.thinking:
            return False

        self.thinking = True
        self.hover_col = None
        self.draw()
        pygame.display.flip()

        try:
            move = self.ai_player.choose_move(self.board)
            result = self.ai_player.last_result
            static_eval = self.ai_player.last_static_eval
            if result is None:
                raise RuntimeError("AI did not return a search result")
            self._record_decision(
                YELLOW,
                "ai",
                self.ai_player.depth,
                move,
                search_score=result.score,
                static_eval=static_eval,
                nodes=result.nodes,
                elapsed=result.elapsed,
            )
            self.board.make_move(move)
            self.moves.append(move)
            self.last_result = result
            self.last_static_eval = static_eval
        finally:
            self.thinking = False

        self._check_game_end()
        self.draw()
        pygame.display.flip()
        return True

    def _check_game_end(self) -> bool:
        winner = self.board.winner()
        if winner == EMPTY and not self.board.is_full():
            return False

        self.game_over = True
        if winner == RED:
            self.result_text = "You win!"
        elif winner == YELLOW:
            self.result_text = "AI wins!"
        else:
            self.result_text = "Draw!"

        self.record = GameRecord(
            red_name="human",
            yellow_name="ai",
            red_depth=None,
            yellow_depth=self.ai_player.depth,
            moves=list(self.moves),
            winner=winner,
            reason="draw" if winner == EMPTY else "win",
            decisions=list(self.decisions),
            elapsed=time.perf_counter() - self.game_start,
        )
        if not self.game_logged:
            self.logger.log_game(self.record)
            self.game_logged = True
        return True

    # ------------------------------------------------------------------
    # Input
    # ------------------------------------------------------------------
    def column_at_x(self, x: int) -> int | None:
        if BOARD_X <= x < BOARD_X + BOARD_W:
            return int((x - BOARD_X) // CELL)
        return None

    def _hover_column(self, pos: tuple[int, int]) -> int | None:
        if not self.human_turn:
            return None
        x, y = pos
        if not (BOARD_Y - 24 <= y <= BOARD_Y + BOARD_H):
            return None
        col = self.column_at_x(x)
        if col is not None and self.board.is_legal(col):
            return col
        return None

    def handle_click(self, pos: tuple[int, int]) -> str | None:
        if self.new_game_rect.collidepoint(pos):
            self.new_game()
            return "new_game"

        for name, rect in self.difficulty_rects.items():
            if rect.collidepoint(pos):
                self.set_difficulty(name)
                return "difficulty"

        if not self.human_turn:
            return None
        x, y = pos
        if not (BOARD_Y - 24 <= y <= BOARD_Y + BOARD_H):
            return None
        col = self.column_at_x(x)
        if col is not None and self.board.is_legal(col):
            self.human_move(col)
            return "move"
        return None

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------
    def _draw_text(
        self,
        text: str,
        x: int,
        y: int,
        *,
        font: str = "body",
        color: tuple[int, int, int] = TEXT,
    ) -> None:
        surface = self._fonts[font].render(text, True, color)
        self.screen.blit(surface, (x, y))

    def _cell_center(self, row: int, col: int) -> tuple[int, int]:
        x = BOARD_X + col * CELL + CELL // 2
        y = BOARD_Y + (ROWS - 1 - row) * CELL + CELL // 2
        return x, y

    def _draw_board(self) -> None:
        outer = pygame.Rect(BOARD_X - 12, BOARD_Y - 12, BOARD_W + 24, BOARD_H + 24)
        pygame.draw.rect(self.screen, BOARD_EDGE, outer, border_radius=22)
        inner = pygame.Rect(BOARD_X - 6, BOARD_Y - 6, BOARD_W + 12, BOARD_H + 12)
        pygame.draw.rect(self.screen, BOARD_BG, inner, border_radius=18)

        last_move = self.board.last_move
        last_row = self.board.heights[last_move] - 1 if last_move is not None else None

        for row in range(ROWS):
            for col in range(COLS):
                center = self._cell_center(row, col)
                value = self.board.cell(row, col)
                if value == EMPTY:
                    pygame.draw.circle(self.screen, EMPTY_COLOR, center, 31)
                else:
                    color = RED_DISC if value == RED else YELLOW_DISC
                    highlight = RED_HIGHLIGHT if value == RED else YELLOW_HIGHLIGHT
                    pygame.draw.circle(self.screen, color, center, 31)
                    pygame.draw.circle(
                        self.screen,
                        highlight,
                        (center[0] - 9, center[1] - 9),
                        9,
                    )
                    pygame.draw.circle(self.screen, (0, 0, 0), center, 31, 2)

                if last_move == col and last_row == row:
                    pygame.draw.circle(self.screen, (255, 255, 255), center, 12, 2)

        if self.hover_col is not None and self.human_turn:
            col = self.hover_col
            if self.board.is_legal(col):
                x = BOARD_X + col * CELL
                rect = pygame.Rect(x + 5, BOARD_Y + 5, CELL - 10, BOARD_H - 10)
                pygame.draw.rect(
                    self.screen,
                    (255, 255, 255),
                    rect,
                    2,
                    border_radius=14,
                )
                cx = x + CELL // 2
                pygame.draw.polygon(
                    self.screen,
                    (255, 255, 255),
                    [
                        (cx - 10, BOARD_Y - 22),
                        (cx + 10, BOARD_Y - 22),
                        (cx, BOARD_Y - 10),
                    ],
                )

    def _draw_sidebar(self) -> None:
        panel = pygame.Rect(SIDEBAR_X - 14, 16, SIDEBAR_W + 28, WINDOW_H - 32)
        pygame.draw.rect(self.screen, PANEL, panel, border_radius=20)
        pygame.draw.rect(self.screen, PANEL_EDGE, panel, 1, border_radius=20)

        self._draw_text("Game panel", SIDEBAR_X, 28, font="title")
        self._draw_text(
            "Negamax + alpha-beta pruning",
            SIDEBAR_X,
            66,
            font="small",
            color=MUTED,
        )

        self._draw_text("Difficulty", SIDEBAR_X, 106, font="small", color=MUTED)
        for name, rect in self.difficulty_rects.items():
            selected = name == self.difficulty
            hovered = rect.collidepoint(self.mouse_pos)
            fill = ACCENT if selected else (BUTTON_HOVER if hovered else BUTTON)
            pygame.draw.rect(self.screen, fill, rect, border_radius=10)
            text_color = (10, 22, 42) if selected else TEXT
            self._draw_text(
                DIFFICULTY_LABELS[name],
                rect.x + 14,
                rect.y + 11,
                font="small",
                color=text_color,
            )

        hovered = self.new_game_rect.collidepoint(self.mouse_pos)
        pygame.draw.rect(
            self.screen,
            SUCCESS if hovered else (60, 160, 115),
            self.new_game_rect,
            border_radius=10,
        )
        self._draw_text(
            "New Game",
            self.new_game_rect.x + 14,
            self.new_game_rect.y + 12,
            font="small",
            color=(8, 28, 20),
        )

        # Thinking / search panel
        pygame.draw.rect(self.screen, (21, 27, 44), self.thinking_rect, border_radius=14)
        pygame.draw.rect(
            self.screen,
            PANEL_EDGE,
            self.thinking_rect,
            1,
            border_radius=14,
        )
        px = self.thinking_rect.x + 16
        py = self.thinking_rect.y + 14
        self._draw_text("AI thinking", px, py, font="heading")
        self._draw_text(
            "Scores are from the AI's side to move.",
            px,
            py + 28,
            font="tiny",
            color=MUTED,
        )

        content_y = py + 58
        if self.thinking:
            dots = "." * (1 + (self.frame_count // 10) % 3)
            self._draw_text(
                f"Searching depth {self.ai_player.depth}{dots}",
                px,
                content_y,
                font="body",
                color=ACCENT,
            )
            self._draw_text(
                "Negamax with alpha-beta pruning",
                px,
                content_y + 28,
                font="small",
                color=MUTED,
            )
        elif self.last_result is not None:
            result = self.last_result
            best = result.best_move
            best_text = f"column {best + 1}" if best is not None else "none"
            self._draw_text(
                f"Depth {result.depth} plies   Best move: {best_text}",
                px,
                content_y,
                font="small",
            )
            self._draw_text(
                f"Score: {result.score:+d}   Nodes: {result.nodes:,}",
                px,
                content_y + 28,
                font="small",
            )
            self._draw_text(
                f"Cutoffs: {result.cutoffs:,}   Time: {result.elapsed * 1000:.1f} ms",
                px,
                content_y + 56,
                font="small",
                color=MUTED,
            )
            static_text = (
                f"Static eval: {self.last_static_eval:+d}"
                if self.last_static_eval is not None
                else "Static eval: n/a"
            )
            self._draw_text(static_text, px, content_y + 84, font="small", color=MUTED)

            self._draw_text(
                "Root scores (columns 1-7):",
                px,
                content_y + 122,
                font="tiny",
                color=MUTED,
            )
            for index, (col, score) in enumerate(sorted(result.root_scores.items())):
                x = px + (index % 4) * 82
                y = content_y + 146 + (index // 4) * 24
                self._draw_text(
                    f"{col + 1}: {score:+d}",
                    x,
                    y,
                    font="tiny",
                    color=TEXT if col == best else MUTED,
                )
        else:
            self._draw_text(
                "Make a move to see the search.",
                px,
                content_y,
                font="small",
                color=MUTED,
            )
            self._draw_text(
                "The AI's depth, score, nodes, timing,",
                px,
                content_y + 28,
                font="tiny",
                color=MUTED,
            )
            self._draw_text(
                "and root scores will appear here.",
                px,
                content_y + 48,
                font="tiny",
                color=MUTED,
            )

        self._draw_text(
            "You: Red    AI: Yellow",
            px,
            self.thinking_rect.bottom - 28,
            font="tiny",
            color=MUTED,
        )

    def _draw_header(self) -> None:
        self._draw_text("Connect 4 AI", BOARD_X, 22, font="title")
        if self.game_over:
            color = SUCCESS if self.result_text == "You win!" else WARNING
            self._draw_text(self.result_text, BOARD_X, 68, font="heading", color=color)
        elif self.thinking:
            self._draw_text(
                "AI is thinking...",
                BOARD_X,
                68,
                font="heading",
                color=ACCENT,
            )
        else:
            self._draw_text(
                "Your turn - click a column to drop a disc",
                BOARD_X,
                68,
                font="body",
                color=MUTED,
            )

    def draw(self) -> None:
        self.screen.fill(BG)
        self._draw_header()
        self._draw_board()
        self._draw_sidebar()

    def render_once(self) -> None:
        self.draw()
        pygame.display.flip()

    # ------------------------------------------------------------------
    # Main loop
    # ------------------------------------------------------------------
    def run(self, max_frames: int | None = None) -> None:
        running = True
        frames = 0
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.MOUSEMOTION:
                    self.mouse_pos = event.pos
                    self.hover_col = self._hover_column(event.pos)
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self.mouse_pos = event.pos
                    self.handle_click(event.pos)
                    self.hover_col = self._hover_column(event.pos)
            self.draw()
            pygame.display.flip()
            self.clock.tick(60)
            self.frame_count += 1
            frames += 1
            if max_frames is not None and frames >= max_frames:
                running = False
        pygame.quit()

    def close(self) -> None:
        pygame.quit()


def save_screenshot(ui: Connect4UI, path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    ui.render_once()
    pygame.image.save(ui.screen, str(path))
    return path
