"""Tests for the hand-crafted tactical position suite."""

from __future__ import annotations

from collections import Counter

from connect4.positions import load_positions, validate_all


def test_position_file_metadata() -> None:
    cases = load_positions()
    assert len(cases) == 20
    assert len({case.id for case in cases}) == 20
    assert Counter(case.category for case in cases) == {
        "immediate_win": 6,
        "immediate_block": 6,
        "forced_trap": 4,
        "double_threat_defense": 4,
    }
    assert all(case.expected_moves for case in cases)
    assert all(case.min_depth >= 1 for case in cases)
    for case in cases:
        board = case.board()
        assert not board.is_terminal()
        assert all(board.is_legal(col) for col in case.expected_moves)


def test_all_positions_solved_at_depth_4_and_6() -> None:
    cases = load_positions()
    results = validate_all(cases, (1, 4, 6))

    for depth in (4, 6):
        failed = [result for result in results[depth] if not result.passed]
        assert not failed, f"depth {depth} failures: {[r.case_id for r in failed]}"
        assert len(results[depth]) == 20

    passed_depth_1 = sum(result.passed for result in results[1])
    assert 0 < passed_depth_1 < 20, "depth 1 should solve some but not all positions"


def test_hard_cases_require_depth_4_or_more() -> None:
    cases = load_positions()
    results = validate_all(cases, (1, 4, 6))
    depth_1 = {result.case_id: result for result in results[1]}
    depth_4 = {result.case_id: result for result in results[4]}
    depth_6 = {result.case_id: result for result in results[6]}

    hard_cases = [case for case in cases if case.min_depth >= 4]
    assert len(hard_cases) == 9  # 1 diagonal block + 4 traps + 4 defenses
    for case in hard_cases:
        assert depth_1[case.id].passed is False, f"{case.id} should fail at depth 1"
        assert depth_4[case.id].passed is True, f"{case.id} should pass at depth 4"
        assert depth_6[case.id].passed is True, f"{case.id} should pass at depth 6"
