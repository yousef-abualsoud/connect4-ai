"""Hand-crafted tactical positions and validation helpers."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from connect4.board import Board
from connect4.search import search

ALLOWED_CATEGORIES = {
    "immediate_win",
    "immediate_block",
    "forced_trap",
    "double_threat_defense",
}


@dataclass(frozen=True)
class PositionCase:
    id: str
    name: str
    category: str
    moves: tuple[int, ...]
    expected_moves: tuple[int, ...]
    min_depth: int
    description: str = ""

    def board(self) -> Board:
        return Board.from_moves(self.moves)


@dataclass(frozen=True)
class PositionResult:
    case_id: str
    depth: int
    best_move: int | None
    expected_moves: tuple[int, ...]
    passed: bool
    score: int
    nodes: int
    elapsed: float


def load_positions(path: str | Path = "data/handcrafted_positions.json") -> list[PositionCase]:
    """Load and validate a hand-crafted position file."""

    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("positions file must contain a JSON list")

    cases: list[PositionCase] = []
    seen: set[str] = set()
    for item in raw:
        case = PositionCase(
            id=str(item["id"]),
            name=str(item["name"]),
            category=str(item["category"]),
            moves=tuple(int(move) for move in item["moves"]),
            expected_moves=tuple(int(move) for move in item["expected_moves"]),
            min_depth=int(item["min_depth"]),
            description=str(item.get("description", "")),
        )
        if case.id in seen:
            raise ValueError(f"duplicate position id: {case.id}")
        seen.add(case.id)
        if case.category not in ALLOWED_CATEGORIES:
            raise ValueError(f"unknown category {case.category!r} in {case.id}")
        if case.min_depth < 1:
            raise ValueError(f"min_depth must be positive in {case.id}")
        board = case.board()
        if board.is_terminal():
            raise ValueError(f"position {case.id} is already terminal")
        if not case.expected_moves:
            raise ValueError(f"position {case.id} has no expected moves")
        for col in case.expected_moves:
            if not board.is_legal(col):
                raise ValueError(f"expected move {col} is illegal in {case.id}")
        cases.append(case)
    return cases


def validate_case(case: PositionCase, depth: int) -> PositionResult:
    board = case.board()
    result = search(board, depth)
    return PositionResult(
        case_id=case.id,
        depth=depth,
        best_move=result.best_move,
        expected_moves=case.expected_moves,
        passed=result.best_move in case.expected_moves,
        score=result.score,
        nodes=result.nodes,
        elapsed=result.elapsed,
    )


def validate_all(
    cases: Iterable[PositionCase],
    depths: Iterable[int] = (1, 4, 6),
) -> dict[int, list[PositionResult]]:
    cases = list(cases)
    return {
        depth: [validate_case(case, depth) for case in cases]
        for depth in depths
    }
