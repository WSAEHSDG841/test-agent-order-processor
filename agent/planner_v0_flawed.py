"""Pre-improvement planner that exits coverage phase too early.

Known deficiency: when cover_pct >= target, it switches to bug_hunt even if
reachable missing lines remain. Used for before/after improvement comparison.
"""

from __future__ import annotations

from typing import Any

from agent.case_catalog import CANDIDATES, CandidateCase
from agent.planner_local import PlanAction


class FlawedEarlyExitPlanner:
    def __init__(self, coverage_target: float = 96.0):
        self.coverage_target = coverage_target
        self.selected_ids: list[str] = []
        self.phase = "bootstrap"
        self.last_cover = -1.0

    def selected_cases(self) -> list[CandidateCase]:
        by_id = {c.case_id: c for c in CANDIDATES}
        return [by_id[i] for i in self.selected_ids if i in by_id]

    def _score(self, case: CandidateCase, missing: set[int]) -> float:
        if case.case_id in self.selected_ids:
            return -1.0
        if self.phase == "bug_hunt":
            return 100.0 if case.mode == "spec" else -1.0
        if case.mode == "spec":
            return -0.5
        return float(len(set(case.covers_lines) & missing)) + 0.1 * len(case.covers_lines)

    def decide(self, observation: dict[str, Any]) -> PlanAction:
        step = observation.get("step", 0)
        if step == 0:
            return PlanAction(thought="V0：分析 SUT。", tool="analyze_sut_structure", args={})
        if step == 1 and not self.selected_ids:
            bootstrap = next(c for c in CANDIDATES if c.case_id.startswith("Init_"))
            self.selected_ids.append(bootstrap.case_id)
            self.phase = "cover"
            return PlanAction(thought="V0：bootstrap。", tool="write_and_run", args={})

        cov = observation.get("coverage") or {}
        cover_pct = float(cov.get("cover_pct", 0.0))
        missing = set(cov.get("missing_lines") or [])
        failing = observation.get("failing_cases") or []
        self.last_cover = cover_pct

        # DEFICIENCY: exit cover as soon as target is met, ignore remaining_cover
        if self.phase == "cover" and cover_pct >= self.coverage_target:
            self.phase = "bug_hunt"

        if self.phase == "bug_hunt":
            remaining_bugs = [
                c for c in CANDIDATES if c.mode == "spec" and c.case_id not in self.selected_ids
            ]
            if not remaining_bugs:
                self.phase = "report"
            elif failing and all(
                b.case_id in self.selected_ids for b in CANDIDATES if b.mode == "spec"
            ):
                self.phase = "report"

        if self.phase == "report":
            return PlanAction(
                thought="V0 结束。",
                tool="finalize",
                args={"cover_pct": cover_pct, "missing_lines": sorted(missing), "version": "v0"},
            )

        ranked = sorted(CANDIDATES, key=lambda c: self._score(c, missing), reverse=True)
        best = ranked[0]
        if self._score(best, missing) < 0:
            return PlanAction(
                thought="V0 无候选。",
                tool="finalize",
                args={"cover_pct": cover_pct, "missing_lines": sorted(missing)},
            )
        self.selected_ids.append(best.case_id)
        return PlanAction(
            thought=f"V0 选择 {best.case_id}",
            tool="write_and_run",
            args={"added": best.case_id},
        )
