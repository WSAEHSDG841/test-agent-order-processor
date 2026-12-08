"""Render <=3 key code screenshots for the report."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent / "screenshots"
OUT.mkdir(parents=True, exist_ok=True)


def setup_font():
    available = {f.name for f in font_manager.fontManager.ttflist}
    for name in ("Cascadia Mono", "Consolas", "Microsoft YaHei", "SimHei"):
        if name in available:
            plt.rcParams["font.family"] = name
            break
    plt.rcParams["axes.unicode_minus"] = False


def render(path: Path, start: int, end: int, title: str, outfile: str):
    lines = path.read_text(encoding="utf-8").splitlines()
    snippet = lines[start - 1 : end]
    numbered = [f"{i:4d}| {line}" for i, line in enumerate(snippet, start=start)]
    text = "\n".join(numbered)
    fig_h = max(2.8, 0.28 * len(snippet) + 0.8)
    fig, ax = plt.subplots(figsize=(10.5, fig_h))
    ax.axis("off")
    ax.set_title(title, fontsize=12, loc="left", pad=8)
    ax.text(
        0.01,
        0.98,
        text,
        transform=ax.transAxes,
        va="top",
        ha="left",
        family="monospace",
        fontsize=8.5,
        wrap=False,
        bbox=dict(boxstyle="round,pad=0.4", facecolor="#F7F7F7", edgecolor="#CCCCCC"),
    )
    fig.tight_layout()
    dest = OUT / outfile
    fig.savefig(dest, dpi=160, bbox_inches="tight")
    plt.close(fig)
    print(dest)


def main():
    setup_font()
    render(
        ROOT / "agent" / "loop.py",
        70,
        110,
        "Screenshot 1: Agent closed-loop dispatch (observe → tool → feedback)",
        "01_loop_dispatch.png",
    )
    render(
        ROOT / "agent" / "planner_local.py",
        90,
        125,
        "Screenshot 2: Coverage-phase transition (improvement over early-exit)",
        "02_planner_transition.png",
    )
    render(
        ROOT / "agent" / "tools.py",
        130,
        175,
        "Screenshot 3: Tool - run_pytest + coverage parsing",
        "03_tools_pytest.png",
    )


if __name__ == "__main__":
    main()
