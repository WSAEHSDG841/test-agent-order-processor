"""Local structured planner (ReAct-style) without external LLM dependency.

Decision policy:
1. Prefer candidates that cover currently missing lines.
2. Avoid re-selecting already chosen cases.
3. After coverage saturates, switch to spec-oracle cases for bug hunting.
4. Stop when coverage target met and bug-hunt phase finished, or no gain.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from agent.case_catalog import CANDIDATES, CandidateCase


@dataclass
class PlanAction:
    thought: str
    tool: str
    args: dict[str, Any]


class LocalPlanner:
    def __init__(self, coverage_target: float = 96.0, max_no_improve: int = 2):
        self.coverage_target = coverage_target
        self.max_no_improve = max_no_improve
        self.selected_ids: list[str] = []
        self.phase = "bootstrap"  # bootstrap | cover | bug_hunt | report
        self.no_improve_rounds = 0
        self.last_cover = -1.0
        self.history: list[dict[str, Any]] = []

    def selected_cases(self) -> list[CandidateCase]:
        by_id = {c.case_id: c for c in CANDIDATES}
        return [by_id[i] for i in self.selected_ids if i in by_id]

    def _score(self, case: CandidateCase, missing: set[int]) -> float:
        if case.case_id in self.selected_ids:
            return -1.0
        if self.phase == "bug_hunt":
            return 100.0 if case.mode == "spec" else -1.0
        if case.mode == "spec":
            return -0.5  # defer bug oracles until coverage phase ends
        hit = len(set(case.covers_lines) & missing)
        return float(hit) + 0.1 * len(case.covers_lines)

    def decide(self, observation: dict[str, Any]) -> PlanAction:
        step = observation.get("step", 0)
        if step == 0:
            return PlanAction(
                thought="第0步：先读取并分析被测项目结构，建立上下文。",
                tool="analyze_sut_structure",
                args={},
            )

        if step == 1 and not self.selected_ids:
            # bootstrap with a strong success path
            bootstrap = next(c for c in CANDIDATES if c.case_id.startswith("Init_"))
            self.selected_ids.append(bootstrap.case_id)
            self.phase = "cover"
            return PlanAction(
                thought="选择初始成功路径用例，写入测试文件并执行，获取覆盖率基线反馈。",
                tool="write_and_run",
                args={"reason": "bootstrap"},
            )

        cov = observation.get("coverage") or {}
        cover_pct = float(cov.get("cover_pct", 0.0))
        missing = set(cov.get("missing_lines") or [])
        failing = observation.get("failing_cases") or []

        if cover_pct > self.last_cover + 1e-6:
            self.no_improve_rounds = 0
            self.last_cover = cover_pct
        else:
            self.no_improve_rounds += 1

        # Record
        self.history.append(
            {
                "step": step,
                "phase": self.phase,
                "cover_pct": cover_pct,
                "missing": sorted(missing),
                "selected": list(self.selected_ids),
                "failing": failing,
            }
        )

        # Remaining behavior cases that can still hit missing lines
        remaining_cover = [
            c
            for c in CANDIDATES
            if c.mode == "behavior"
            and c.case_id not in self.selected_ids
            and (set(c.covers_lines) & missing)
        ]

        # Phase transition: only leave cover when no reachable gap-filling case remains,
        # or repeated rounds bring no improvement (e.g., dead code like line 116).
        if self.phase == "cover" and (
            (cover_pct >= self.coverage_target and not remaining_cover)
            or (not remaining_cover)
            or (self.no_improve_rounds >= self.max_no_improve and not remaining_cover)
        ):
            remaining_bugs = [
                c for c in CANDIDATES if c.mode == "spec" and c.case_id not in self.selected_ids
            ]
            if remaining_bugs:
                self.phase = "bug_hunt"
                self.no_improve_rounds = 0
            else:
                self.phase = "report"

        if self.phase == "bug_hunt":
            remaining_bugs = [
                c for c in CANDIDATES if c.mode == "spec" and c.case_id not in self.selected_ids
            ]
            if not remaining_bugs:
                self.phase = "report"
            else:
                # If we already ran bug cases and have failures, that is success for bug hunt
                bug_failures = [f for f in failing if str(f.get("case_id", "")).startswith("Bug")]
                if bug_failures and all(
                    b.case_id in self.selected_ids for b in CANDIDATES if b.mode == "spec"
                ):
                    self.phase = "report"

        if self.phase == "report":
            return PlanAction(
                thought="覆盖率与缺陷探测阶段完成，生成实验报告并终止。",
                tool="finalize",
                args={
                    "cover_pct": cover_pct,
                    "missing_lines": sorted(missing),
                    "bugs_triggered": [
                        f.get("case_id") for f in failing if str(f.get("case_id", "")).startswith("Bug")
                    ],
                },
            )

        # Choose next candidate
        ranked = sorted(
            CANDIDATES,
            key=lambda c: self._score(c, missing),
            reverse=True,
        )
        best = ranked[0] if ranked else None
        if best is None or self._score(best, missing) < 0:
            self.phase = "report"
            return PlanAction(
                thought="没有更多可提升覆盖或探测缺陷的候选用例，进入收尾。",
                tool="finalize",
                args={"cover_pct": cover_pct, "missing_lines": sorted(missing)},
            )

        self.selected_ids.append(best.case_id)
        return PlanAction(
            thought=(
                f"阶段={self.phase}；当前覆盖率={cover_pct:.1f}%；缺失行={sorted(missing)}；"
                f"选择用例 {best.case_id}（{best.purpose}）以闭环反馈。"
            ),
            tool="write_and_run",
            args={"added": best.case_id, "purpose": best.purpose},
        )
