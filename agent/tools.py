"""Tool layer used by the testing agent.

Each tool returns a structured dict so the planner can reason over
observations without parsing free-form shell text by hand.
"""

from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
import textwrap
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SUT_DIR = ROOT / "sut"
DEFAULT_TEST_PATH = ROOT / "generated" / "test_agent_generated.py"


@dataclass
class CoverageSummary:
    statements: int
    missed: int
    cover_pct: float
    missing_lines: list[int]
    raw: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class TestRunResult:
    returncode: int
    passed: int
    failed: int
    errors: int
    collected: int
    coverage: CoverageSummary | None
    failing_cases: list[dict[str, str]]
    stdout: str
    stderr: str

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        if self.coverage is not None:
            data["coverage"] = self.coverage.to_dict()
        return data


def read_sut_source(path: Path | None = None) -> dict[str, Any]:
    target = path or (SUT_DIR / "order_processor.py")
    source = target.read_text(encoding="utf-8")
    return {
        "path": str(target),
        "source": source,
        "line_count": len(source.splitlines()),
    }


def analyze_sut_structure(path: Path | None = None) -> dict[str, Any]:
    """Extract functions, branches and module comments from the SUT."""
    target = path or (SUT_DIR / "order_processor.py")
    source = target.read_text(encoding="utf-8")
    tree = ast.parse(source)
    functions: list[dict[str, Any]] = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            functions.append(
                {
                    "name": node.name,
                    "lineno": node.lineno,
                    "end_lineno": getattr(node, "end_lineno", node.lineno),
                    "args": [a.arg for a in node.args.args],
                    "docstring": ast.get_docstring(node) or "",
                }
            )

    modules = []
    for match in re.finditer(r"# 模块\s*(\d+):\s*(.+)", source):
        modules.append({"id": int(match.group(1)), "title": match.group(2).strip()})

    branch_keywords = []
    for i, line in enumerate(source.splitlines(), start=1):
        stripped = line.strip()
        if stripped.startswith("if ") or stripped.startswith("elif ") or stripped.startswith("for "):
            branch_keywords.append({"lineno": i, "code": stripped})

    return {
        "path": str(target),
        "functions": functions,
        "modules": modules,
        "branches": branch_keywords,
        "constants": {
            "PRODUCT_DATABASE": ["P001", "P002", "P003"],
            "COUPON_DATABASE": ["SAVE10", "HALFPRICE"],
        },
    }


def _parse_coverage(stdout: str) -> CoverageSummary | None:
    # Example:
    # order_processor.py      50     12    76%   47, 49, 53, 71, 75-76, 79-80, 87, 104, 112, 116
    pattern = re.compile(
        r"order_processor\.py\s+(\d+)\s+(\d+)\s+(\d+)%\s*(.*)$",
        re.MULTILINE,
    )
    match = pattern.search(stdout)
    if not match:
        # TOTAL line fallback
        total = re.search(r"TOTAL\s+(\d+)\s+(\d+)\s+(\d+)%", stdout)
        if not total:
            return None
        return CoverageSummary(
            statements=int(total.group(1)),
            missed=int(total.group(2)),
            cover_pct=float(total.group(3)),
            missing_lines=[],
            raw=stdout,
        )

    missing_raw = match.group(4).strip()
    missing_lines: list[int] = []
    if missing_raw:
        for part in missing_raw.split(","):
            part = part.strip()
            if not part:
                continue
            if "-" in part:
                a, b = part.split("-", 1)
                missing_lines.extend(range(int(a), int(b) + 1))
            else:
                missing_lines.append(int(part))

    return CoverageSummary(
        statements=int(match.group(1)),
        missed=int(match.group(2)),
        cover_pct=float(match.group(3)),
        missing_lines=missing_lines,
        raw=match.group(0),
    )


