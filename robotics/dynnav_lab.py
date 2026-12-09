"""Local integration with the separately installed DynNav research package."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from dataclasses import dataclass

WIDTH, HEIGHT = 6, 5
START, GOAL = (0, 2), (5, 2)
WALLS = frozenset((2, y) for y in range(HEIGHT) if y != 2)
BRIDGE = (2, 2)
TRIGGER = ((4, 2), (5, 2))
CELL_M = 0.8


def world_xy(cell):
    return ((cell[0] - START[0]) * CELL_M, (cell[1] - START[1]) * CELL_M)


def compare(probability=0.8, weight=4.0):
    """Call DynNav's real Python implementation; never substitute a mock planner."""
    if not math.isfinite(probability) or not 0 <= probability <= 1:
        raise ValueError("Probability must be in [0, 1].")
    if not math.isfinite(weight) or not 0 <= weight <= 50:
        raise ValueError("Recoverability weight must be in [0, 50].")
    try:
        from dynnav.planners.grid_map import GridMap
        from dynnav.commitment_hazard import CommitmentClosure, CommitmentHazardModel
        from dynnav.planners.commitment_aware_astar import (
            CommitmentAwareAStarConfig, CommitmentPlannerMode, commitment_aware_astar,
        )
        import dynnav
    except ImportError as exc:
        raise RuntimeError("Install the private DynNav checkout in this Python environment first.") from exc

    grid = GridMap.from_obstacles(WIDTH, HEIGHT, obstacles=WALLS)
    hazard = CommitmentHazardModel((CommitmentClosure(TRIGGER, BRIDGE, probability),))
    report = {
        "evidence_type": "synthetic_grid_planner_evaluation",
        "implementation": "installed DynNav Python package",
        "package_version": getattr(dynnav, "__version__", "unknown"),
        "scenario": {"width": WIDTH, "height": HEIGHT, "start": START, "goal": GOAL,
                     "walls": sorted(WALLS), "bridge": BRIDGE, "trigger": TRIGGER,
                     "cell_m": CELL_M, "closure_probability": probability,
                     "recoverability_weight": weight},
        "results": {},
    }
    for label, mode in (("shortest", CommitmentPlannerMode.SHORTEST),
                        ("history_aware", CommitmentPlannerMode.HISTORY_AWARE)):
        result = commitment_aware_astar(
            grid, START, GOAL, safe_cells={START}, hazard_model=hazard, mode=mode,
            config=CommitmentAwareAStarConfig(recoverability_weight=weight),
        )
        if not result.success:
            raise RuntimeError(f"Planner did not find a path: {label}")
        path = list(result.path)
        if path[0] != START or path[-1] != GOAL or any(c in WALLS for c in path):
            raise RuntimeError("Invalid planner output")
        if any(abs(a[0]-b[0])+abs(a[1]-b[1]) != 1 for a,b in zip(path,path[1:])):
            raise RuntimeError("Non-adjacent path transition")
        report["results"][label] = {
            "path": path, "geometric_length": result.geometric_length,
            "nodes_expanded": result.nodes_expanded, "planning_time_ms": result.planning_time_ms,
            "final_return_probability": result.final_return_probability,
            "minimum_return_probability": result.minimum_return_probability,
            "activated_closure_count": result.activated_closure_count,
        }
    return report


def check_reference(report):
    """Regression contract for this specific synthetic scenario, not general safety."""
    a, b = (report["results"][k] for k in ("shortest", "history_aware"))
    assert a["geometric_length"] == 5
    assert b["geometric_length"] == 7
    assert a["activated_closure_count"] == 1
    assert b["activated_closure_count"] == 0
    assert math.isclose(a["final_return_probability"], 0.2, abs_tol=1e-9)
    assert math.isclose(b["final_return_probability"], 1.0, abs_tol=1e-9)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--probability", type=float, default=0.8)
    parser.add_argument("--weight", type=float, default=4.0)
    parser.add_argument("--check", action="store_true", help="Check reference case at p=.8 and weight=4")
    parser.add_argument("--output", type=Path, default=Path("dynnav-report.json"))
    args = parser.parse_args()
    if args.check and (args.probability != 0.8 or args.weight != 4.0):
        parser.error("--check requires default probability and weight")
    report = compare(args.probability, args.weight)
    if args.check:
        check_reference(report)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    print(json.dumps(report, indent=2, allow_nan=False))
    if args.check:
        print("PASS: reference-case regression")


if __name__ == "__main__":
    main()
