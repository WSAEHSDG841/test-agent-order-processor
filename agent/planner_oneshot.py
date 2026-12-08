"""Ablation variant: single-shot selection without iterative coverage feedback."""

from __future__ import annotations

from typing import Any

from agent.case_catalog import CANDIDATES
from agent.planner_local import PlanAction


class OneShotPlanner:
    """Select a fixed batch of cases in one write, then finalize.

    This ablates the 'iterative repair based on execution feedback' factor.
    """

    def __init__(self, k: int = 5):
        self.k = k
        # Prefer diverse behavior cases + no spec (fair coverage-only oneshot)
        behavior = [c for c in CANDIDATES if c.mode == "behavior"]
        self.selected_ids = [c.case_id for c in behavior[:k]]
        self._done_write = False

    def selected_cases(self):
        by_id = {c.case_id: c for c in CANDIDATES}
        return [by_id[i] for i in self.selected_ids if i in by_id]

    def decide(self, observation: dict[str, Any]) -> PlanAction:
        step = observation.get("step", 0)
        if step == 0:
            return PlanAction(
                thought="消融对照：仅分析上下文，不根据后续覆盖率迭代。",
                tool="analyze_sut_structure",
                args={},
            )
        if not self._done_write:
            self._done_write = True
            return PlanAction(
                thought=f"一次性写入前 {self.k} 条 behavior 用例（无执行反馈迭代）。",
                tool="write_and_run",
                args={"mode": "oneshot", "k": self.k},
            )
        cov = observation.get("coverage") or {}
        return PlanAction(
            thought="单次生成已完成，直接终止（消融：关闭迭代修复）。",
            tool="finalize",
            args={
                "cover_pct": cov.get("cover_pct"),
                "missing_lines": cov.get("missing_lines"),
                "mode": "oneshot",
            },
        )
