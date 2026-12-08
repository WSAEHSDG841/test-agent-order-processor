"""CLI entry: python -m agent --planner local"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from agent.loop import TestAgent, build_planner


def main() -> None:
    parser = argparse.ArgumentParser(description="Autonomous software testing agent")
    parser.add_argument(
        "--planner",
        choices=["local", "llm"],
        default="local",
        help="local=structured ReAct planner; llm=OpenAI-compatible planner",
    )
    parser.add_argument("--max-steps", type=int, default=20)
    parser.add_argument("--coverage-target", type=float, default=96.0)
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="Directory for generated tests and traces",
    )
    args = parser.parse_args()

    planner = build_planner(args.planner, coverage_target=args.coverage_target)
    agent = TestAgent(
        planner=planner,
        out_dir=args.out_dir,
        max_steps=args.max_steps,
    )
    summary = agent.run()
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
