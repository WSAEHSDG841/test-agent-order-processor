"""Optional OpenAI-compatible LLM planner.

If OPENAI_API_KEY / TEST_AGENT_API_KEY is unavailable, callers should use LocalPlanner.
"""

from __future__ import annotations

import json
import os
from typing import Any

from agent.case_catalog import CANDIDATES
from agent.planner_local import PlanAction


SYSTEM_PROMPT = """你是一个软件测试 Agent 的规划器。你必须通过工具闭环完成测试：
获取上下文 → 选择/生成测试 → 执行 → 读取覆盖率与失败 → 调整 → 报告。

可用工具：
1) analyze_sut_structure
2) write_and_run  — 基于候选用例库增量写入并执行 pytest
3) finalize — 结束并产出报告

约束：
- 每次只输出一个 JSON 对象：{"thought": "...", "tool": "...", "args": {...}}
- 优先覆盖缺失行；覆盖率达标后使用 mode=spec 的缺陷预言用例
- 不要编造不存在的 case_id；只能从候选列表中选择
"""


class LLMPlanner:
    def __init__(self, model: str | None = None):
        self.model = model or os.getenv("TEST_AGENT_MODEL", "gpt-4o-mini")
        self.selected_ids: list[str] = []
        self.client = None
        api_key = os.getenv("TEST_AGENT_API_KEY") or os.getenv("OPENAI_API_KEY")
        base_url = os.getenv("TEST_AGENT_BASE_URL") or os.getenv("OPENAI_BASE_URL")
        if not api_key:
            raise RuntimeError(
                "LLM planner requires TEST_AGENT_API_KEY or OPENAI_API_KEY. "
                "Use --planner local instead."
            )
        from openai import OpenAI

        kwargs = {"api_key": api_key}
        if base_url:
            kwargs["base_url"] = base_url
        self.client = OpenAI(**kwargs)

    def selected_cases(self):
        by_id = {c.case_id: c for c in CANDIDATES}
        return [by_id[i] for i in self.selected_ids if i in by_id]

    def decide(self, observation: dict[str, Any]) -> PlanAction:
        catalog = [
            {
                "case_id": c.case_id,
                "purpose": c.purpose,
                "covers_lines": list(c.covers_lines),
                "mode": c.mode,
                "related_bug": c.related_bug,
            }
            for c in CANDIDATES
        ]
        user = {
            "observation": {
                k: v
                for k, v in observation.items()
                if k not in {"stdout", "stderr", "source"}
            },
            "already_selected": self.selected_ids,
            "candidate_catalog": catalog,
        }
        resp = self.client.chat.completions.create(
            model=self.model,
            temperature=0.2,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": json.dumps(user, ensure_ascii=False)},
            ],
            response_format={"type": "json_object"},
        )
        content = resp.choices[0].message.content or "{}"
        data = json.loads(content)
        tool = data.get("tool", "finalize")
        args = data.get("args") or {}
        thought = data.get("thought", "")
        if tool == "write_and_run":
            added = args.get("added") or args.get("case_id")
            if added and added not in self.selected_ids:
                self.selected_ids.append(added)
            elif not self.selected_ids:
                # fallback first candidate
                self.selected_ids.append(CANDIDATES[0].case_id)
        return PlanAction(thought=thought, tool=tool, args=args)
