"""Headless game runner shared by tests and the tournament script."""

from __future__ import annotations

import random
import time
from dataclasses import dataclass, field
from typing import Iterable

from connect4.board import EMPTY, RED, YELLOW, Board
from connect4.players import Player


@dataclass(frozen=True)
class Decision:
    """One move made by a player during a game."""

    ply: int
    player: int
    player_name: str
    depth: int | None
    move: int
    search_score: int | None = None
    static_eval: int | None = None
    nodes: int | None = None
    elapsed: float | None = None


@dataclass
class GameRecord:
    red_name: str
    yellow_name: str
    red_depth: int | None
    yellow_depth: int | None
    moves: list[int]
    winner: int
    reason: str
    decisions: list[Decision]
    elapsed: float
    opening_moves: list[int] = field(default_factory=list)

    @property
    def num_moves(self) -> int:
        return len(self.moves)

    @property
    def result(self) -> str:
        if self.winner == RED:
            return "red"
        if self.winner == YELLOW:
            return "yellow"
        return "draw"


def play_game(
    red: Player,
    yellow: Player,
    *,
    rng: random.Random | None = None,
    opening_moves: Iterable[int] = (),
) -> GameRecord:
    """Play one complete game and return its record.

    ``opening_moves`` are applied before the players start choosing, which lets
    the tournament use a shared set of seeded openings for independent games.
    """

    board = Board()
    rng = rng or random.Random()
    opening = list(opening_moves)
    for col in opening:
        board.make_move(col)

    moves = list(opening)
    decisions: list[Decision] = []
    start = time.perf_counter()

    if board.last_move_won():
        winner = board.opponent
        reason = "win"
    elif board.is_full():
        winner = EMPTY
        reason = "draw"
    else:
        while True:
            mover = board.current_player
            player = red if mover == RED else yellow
            move = player.choose_move(board, rng)
            if not board.is_legal(move):
                raise ValueError(
                    f"player {player.name!r} chose illegal column {move!r}"
                )

            result = getattr(player, "last_result", None)
            static_eval = getattr(player, "last_static_eval", None)
            decisions.append(
                Decision(
                    ply=len(moves) + 1,
                    player=mover,
                    player_name=player.name,
                    depth=getattr(player, "depth", None),
                    move=move,
                    search_score=result.score if result is not None else None,
                    static_eval=static_eval,
                    nodes=result.nodes if result is not None else None,
                    elapsed=result.elapsed if result is not None else None,
                )
            )

            board.make_move(move)
            moves.append(move)

            if board.last_move_won():
                winner = mover
                reason = "win"
                break
            if board.is_full():
                winner = EMPTY
                reason = "draw"
                break

    return GameRecord(
        red_name=red.name,
        yellow_name=yellow.name,
        red_depth=red.depth,
        yellow_depth=yellow.depth,
        moves=moves,
        winner=winner,
        reason=reason,
        decisions=decisions,
        elapsed=time.perf_counter() - start,
        opening_moves=opening,
    )
