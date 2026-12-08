"""Run baselines + TestAgent and produce comparable metrics."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from agent.loop import TestAgent, build_planner  # noqa: E402
from agent.tools import run_pytest, save_json  # noqa: E402

RESULTS = ROOT / "experiments" / "results"


def eval_suite(name: str, test_path: Path) -> dict:
    t0 = time.time()
    result = run_pytest(test_path, sut_dir=ROOT / "sut")
    data = result.to_dict()
    data["name"] = name
    data["elapsed_sec"] = round(time.time() - t0, 3)
    data["test_path"] = str(test_path)
    # drop bulky streams
    data["stdout_tail"] = (data.pop("stdout") or "")[-2000:]
    data["stderr_tail"] = (data.pop("stderr") or "")[-1000:]
    bugs = [
        f.get("case_id")
        for f in data.get("failing_cases") or []
        if str(f.get("case_id", "")).startswith("Bug")
    ]
    data["bugs_detected"] = sorted(set(bugs))
    data["bug_detect_count"] = len(data["bugs_detected"])
    return data


def main() -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    rows = []

    baselines = [
        ("B1_initial", ROOT / "baselines" / "test_baseline_initial.py"),
        ("B2_manual_whitebox", ROOT / "baselines" / "test_baseline_manual_whitebox.py"),
        ("B3_nofeedback", ROOT / "baselines" / "test_baseline_nofeedback.py"),
    ]
    for name, path in baselines:
        print(f"[RUN] {name}")
        row = eval_suite(name, path)
        rows.append(row)
        save_json(row, RESULTS / f"{name}.json")

    print("[RUN] Agent_local")
    agent_out = RESULTS / "agent_local_run"
    agent_out.mkdir(parents=True, exist_ok=True)
    agent = TestAgent(
        planner=build_planner("local", coverage_target=96.0),
        out_dir=agent_out,
        max_steps=20,
        test_filename="test_agent_generated.py",
    )
    summary = agent.run()
    agent_row = {
        "name": "Agent_local",
        "elapsed_sec": summary["elapsed_sec"],
        "steps": summary["steps"],
        "coverage": summary.get("coverage"),
        "passed": summary.get("passed"),
        "failed": summary.get("failed"),
        "collected": summary.get("collected"),
        "bugs_detected": summary.get("bugs_detected"),
        "bug_detect_count": summary.get("bug_detect_count"),
        "selected_ids": summary.get("selected_ids"),
        "test_path": summary.get("test_path"),
        "returncode": 0 if not summary.get("failed") else 1,
    }
    # Re-evaluate final generated suite for consistent metric extraction
    final_eval = eval_suite("Agent_local_final_suite", Path(summary["test_path"]))
    agent_row["coverage"] = final_eval.get("coverage")
    agent_row["passed"] = final_eval.get("passed")
    agent_row["failed"] = final_eval.get("failed")
    agent_row["collected"] = final_eval.get("collected")
    agent_row["bugs_detected"] = final_eval.get("bugs_detected")
    agent_row["bug_detect_count"] = final_eval.get("bug_detect_count")
    agent_row["returncode"] = final_eval.get("returncode")
    rows.append(agent_row)
    save_json(agent_row, RESULTS / "Agent_local.json")
    save_json(summary, RESULTS / "Agent_local_summary.json")

    # Comparison table
    table = []
    for r in rows:
        cov = r.get("coverage") or {}
        table.append(
            {
                "name": r["name"],
                "cases": r.get("collected"),
                "passed": r.get("passed"),
                "failed": r.get("failed"),
                "line_cover_pct": cov.get("cover_pct"),
                "missed_stmts": cov.get("missed"),
                "missing_lines": cov.get("missing_lines"),
                "bugs_detected": r.get("bugs_detected"),
                "bug_detect_count": r.get("bug_detect_count"),
                "elapsed_sec": r.get("elapsed_sec"),
                "steps": r.get("steps"),
            }
        )

    save_json({"comparison": table, "rows": rows}, RESULTS / "comparison.json")

    # Markdown table
    md = [
        "# Experiment Comparison",
        "",
        "| Method | Cases | Pass | Fail | Line Cover | Bugs | Time(s) | Steps |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for t in table:
        md.append(
            f"| {t['name']} | {t['cases']} | {t['passed']} | {t['failed']} | "
            f"{t['line_cover_pct']}% | {t['bug_detect_count']} | {t['elapsed_sec']} | "
            f"{t.get('steps', '-')} |"
        )
    (RESULTS / "comparison.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))

    # Chart
    try:
        import matplotlib.pyplot as plt
        from matplotlib import font_manager

        available = {f.name for f in font_manager.fontManager.ttflist}
        for name in ("Microsoft YaHei", "SimHei", "SimSun"):
            if name in available:
                plt.rcParams["font.sans-serif"] = [name]
                plt.rcParams["axes.unicode_minus"] = False
                break

        names = [t["name"] for t in table]
        covers = [t["line_cover_pct"] or 0 for t in table]
        bugs = [t["bug_detect_count"] or 0 for t in table]

        fig, ax1 = plt.subplots(figsize=(8, 4.2))
        x = range(len(names))
        ax1.bar(x, covers, color="#3B6D9C", label="行覆盖率 %")
        ax1.set_ylabel("行覆盖率 (%)")
        ax1.set_ylim(0, 105)
        ax1.set_xticks(list(x))
        ax1.set_xticklabels(names, rotation=15, ha="right")
        ax2 = ax1.twinx()
        ax2.plot(list(x), bugs, color="#C44E52", marker="o", linewidth=2, label="检出缺陷数")
        ax2.set_ylabel("检出缺陷数")
        ax2.set_ylim(-0.2, 3)
        ax1.set_title("基线 vs TestAgent（order_processor）")
        fig.tight_layout()
        fig.savefig(RESULTS / "comparison_chart.png", dpi=160)
        plt.close(fig)
        print(f"Chart saved: {RESULTS / 'comparison_chart.png'}")
    except Exception as exc:  # noqa: BLE001
        print(f"Chart skipped: {exc}")


if __name__ == "__main__":
    main()
