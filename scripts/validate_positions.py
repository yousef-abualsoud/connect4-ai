#!/usr/bin/env python3
"""Validate the 20 hand-crafted tactical positions at each difficulty depth."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from connect4.positions import load_positions, validate_all  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--positions",
        default=str(ROOT / "data" / "handcrafted_positions.json"),
        help="path to the hand-crafted positions JSON file",
    )
    parser.add_argument(
        "--depths",
        default="1,4,6",
        help="comma-separated search depths (default: 1,4,6)",
    )
    parser.add_argument(
        "--json",
        dest="json_path",
        default=None,
        help="optional path to write detailed JSON results",
    )
    args = parser.parse_args(argv)

    depths = [int(value) for value in args.depths.split(",") if value.strip()]
    cases = load_positions(args.positions)
    results = validate_all(cases, depths)

    by_case: dict[str, dict[int, object]] = {case.id: {} for case in cases}
    for depth, depth_results in results.items():
        for result in depth_results:
            by_case[result.case_id][depth] = result

    header = f"{'id':34} {'category':24} " + " ".join(f"d{d:<2}" for d in depths)
    print(header)
    print("-" * len(header))
    for case in cases:
        cells = []
        for depth in depths:
            result = by_case[case.id][depth]
            cells.append("ok " if result.passed else f"x{result.best_move} ")
        print(f"{case.id:34} {case.category:24} " + " ".join(cells))

    print()
    for depth in depths:
        passed = sum(result.passed for result in results[depth])
        total = len(results[depth])
        print(f"depth {depth}: {passed}/{total} correct")
        if depth in (4, 6) and passed != total:
            print(f"ERROR: required depth {depth} did not solve every position")
            for result in results[depth]:
                if not result.passed:
                    print(
                        f"  {result.case_id}: played {result.best_move}, "
                        f"expected one of {result.expected_moves}"
                    )

    if args.json_path:
        payload = {
            "positions": len(cases),
            "depths": {
                str(depth): {
                    "passed": sum(result.passed for result in results[depth]),
                    "total": len(results[depth]),
                }
                for depth in depths
            },
            "results": [
                {
                    "id": case.id,
                    "name": case.name,
                    "category": case.category,
                    "min_depth": case.min_depth,
                    "depths": {
                        str(depth): {
                            "best_move": by_case[case.id][depth].best_move,
                            "expected_moves": list(by_case[case.id][depth].expected_moves),
                            "passed": by_case[case.id][depth].passed,
                            "score": by_case[case.id][depth].score,
                            "nodes": by_case[case.id][depth].nodes,
                            "elapsed_s": round(by_case[case.id][depth].elapsed, 6),
                        }
                        for depth in depths
                    },
                }
                for case in cases
            ],
        }
        output_path = Path(args.json_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {output_path}")

    required_depths = [depth for depth in (4, 6) if depth in results]
    failed = any(
        not result.passed
        for depth in required_depths
        for result in results[depth]
    )
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
