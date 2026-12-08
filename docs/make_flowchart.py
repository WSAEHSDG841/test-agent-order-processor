"""Generate agent workflow flowchart for the report (Windows CJK fonts)."""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT = Path(__file__).resolve().parent / "agent_flowchart.png"


def pick_font():
    candidates = [
        "Microsoft YaHei",
        "SimHei",
        "SimSun",
        "Noto Sans CJK SC",
        "Arial Unicode MS",
    ]
    available = {f.name for f in font_manager.fontManager.ttflist}
    for name in candidates:
        if name in available:
            plt.rcParams["font.sans-serif"] = [name]
            plt.rcParams["axes.unicode_minus"] = False
            return name
    return None


def box(ax, xy, w, h, text, fc="#E8F1F8", ec="#2F5D8C"):
    x, y = xy
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.02,rounding_size=0.05",
        linewidth=1.5,
        edgecolor=ec,
        facecolor=fc,
    )
    ax.add_patch(patch)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=10)


def arrow(ax, p1, p2):
    ax.add_patch(
        FancyArrowPatch(
            p1,
            p2,
            arrowstyle="-|>",
            mutation_scale=12,
            linewidth=1.3,
            color="#333333",
        )
    )


def main():
    pick_font()
    fig, ax = plt.subplots(figsize=(9.5, 6.2))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 7)
    ax.axis("off")
    ax.set_title("TestAgent 闭环工作流", fontsize=14, pad=12)

    box(ax, (3.2, 6.1), 3.6, 0.7, "1. 获取测试任务与项目上下文\nread / analyze SUT")
    box(ax, (3.2, 4.9), 3.6, 0.7, "2. 生成或选择测试用例\ncoverage-guided planner")
    box(ax, (3.2, 3.7), 3.6, 0.7, "3. 调用工具执行\npytest + coverage")
    box(ax, (3.2, 2.5), 3.6, 0.7, "4. 读取结果反馈\nmissing lines / failures")
    box(ax, (0.6, 1.2), 3.4, 0.8, "5a. 调整测试\n补覆盖 / 切换策略", fc="#FFF4E5", ec="#B36B00")
    box(ax, (6.0, 1.2), 3.4, 0.8, "5b. 终止并形成报告\n覆盖饱和或无增益", fc="#E7F6EA", ec="#2E7D32")

    arrow(ax, (5.0, 6.1), (5.0, 5.6))
    arrow(ax, (5.0, 4.9), (5.0, 4.4))
    arrow(ax, (5.0, 3.7), (5.0, 3.2))
    arrow(ax, (5.0, 2.5), (5.0, 2.1))
    ax.plot([5.0, 2.3], [2.1, 2.1], color="#333", lw=1.3)
    ax.plot([5.0, 7.7], [2.1, 2.1], color="#333", lw=1.3)
    arrow(ax, (2.3, 2.1), (2.3, 2.0))
    arrow(ax, (7.7, 2.1), (7.7, 2.0))
    ax.annotate(
        "",
        xy=(3.2, 5.25),
        xytext=(1.2, 2.0),
        arrowprops=dict(arrowstyle="-|>", color="#8B1E3F", lw=1.4, connectionstyle="arc3,rad=0.25"),
    )
    ax.text(0.35, 3.6, "反馈闭环", color="#8B1E3F", fontsize=9, rotation=90)

    fig.tight_layout()
    fig.savefig(OUT, dpi=180)
    plt.close(fig)
    print(OUT)


if __name__ == "__main__":
    main()
