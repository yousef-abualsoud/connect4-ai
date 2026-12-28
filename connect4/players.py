"""Player implementations for headless games and the Pygame UI."""

from __future__ import annotations

import random
from typing import Callable, Protocol

from connect4.board import CENTER_ORDER, Board
from connect4.search import DEFAULT_EVALUATE, SearchResult, search

DIFFICULTY_LEVELS: dict[str, int] = {
    "easy": 1,
    "medium": 4,
    "hard": 6,
}


class Player(Protocol):
    name: str
    depth: int | None
    last_result: SearchResult | None
    last_static_eval: int | None

    def choose_move(self, board: Board, rng: random.Random | None = None) -> int:
        ...


class RandomPlayer:
    """Choose uniformly among legal columns."""

    name = "random"
    depth: int | None = None
    last_result: SearchResult | None = None
    last_static_eval: int | None = None

    def __init__(self, seed: int | None = None) -> None:
        self._rng = random.Random(seed) if seed is not None else None

    def choose_move(self, board: Board, rng: random.Random | None = None) -> int:
        chooser = rng or self._rng or random
        return chooser.choice(board.legal_moves())


class GreedyPlayer:
    """Take an immediate win, otherwise block, otherwise prefer the center."""

    name = "greedy"
    depth: int | None = None
    last_result: SearchResult | None = None
    last_static_eval: int | None = None

    def choose_move(self, board: Board, rng: random.Random | None = None) -> int:
        wins = set(board.immediate_winning_moves(board.current_player))
        if wins:
            return next(col for col in CENTER_ORDER if col in wins)

        blocks = set(board.immediate_winning_moves(board.opponent))
        if blocks:
            return next(col for col in CENTER_ORDER if col in blocks)

        legal = set(board.legal_moves())
        return next(col for col in CENTER_ORDER if col in legal)


class AIPlayer:
    """Depth-limited negamax player with alpha-beta pruning."""

    name = "ai"

    def __init__(
        self,
        depth: int,
        *,
        evaluate_fn: Callable[[Board], int] | None = None,
        tie_break: str = "center",
        rng: random.Random | None = None,
    ) -> None:
        if depth < 1:
            raise ValueError("depth must be at least 1")
        self.depth = depth
        self.evaluate_fn = evaluate_fn
        self.tie_break = tie_break
        self.rng = rng
        self.last_result: SearchResult | None = None
        self.last_static_eval: int | None = None

    @classmethod
    def from_difficulty(
        cls,
        difficulty: str,
        *,
        evaluate_fn: Callable[[Board], int] | None = None,
        tie_break: str = "center",
        rng: random.Random | None = None,
    ) -> "AIPlayer":
        """Create a player from the easy/medium/hard difficulty names."""

        key = difficulty.lower()
        if key not in DIFFICULTY_LEVELS:
            choices = ", ".join(sorted(DIFFICULTY_LEVELS))
            raise ValueError(f"unknown difficulty {difficulty!r}; choose from {choices}")
        return cls(
            DIFFICULTY_LEVELS[key],
            evaluate_fn=evaluate_fn,
            tie_break=tie_break,
            rng=rng,
        )

    def choose_move(self, board: Board, rng: random.Random | None = None) -> int:
        evaluator = self.evaluate_fn or DEFAULT_EVALUATE
        self.last_static_eval = evaluator(board)
        use_rng = rng if rng is not None else self.rng
        result = search(
            board,
            self.depth,
            evaluate_fn=self.evaluate_fn,
            rng=use_rng,
            tie_break=self.tie_break,
        )
        if result.best_move is None:
            raise ValueError("no legal move available")
        self.last_result = result
        return result.best_move
