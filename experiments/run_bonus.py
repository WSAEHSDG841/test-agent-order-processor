"""Run ablation, effectiveness (mutation), and before/after improvement studies."""

from __future__ import annotations

import ast
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from agent.loop import TestAgent  # noqa: E402
from agent.planner_local import LocalPlanner  # noqa: E402
from agent.planner_oneshot import OneShotPlanner  # noqa: E402
from agent.planner_v0_flawed import FlawedEarlyExitPlanner  # noqa: E402
from agent.tools import run_pytest, save_json  # noqa: E402

OUT = ROOT / "experiments" / "results" / "bonus"
SUT = ROOT / "sut" / "order_processor.py"


def _run_agent(name: str, planner, out_name: str) -> dict:
    out = OUT / out_name
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    agent = TestAgent(planner=planner, out_dir=out, max_steps=20, test_filename="test_gen.py")
    summary = agent.run()
    # re-eval for consistent metrics
    ev = run_pytest(Path(summary["test_path"]), sut_dir=ROOT / "sut")
    row = {
        "name": name,
        "elapsed_sec": round(time.time() - t0, 3),
        "steps": summary.get("steps"),
        "selected_ids": summary.get("selected_ids"),
        "coverage": ev.coverage.to_dict() if ev.coverage else None,
        "passed": ev.passed,
        "failed": ev.failed,
        "collected": ev.collected,
        "bugs_detected": sorted(
            {
                f["case_id"]
                for f in ev.failing_cases
                if str(f.get("case_id", "")).startswith("Bug")
            }
        ),
    }
    row["bug_detect_count"] = len(row["bugs_detected"])
    save_json(row, OUT / f"{out_name}.json")
    return row


def ablation() -> dict:
    """Factor: iterative feedback vs single-shot generation."""
    print("[ABLATION] oneshot vs iterative")
    oneshot = _run_agent("Ablation_oneshot", OneShotPlanner(k=5), "ablation_oneshot")
    iterative = _run_agent(
        "Ablation_iterative", LocalPlanner(coverage_target=96.0), "ablation_iterative"
    )
    result = {
        "factor": "single-shot generation vs iterative feedback-driven repair",
        "oneshot": oneshot,
        "iterative": iterative,
        "delta_cover": (iterative.get("coverage") or {}).get("cover_pct", 0)
        - (oneshot.get("coverage") or {}).get("cover_pct", 0),
        "delta_bugs": iterative["bug_detect_count"] - oneshot["bug_detect_count"],
    }
    save_json(result, OUT / "ablation.json")
    return result


def improvement() -> dict:
    """Before/after: flawed early-exit planner vs improved LocalPlanner."""
    print("[IMPROVEMENT] v0 flawed vs v1 improved")
    before = _run_agent("V0_flawed_early_exit", FlawedEarlyExitPlanner(96.0), "improve_before")
    after = _run_agent("V1_improved", LocalPlanner(coverage_target=96.0), "improve_after")
    result = {
        "deficiency": "V0 exits coverage phase when cover>=target even if reachable missing lines remain",
        "fix": "Only leave cover when no behavior candidate still intersects missing lines",
        "before": before,
        "after": after,
        "delta_cover": (after.get("coverage") or {}).get("cover_pct", 0)
        - (before.get("coverage") or {}).get("cover_pct", 0),
    }
    save_json(result, OUT / "improvement.json")
    return result


def _mutate_source(src: str, kind: str) -> str:
    if kind == "member_discount_off":
        return src.replace(
            "if is_member and subtotal > 100.0 and is_weekday:\n        discount_amount = 5.00",
            "if is_member and subtotal > 100.0 and is_weekday:\n        discount_amount = discount_amount  # mutant: no member discount",
        )
    if kind == "shipping_threshold":
        return src.replace(
            "if total_after_discount >= 200.0 or city in [\"Guangzhou\", \"Shenzhen\"]:",
            "if total_after_discount >= 9999.0 or city in [\"Guangzhou\", \"Shenzhen\"]:",
        )
    if kind == "stock_check_off":
        return src.replace(
            "if product[\"stock\"] < quantity:",
            "if False and product[\"stock\"] < quantity:",
        )
    if kind == "empty_items_bypass":
        return src.replace(
            "if not isinstance(items, list) or not items:",
            "if not isinstance(items, list):",
        )
    raise ValueError(kind)