def _parse_pytest_counts(stdout: str) -> tuple[int, int, int, int]:
    """Return collected, passed, failed, errors."""
    collected = 0
    m = re.search(r"collected\s+(\d+)\s+item", stdout)
    if m:
        collected = int(m.group(1))

    passed = failed = errors = 0
    # More robust summary line near the end
    for line in reversed(stdout.splitlines()):
        if "passed" in line or "failed" in line or "error" in line:
            if re.search(r"\d+\s+(passed|failed|error)", line):
                pm = re.search(r"(\d+)\s+passed", line)
                fm = re.search(r"(\d+)\s+failed", line)
                em = re.search(r"(\d+)\s+error", line)
                passed = int(pm.group(1)) if pm else 0
                failed = int(fm.group(1)) if fm else 0
                errors = int(em.group(1)) if em else 0
                break
    if collected == 0:
        collected = passed + failed + errors
    return collected, passed, failed, errors


def _parse_failing_cases(stdout: str) -> list[dict[str, str]]:
    cases: list[dict[str, str]] = []
    for match in re.finditer(
        r"FAILED.*?\[(.*?)\]|Test case '([^']+)' failed:\s*(.*)",
        stdout,
    ):
        case_id = match.group(1) or match.group(2) or "unknown"
        reason = match.group(3) or "assertion failed"
        # parametrize ids often look like: Bug1_...-order_details11-expected_result11
        short = case_id.split("-")[0]
        cases.append({"case_id": short, "detail": reason[:300]})
    # deduplicate
    seen = set()
    uniq = []
    for c in cases:
        if c["case_id"] in seen:
            continue
        seen.add(c["case_id"])
        uniq.append(c)
    return uniq


def run_pytest(
    test_path: Path,
    sut_dir: Path | None = None,
    coverage: bool = True,
) -> TestRunResult:
    sut_dir = sut_dir or SUT_DIR
    cmd = [
        sys.executable,
        "-m",
        "pytest",
        str(test_path),
        "-q",
        "--tb=short",
    ]
    if coverage:
        cmd.extend(
            [
                "--cov=order_processor",
                "--cov-report=term-missing",
            ]
        )

    proc = subprocess.run(
        cmd,
        cwd=str(sut_dir),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    out = (proc.stdout or "") + "\n" + (proc.stderr or "")
    collected, passed, failed, errors = _parse_pytest_counts(out)
    cov = _parse_coverage(out) if coverage else None
    return TestRunResult(
        returncode=proc.returncode,
        passed=passed,
        failed=failed,
        errors=errors,
        collected=collected,
        coverage=cov,
        failing_cases=_parse_failing_cases(out),
        stdout=proc.stdout or "",
        stderr=proc.stderr or "",
    )


def write_test_file(cases_code: str, path: Path | None = None) -> dict[str, Any]:
    """Write a complete pytest file from generated case definitions."""
    path = path or DEFAULT_TEST_PATH
    path.parent.mkdir(parents=True, exist_ok=True)

    header = textwrap.dedent(
        """\
        # Auto-generated by TestAgent. Do not edit manually during experiments.
        import pytest
        import sys
        from pathlib import Path

        ROOT = Path(__file__).resolve().parents[1]
        sys.path.insert(0, str(ROOT / "sut"))
        from order_processor import process_order

        """
    )
    path.write_text(header + cases_code, encoding="utf-8")
    return {"path": str(path), "bytes": path.stat().st_size}


def append_test_cases(existing_path: Path, extra_cases_python: str) -> dict[str, Any]:
    """Append additional tuples into an existing test_cases list."""
    text = existing_path.read_text(encoding="utf-8")
    marker = "]\n\n\n@pytest.mark.parametrize"
    alt_marker = "]\n\n@pytest.mark.parametrize"
    if marker in text:
        text = text.replace(marker, ",\n" + extra_cases_python.rstrip().rstrip(",") + "\n]\n\n\n@pytest.mark.parametrize", 1)
    elif alt_marker in text:
        text = text.replace(alt_marker, ",\n" + extra_cases_python.rstrip().rstrip(",") + "\n]\n\n@pytest.mark.parametrize", 1)
    else:
        raise ValueError("Cannot locate test_cases list terminator in existing file")
    existing_path.write_text(text, encoding="utf-8")
    return {"path": str(existing_path), "bytes": existing_path.stat().st_size}


def save_json(data: Any, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


TOOL_SPECS = {
    "read_sut_source": "读取被测源码",
    "analyze_sut_structure": "分析函数/模块/分支结构",
    "run_pytest": "执行 pytest 并收集覆盖率与失败信息",
    "write_test_file": "写入生成的测试文件",
}
