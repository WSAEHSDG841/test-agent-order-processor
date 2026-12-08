"""Agent closed loop: observe → plan → act → feedback → terminate."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any

from agent.case_catalog import cases_to_python
from agent.planner_local import LocalPlanner
from agent.tools import (
    ROOT,
    analyze_sut_structure,
    read_sut_source,
    run_pytest,
    save_json,
    write_test_file,
)


@dataclass
class StepLog:
    step: int
    thought: str
    tool: str
    args: dict[str, Any]
    observation: dict[str, Any]
    elapsed_sec: float


class TestAgent:
    def __init__(
        self,
        planner: Any,
        out_dir: Path | None = None,
        max_steps: int = 20,
        test_filename: str = "test_agent_generated.py",
    ):
        self.planner = planner
        self.out_dir = out_dir or (ROOT / "generated")
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self.max_steps = max_steps
        self.test_path = self.out_dir / test_filename
        self.logs: list[StepLog] = []
        self.last_run: dict[str, Any] | None = None
        self.structure: dict[str, Any] | None = None

    def _observe(self, step: int) -> dict[str, Any]:
        obs: dict[str, Any] = {"step": step}
        if self.structure is not None:
            obs["structure"] = {
                "modules": self.structure.get("modules"),
                "functions": [
                    {"name": f["name"], "lineno": f["lineno"]}
                    for f in self.structure.get("functions", [])
                ],
                "branch_count": len(self.structure.get("branches", [])),
            }
        if self.last_run is not None:
            obs.update(
                {
                    "coverage": self.last_run.get("coverage"),
                    "passed": self.last_run.get("passed"),
                    "failed": self.last_run.get("failed"),
                    "collected": self.last_run.get("collected"),
                    "failing_cases": self.last_run.get("failing_cases"),
                    "returncode": self.last_run.get("returncode"),
                }
            )
        obs["selected_ids"] = list(getattr(self.planner, "selected_ids", []))
        return obs

    def _write_and_run(self) -> dict[str, Any]:
        cases = self.planner.selected_cases()
        code = cases_to_python(cases)
        write_info = write_test_file(code, self.test_path)
        result = run_pytest(self.test_path, sut_dir=ROOT / "sut")
        payload = result.to_dict()
        payload["write"] = write_info
        payload["selected_ids"] = list(self.planner.selected_ids)
        # shrink logs
        payload["stdout_tail"] = (payload.pop("stdout") or "")[-4000:]
        payload["stderr_tail"] = (payload.pop("stderr") or "")[-2000:]
        if payload.get("coverage"):
            # coverage already dict
            pass
        self.last_run = payload
        return payload

    def run(self) -> dict[str, Any]:
        started = time.time()
        final_args: dict[str, Any] = {}

        for step in range(self.max_steps):
            obs = self._observe(step)
            t0 = time.time()
            action = self.planner.decide(obs)
            observation: dict[str, Any]

            if action.tool == "analyze_sut_structure":
                self.structure = analyze_sut_structure()
                src = read_sut_source()
                observation = {
                    "structure": self.structure,
                    "line_count": src["line_count"],
                }
            elif action.tool == "write_and_run":
                observation = self._write_and_run()
            elif action.tool == "finalize":
                observation = {"status": "finalized", **(action.args or {})}
                final_args = action.args or {}
                self.logs.append(
                    StepLog(
                        step=step,
                        thought=action.thought,
                        tool=action.tool,
                        args=action.args,
                        observation=observation,
                        elapsed_sec=time.time() - t0,
                    )
                )
                break
            else:
                observation = {"error": f"unknown tool {action.tool}"}

            self.logs.append(
                StepLog(
                    step=step,
                    thought=action.thought,
                    tool=action.tool,
                    args=action.args,
                    observation={
                        k: v
                        for k, v in observation.items()
                        if k not in {"stdout_tail", "stderr_tail"}
                    },
                    elapsed_sec=time.time() - t0,
                )
            )
        else:
            final_args = {"reason": "max_steps_reached"}

        summary = self._build_summary(final_args, time.time() - started)
        save_json(summary, self.out_dir / "agent_run_summary.json")
        save_json(
            [asdict(x) for x in self.logs],
            self.out_dir / "agent_run_trace.json",
        )
        self._write_markdown_report(summary)
        return summary

    def _build_summary(self, final_args: dict[str, Any], elapsed: float) -> dict[str, Any]:
        cov = (self.last_run or {}).get("coverage") or {}
        failing = (self.last_run or {}).get("failing_cases") or []
        bugs = [
            f.get("case_id")
            for f in failing
            if str(f.get("case_id", "")).startswith("Bug")
        ]
        # Also check selected spec cases that failed
        return {
            "elapsed_sec": round(elapsed, 3),
            "steps": len(self.logs),
            "selected_ids": list(getattr(self.planner, "selected_ids", [])),
            "coverage": cov,
            "passed": (self.last_run or {}).get("passed"),
            "failed": (self.last_run or {}).get("failed"),
            "collected": (self.last_run or {}).get("collected"),
            "bugs_detected": bugs,
            "bug_detect_count": len(set(bugs)),
            "final": final_args,
            "test_path": str(self.test_path),
            "planner": type(self.planner).__name__,
        }

    def _write_markdown_report(self, summary: dict[str, Any]) -> None:
        lines = [
            "# TestAgent Run Report",
            "",
            f"- Planner: `{summary['planner']}`",
            f"- Steps: {summary['steps']}",
            f"- Elapsed: {summary['elapsed_sec']}s",
            f"- Coverage: {summary.get('coverage')}",
            f"- Collected/Passed/Failed: {summary.get('collected')}/"
            f"{summary.get('passed')}/{summary.get('failed')}",
            f"- Bugs detected: {summary.get('bugs_detected')}",
            "",
            "## Trace",
            "",
        ]
        for log in self.logs:
            lines.append(f"### Step {log.step}: `{log.tool}`")
            lines.append(f"- Thought: {log.thought}")
            lines.append(f"- Args: `{json.dumps(log.args, ensure_ascii=False)}`")
            slim = {
                k: log.observation.get(k)
                for k in (
                    "cover_pct",
                    "coverage",
                    "passed",
                    "failed",
                    "failing_cases",
                    "selected_ids",
                    "status",
                    "bugs_triggered",
                )
                if k in log.observation
            }
            lines.append(f"- Observation: `{json.dumps(slim, ensure_ascii=False)}`")
            lines.append("")
        (self.out_dir / "agent_run_report.md").write_text(
            "\n".join(lines), encoding="utf-8"
        )


def build_planner(kind: str = "local", coverage_target: float = 96.0):
    if kind == "llm":
        from agent.planner_llm import LLMPlanner

        return LLMPlanner()
    return LocalPlanner(coverage_target=coverage_target)
