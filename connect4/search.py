"""Negamax search with alpha-beta pruning for Connect 4.

Scores are always from the perspective of the player whose turn it is.
A terminal win is worth ``WIN_SCORE - plies`` so the engine prefers a faster
win and a later loss.  Move ordering is:

1. immediate winning moves,
2. moves that block an opponent's immediate win,
3. remaining moves in center-first order.

That is a deliberate improvement over the Phase 2 outline (which placed the
center first): tactical moves are searched first, giving alpha-beta tighter
bounds and more cutoffs.
"""

from __future__ import annotations

import random
import time
from dataclasses import dataclass, field
from typing import Callable

from connect4.board import (
    CENTER_ORDER,
    COLUMN_MASK,
    Board,
)
from connect4.evaluate import evaluate as window_evaluate

WIN_SCORE = 1_000_000
INF = 10**9

BASELINE_CENTER_COLUMNS: tuple[int, ...] = (2, 3, 4)
BASELINE_CENTER_MASK = sum(COLUMN_MASK[col] for col in BASELINE_CENTER_COLUMNS)


def baseline_evaluate(board: Board) -> int:
    """Simple material + center heuristic used before the full evaluator.

    Milestone 3 replaces this with the 69-window evaluation function.
    """

    ours = board.stones(board.current_player)
    theirs = board.stones(board.opponent)
    score = 10 * (ours.bit_count() - theirs.bit_count())
    score += 3 * (
        (ours & BASELINE_CENTER_MASK).bit_count()
        - (theirs & BASELINE_CENTER_MASK).bit_count()
    )
    return score


# Milestone 3 replaces the baseline heuristic with the 69-window evaluator.
DEFAULT_EVALUATE: Callable[[Board], int] = window_evaluate


@dataclass
class SearchStats:
    nodes: int = 0
    leaves: int = 0
    cutoffs: int = 0


@dataclass
class SearchResult:
    best_move: int | None
    score: int
    depth: int
    root_scores: dict[int, int] = field(default_factory=dict)
    nodes: int = 0
    leaves: int = 0
    cutoffs: int = 0
    elapsed: float = 0.0


def order_moves(board: Board) -> list[int]:
    """Order legal moves: win, block, center-first, remaining.

    The order only affects search speed, never the minimax value.
    """

    legal = board.legal_moves()
    if len(legal) <= 1:
        return legal

    wins = set(board.immediate_winning_moves(board.current_player))
    blocks = set(board.immediate_winning_moves(board.opponent)) - wins

    ordered: list[int] = []
    if wins:
        ordered.extend(col for col in CENTER_ORDER if col in wins)
    if blocks:
        ordered.extend(col for col in CENTER_ORDER if col in blocks)
    ordered.extend(
        col for col in CENTER_ORDER if col in legal and col not in wins and col not in blocks
    )
    return ordered


def negamax(
    board: Board,
    depth: int,
    alpha: int,
    beta: int,
    evaluate_fn: Callable[[Board], int],
    stats: SearchStats,
    ply: int = 0,
) -> int:
    """Return the minimax value of ``board`` from the side to move.

    ``ply`` is the number of moves already played from the search root.  It is
    used to make wins at shallower plies score higher.
    """

    stats.nodes += 1

    if board.is_full():
        return 0

    if depth <= 0:
        stats.leaves += 1
        return evaluate_fn(board)

    best = -INF
    win_here = WIN_SCORE - (ply + 1)

    for col in order_moves(board):
        board.make_move(col)
        if board.last_move_won():
            score = win_here
        else:
            score = -negamax(
                board,
                depth - 1,
                -beta,
                -alpha,
                evaluate_fn,
                stats,
                ply + 1,
            )
        board.undo_move()

        if score > best:
            best = score
        if best > alpha:
            alpha = best
        if alpha >= beta:
            stats.cutoffs += 1
            break
        # An immediate win is the best score possible at this node.
        if best >= win_here:
            break

    return best


def search(
    board: Board,
    depth: int,
    *,
    evaluate_fn: Callable[[Board], int] | None = None,
    rng: random.Random | None = None,
    tie_break: str = "center",
    exact_root_scores: bool = True,
) -> SearchResult:
    """Search ``board`` to ``depth`` plies and return the best move.

    ``tie_break`` is ``"center"`` (prefer the first move in center-first
    order) or ``"random"`` (choose uniformly among equally valued best moves
    using ``rng``).  With ``exact_root_scores=True`` each root move is searched
    with a full window, which gives the UI exact scores to display.
    """

    if depth < 1:
        raise ValueError("depth must be at least 1")
    if tie_break not in ("center", "random"):
        raise ValueError("tie_break must be 'center' or 'random'")
    if tie_break == "random" and rng is None:
        raise ValueError("rng is required for random tie-breaking")

    evaluator = evaluate_fn or DEFAULT_EVALUATE
    stats = SearchStats(nodes=1)
    start = time.perf_counter()

    ordered = order_moves(board)
    if not ordered:
        return SearchResult(
            best_move=None,
            score=0,
            depth=depth,
            root_scores={},
            nodes=stats.nodes,
            leaves=stats.leaves,
            cutoffs=stats.cutoffs,
            elapsed=time.perf_counter() - start,
        )

    root_scores: dict[int, int] = {}
    best_score = -INF
    best_moves: list[int] = []

    for col in ordered:
        board.make_move(col)
        if board.last_move_won():
            score = WIN_SCORE - 1
        elif exact_root_scores:
            score = -negamax(
                board,
                depth - 1,
                -INF,
                INF,
                evaluator,
                stats,
                ply=1,
            )
        else:
            # Standard alpha-beta at the root; root_scores for moves after the
            # best one may be bounds rather than exact values.
            score = -negamax(
                board,
                depth - 1,
                -INF,
                -best_score if best_score != -INF else INF,
                evaluator,
                stats,
                ply=1,
            )
        board.undo_move()

        root_scores[col] = score
        if score > best_score:
            best_score = score
            best_moves = [col]
        elif score == best_score:
            best_moves.append(col)

    if tie_break == "random":
        best_move = rng.choice(best_moves)  # type: ignore[union-attr]
    else:
        best_move = best_moves[0]

    return SearchResult(
        best_move=best_move,
        score=best_score,
        depth=depth,
        root_scores=root_scores,
        nodes=stats.nodes,
        leaves=stats.leaves,
        cutoffs=stats.cutoffs,
        elapsed=time.perf_counter() - start,
    )