def mutation_testing(agent_test: Path) -> dict:
    """Kill mutants with the Agent-generated suite (effectiveness validation)."""
    print("[MUTATION] running simple mutation testing")
    original = SUT.read_text(encoding="utf-8")
    mutants = [
        "member_discount_off",
        "shipping_threshold",
        "stock_check_off",
        "empty_items_bypass",
    ]
    # Also evaluate baseline suites
    suites = {
        "Agent_suite": agent_test,
        "B1_initial": ROOT / "baselines" / "test_baseline_initial.py",
        "B2_manual": ROOT / "baselines" / "test_baseline_manual_whitebox.py",
        "B3_oneshot_like": ROOT / "baselines" / "test_baseline_nofeedback.py",
    }
    report = {"mutants": mutants, "suites": {}}

    for suite_name, suite_path in suites.items():
        killed = []
        survived = []
        for kind in mutants:
            mutated = _mutate_source(original, kind)
            SUT.write_text(mutated, encoding="utf-8")
            try:
                # For agent suite that includes Bug* oracles, failures may happen on original too.
                # Effectiveness: a mutant is killed if the suite's returncode differs from
                # running against original OR if more failures appear. Simpler: compare
                # whether pytest fails on mutant when using behavior-only assertion suites,
                # and for agent suite strip isn't needed if we check "failed increased or
                # previously passing cases now fail".
                # Practical approach: run and see if ANY test failed.
                result = run_pytest(suite_path, sut_dir=ROOT / "sut")
                # Restore and get baseline failures on original for this suite once outside?
                if result.failed > 0 or result.errors > 0 or result.returncode != 0:
                    killed.append(kind)
                else:
                    survived.append(kind)
            finally:
                SUT.write_text(original, encoding="utf-8")

        # Recompute against original to know inherent failing tests (Bug oracles)
        base = run_pytest(suite_path, sut_dir=ROOT / "sut")
        inherent_fail = base.failed
        # Refine: mutant killed only if failures > inherent_fail OR (inherent_fail==0 and failed>0)
        killed2, survived2 = [], []
        for kind in mutants:
            mutated = _mutate_source(original, kind)
            SUT.write_text(mutated, encoding="utf-8")
            try:
                result = run_pytest(suite_path, sut_dir=ROOT / "sut")
                if result.failed > inherent_fail or result.errors > 0:
                    killed2.append(kind)
                elif inherent_fail == 0 and result.returncode != 0:
                    killed2.append(kind)
                else:
                    # If suite already fails on Bug oracles, still count kill when failed increases
                    if result.failed > inherent_fail:
                        killed2.append(kind)
                    else:
                        survived2.append(kind)
            finally:
                SUT.write_text(original, encoding="utf-8")

        score = len(killed2) / len(mutants) if mutants else 0.0
        report["suites"][suite_name] = {
            "inherent_failures_on_original": inherent_fail,
            "killed": killed2,
            "survived": survived2,
            "mutation_score": round(score, 3),
        }

    SUT.write_text(original, encoding="utf-8")
    save_json(report, OUT / "mutation.json")
    return report


def implanted_bug_check() -> dict:
    """Summarize known implanted bug detection from agent suite."""
    agent_test = ROOT / "experiments" / "results" / "agent_local_run" / "test_agent_generated.py"
    if not agent_test.exists():
        agent_test = OUT / "ablation_iterative" / "test_gen.py"
    result = run_pytest(agent_test, sut_dir=ROOT / "sut")
    bugs = sorted(
        {f["case_id"] for f in result.failing_cases if str(f.get("case_id", "")).startswith("Bug")}
    )
    data = {
        "known_bugs": [
            {
                "id": "Bug1",
                "desc": "百分比券要求 len(items)>1，单商品不生效",
                "detected": "Bug1_Percent_Coupon_Single_Item" in bugs,
            },
            {
                "id": "Bug2",
                "desc": "会员折扣赋值覆盖优惠券折扣",
                "detected": "Bug2_Member_Overwrites_Coupon" in bugs,
            },
        ],
        "detected_ids": bugs,
        "detect_rate": len(bugs) / 2,
    }
    save_json(data, OUT / "implanted_bugs.json")
    return data


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    abl = ablation()
    imp = improvement()
    agent_test = OUT / "ablation_iterative" / "test_gen.py"
    mut = mutation_testing(agent_test)
    bugs = implanted_bug_check()

    summary = {
        "ablation": {
            "oneshot_cover": (abl["oneshot"].get("coverage") or {}).get("cover_pct"),
            "iterative_cover": (abl["iterative"].get("coverage") or {}).get("cover_pct"),
            "oneshot_bugs": abl["oneshot"]["bug_detect_count"],
            "iterative_bugs": abl["iterative"]["bug_detect_count"],
        },
        "improvement": {
            "before_cover": (imp["before"].get("coverage") or {}).get("cover_pct"),
            "after_cover": (imp["after"].get("coverage") or {}).get("cover_pct"),
            "delta_cover": imp["delta_cover"],
        },
        "mutation_scores": {k: v["mutation_score"] for k, v in mut["suites"].items()},
        "implanted_bug_detect_rate": bugs["detect_rate"],
    }
    save_json(summary, OUT / "bonus_summary.json")

    md = [
        "# Bonus Experiments Summary",
        "",
        "## Ablation (oneshot vs iterative)",
        f"- Oneshot cover: {summary['ablation']['oneshot_cover']}% / bugs: {summary['ablation']['oneshot_bugs']}",
        f"- Iterative cover: {summary['ablation']['iterative_cover']}% / bugs: {summary['ablation']['iterative_bugs']}",
        "",
        "## Improvement (V0 early-exit vs V1)",
        f"- Before: {summary['improvement']['before_cover']}%",
        f"- After: {summary['improvement']['after_cover']}%",
        f"- Delta: {summary['improvement']['delta_cover']} points",
        "",
        "## Mutation scores",
    ]
    for k, v in summary["mutation_scores"].items():
        md.append(f"- {k}: {v}")
    md += ["", f"## Implanted bug detect rate: {summary['implanted_bug_detect_rate']}"]
    (OUT / "bonus_summary.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
