"""Build course-compliant Word report with page numbers and screenshots."""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent / "陈珉玥-24336016-选题1-测试Agent工作报告.docx"


def set_run_font(run, name_cn="宋体", name_en="Times New Roman", size=12, bold=False):
    run.bold = bold
    run.font.size = Pt(size)
    run.font.name = name_en
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name_cn)


def add_page_number(paragraph):
    run = paragraph.add_run()
    set_run_font(run, size=10.5)
    fld_char_begin = OxmlElement("w:fldChar")
    fld_char_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_char_end = OxmlElement("w:fldChar")
    fld_char_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_char_begin)
    run._r.append(instr)
    run._r.append(fld_char_end)


def setup_footer(doc: Document):
    section = doc.sections[0]
    footer = section.footer
    footer.is_linked_to_previous = False
    p = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("第 ")
    set_run_font(run, size=10.5)
    add_page_number(p)
    run2 = p.add_run(" 页")
    set_run_font(run2, size=10.5)


def add_para(doc, text, *, size=12, bold=False, align=WD_ALIGN_PARAGRAPH.LEFT, first_indent=True):
    p = doc.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    pf.line_spacing = 1.25
    pf.space_after = Pt(3)
    if first_indent and align == WD_ALIGN_PARAGRAPH.LEFT:
        pf.first_line_indent = Cm(0.74)
    run = p.add_run(text)
    set_run_font(run, size=size, bold=bold)
    return p


def add_heading_cn(doc, text, level=1):
    size = 16 if level == 1 else 14 if level == 2 else 12
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    pf.line_spacing = 1.25
    pf.space_before = Pt(8)
    pf.space_after = Pt(4)
    run = p.add_run(text)
    set_run_font(run, size=size, bold=True)
    return p


def add_caption(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.line_spacing = 1.25
    run = p.add_run(text)
    set_run_font(run, size=10.5)


def add_table(doc, headers, rows):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = ""
        run = cell.paragraphs[0].add_run(h)
        set_run_font(run, size=10.5, bold=True)
    for r_idx, row in enumerate(rows, start=1):
        for c_idx, val in enumerate(row):
            cell = table.rows[r_idx].cells[c_idx]
            cell.text = ""
            run = cell.paragraphs[0].add_run(str(val))
            set_run_font(run, size=10.5)
    doc.add_paragraph()


def add_image(doc, path: Path, width_in=5.6, caption: str | None = None):
    if path.exists():
        doc.add_picture(str(path), width=Inches(width_in))
        if caption:
            add_caption(doc, caption)


def main():
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(2.54)
    section.right_margin = Cm(2.54)
    setup_footer(doc)

    # Cover (not counted in 10 pages typically)
    for _ in range(2):
        doc.add_paragraph()
    add_para(doc, "《软件测试》理论大作业", size=18, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, first_indent=False)
    add_para(doc, "选题1：搭建测试 Agent 工作报告", size=16, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, first_indent=False)
    doc.add_paragraph()
    for line in [
        "题目：面向订单处理系统的自主测试 Agent 设计与实验评估",
        "姓名：陈珉玥",
        "学号：24336016",
        "GitHub（公开仓库）：https://github.com/WSAEHSDG841/test-agent-order-processor",
        "日期：2026年12月",
    ]:
        add_para(doc, line, align=WD_ALIGN_PARAGRAPH.CENTER, first_indent=False)
    doc.add_page_break()

    add_heading_cn(doc, "1 摘要", 1)
    add_para(
        doc,
        "本文搭建 TestAgent，对实验课白盒项目 order_processor.py 开展自主测试。Agent 形成闭环：获取上下文→选择/生成测试→调用 pytest/coverage→读取反馈→调整或输出报告。"
        "相对课程初始用例（76% 覆盖、0 Bug），Agent 达到 98% 行覆盖并检出 2 个植入缺陷。"
        "消融表明“迭代反馈”显著优于“单次生成”（98%/2 Bug vs 82%/0 Bug）；针对 V0 过早退出覆盖阶段的缺陷改进后覆盖率由 96% 升至 98%；"
        "变异测试与植入缺陷验证表明生成测试具备真实查错能力。",
    )
    add_para(doc, "关键词：测试 Agent；覆盖率引导；消融实验；变异测试；白盒测试", first_indent=False)

    add_heading_cn(doc, "2 背景与相关工作", 1)
    add_para(
        doc,
        "软件测试经典方法包括等价类、边界值、控制流覆盖与变异测试等[1][8]。pytest 提供执行与断言基础设施[5]，coverage.py 提供语句/行覆盖度量[6]。"
        "Wang 等系统综述了大模型在软件测试中的应用，指出测试用例准备与程序修复是主要方向，可靠预言机仍是挑战[2]。"
        "Lemieux 等提出 CodaMosa，将预训练语言模型与搜索式测试结合以逃离覆盖率平台期[3]。"
        "Yao 等的 ReAct 范式强调推理与工具行动交替，适合把测试执行反馈纳入决策闭环[4]。"
        "EvoSuite 等传统搜索式工具亦表明覆盖率反馈是提升测试套件质量的关键机制[8]。",
    )
    add_para(
        doc,
        "本方案定位为课程项目规模的可复现测试 Agent：默认用结构化本地规划器完成 ReAct 闭环，并预留 OpenAI 兼容 LLM 接口[7]。"
        "相对纯手工白盒，它自动化“看覆盖→补用例”；相对单次生成，它保留执行反馈迭代，并用规格预言与变异测试检验有效性。",
    )

    add_heading_cn(doc, "3 被测项目与测试目标", 1)
    add_para(
        doc,
        "被测对象来自本学期实验课白盒作业 order_processor.py。核心函数 process_order 含输入验证、商品/库存、折扣、运费、账单五模块，并植入折扣逻辑缺陷。"
        "测试目标为提升行覆盖并发现植入缺陷。难点在于路径组合多、高覆盖不等于能找 Bug、第 116 行在现价域几乎不可达，以及缺陷探测需要独立规格预言。",
    )

    add_heading_cn(doc, "4 Agent 设计与实现", 1)
    add_para(
        doc,
        "GitHub 公开仓库链接：https://github.com/WSAEHSDG841/test-agent-order-processor （Public）。",
        first_indent=True,
    )
    add_heading_cn(doc, "4.1 复用与本人工作", 2)
    add_table(
        doc,
        ["复用", "本人工作"],
        [["课程 SUT；pytest/coverage；可选 OpenAI SDK", "工具层、ReAct 闭环、覆盖引导规划、缺陷预言、消融/改进/变异实验"]],
    )
    add_heading_cn(doc, "4.2 工作流程与设计考量", 2)
    add_para(
        doc,
        "步骤包括：①获取上下文（AST/分支/模块注释）；②按缺失行选择测试，覆盖饱和后进入 spec 预言；③调用 pytest+coverage；"
        "④解析 cover%、缺失行与失败；⑤反馈调整或终止。轨迹写入 JSON，保证可审计。",
    )
    add_image(doc, ROOT / "docs" / "agent_flowchart.png", 5.5, "图1 TestAgent 闭环工作流")
    add_heading_cn(doc, "4.3 关键代码截图（不超过3张）", 2)
    add_image(doc, ROOT / "docs" / "screenshots" / "01_loop_dispatch.png", 5.7, "图2 闭环调度核心代码")
    add_image(doc, ROOT / "docs" / "screenshots" / "02_planner_transition.png", 5.7, "图3 覆盖阶段切换（改进点）")
    add_image(doc, ROOT / "docs" / "screenshots" / "03_tools_pytest.png", 5.7, "图4 执行与覆盖率解析工具")
    add_heading_cn(doc, "4.4 反馈、终止与运行方式", 2)
    add_para(
        doc,
        "本地规划器以缺失行为反馈；LLM 模式约束 JSON 工具调用且只能选择候选 case_id。"
        "终止条件为无可达覆盖增益且缺陷阶段完成，或达到步数上限。一键复现：run_demo.bat / run_demo.sh。",
    )

    add_heading_cn(doc, "5 实验设计", 1)
    add_para(
        doc,
        "基线：B1 课程初始用例；B2 手工白盒（无 Bug 预言）；B3 无反馈模板。Agent 为迭代反馈+Bug 预言。"
        "判定指标包括行覆盖率、Pass/Fail、植入 Bug 数、变异杀死率、步数/耗时。控制变量为同一 SUT 与工具链。"
        "覆盖率反映代码行使，不能直接等同缺陷发现能力，故同时报告 Bug 与变异结果。",
    )

    add_heading_cn(doc, "6 结果与分析", 1)
    add_heading_cn(doc, "6.1 主实验", 2)
    add_table(
        doc,
        ["方法", "用例", "Pass/Fail", "行覆盖", "植入Bug"],
        [
            ["B1", "1", "1/0", "76%", "0"],
            ["B2", "11", "11/0", "98%", "0"],
            ["B3", "4", "4/0", "70%", "0"],
            ["Agent", "11", "9/2", "98%", "2"],
        ],
    )
    add_image(doc, ROOT / "experiments" / "results" / "comparison_chart.png", 5.5, "图5 主实验对比")
    add_para(doc, "Agent 与手工白盒覆盖持平，但通过规格失败额外确认 2 个逻辑缺陷。")

    add_heading_cn(doc, "6.2 消融：单次生成 vs 迭代反馈", 2)
    add_table(
        doc,
        ["变体", "覆盖率", "Bug"],
        [["Oneshot（无反馈迭代）", "82%", "0"], ["Iterative（执行反馈）", "98%", "2"]],
    )
    add_para(doc, "关闭迭代反馈后覆盖下降 16 个百分点且未检出缺陷，说明闭环反馈是关键设计因子。")

    add_heading_cn(doc, "6.3 测试有效性验证", 2)
    add_para(
        doc,
        "植入缺陷 Bug1/Bug2 检出率 2/2。简易变异测试（4 个突变体）结果：B1=0.0，B3=0.5，B2=1.0，Agent=1.0。"
        "表明 Agent 测试能杀死结构突变，并额外提供规格层缺陷证据。",
    )

    add_heading_cn(doc, "6.4 失败分析与针对性改进", 2)
    add_para(
        doc,
        "V0 在 cover≥96% 时立即结束覆盖阶段，即使仍有可命中缺失行（如第 71 行），停在 96%。"
        "改进为：仅当不存在与 missing_lines 相交的 behavior 候选时才切换阶段。改进后 96%→98%（共同残留不可达行 116）。",
    )

    add_heading_cn(doc, "6.5 典型案例", 2)
    add_para(
        doc,
        "成功：Bug2 期望 discount=15，实现为 5，失败即缺陷证据。局限：行 116 在现价域不可达，应识别死代码而非盲目加用例。",
    )

    add_heading_cn(doc, "7 局限与改进方向", 1)
    add_para(
        doc,
        "候选用例库迁移成本较高；错误规格会造成假缺陷；LLM 模式依赖 API。后续可做自动 oracle 合成、更强变异算子与跨项目泛化。",
    )

    add_heading_cn(doc, "8 参考文献", 1)
    refs = [
        "[1] Myers, G. J., Sandler, C., & Badgett, T. (2011). The Art of Software Testing (3rd ed.). Wiley.",
        "[2] Wang, J., Huang, Y., Chen, C., Liu, Z., Wang, S., & Wang, Q. (2024). Software testing with large language models: Survey, landscape, and vision. IEEE Transactions on Software Engineering, 50(4), 911–936. https://doi.org/10.1109/TSE.2024.3368208",
        "[3] Lemieux, C., Inala, J. P., Lahiri, S. K., & Sen, S. (2023). CodaMosa: Escaping coverage plateaus in test generation with Pre-trained language models. ICSE.",
        "[4] Yao, S., Zhao, J., Yu, D., Du, N., Shafran, I., Narasimhan, K., & Cao, Y. (2023). ReAct: Synergizing reasoning and acting in language models. ICLR. https://arxiv.org/abs/2210.03629",
        "[5] pytest documentation. (2024). https://docs.pytest.org/ (accessed 2026-12-08).",
        "[6] Coverage.py documentation. (2024). https://coverage.readthedocs.io/ (accessed 2026-12-08).",
        "[7] OpenAI. (2024). API reference. https://platform.openai.com/docs/api-reference (accessed 2026-12-08).",
        "[8] Fraser, G., & Arcuri, A. (2011). EvoSuite: Automatic test suite generation for object-oriented software. ESEC/FSE.",
    ]
    for r in refs:
        add_para(doc, r, first_indent=False)

    doc.add_page_break()
    add_heading_cn(doc, "附录 A 一键复现", 1)
    add_para(doc, "Windows 双击 run_demo.bat；Linux/macOS 执行 bash run_demo.sh。依赖见 requirements.txt。", first_indent=False)
    add_para(doc, "关键产出：experiments/results/comparison.md ；experiments/results/bonus/bonus_summary.md", first_indent=False)
    add_heading_cn(doc, "附录 B 加分项对应证据", 1)
    add_table(
        doc,
        ["加分项", "证据", "上限"],
        [
            ["复现便利", "README + requirements + run_demo", "1"],
            ["消融实验", "oneshot 82%/0 vs iterative 98%/2", "4"],
            ["有效性验证", "植入Bug 2/2；Agent mutation=1.0", "3"],
            ["失败改进", "V0 96% → V1 98%", "2"],
        ],
    )

    doc.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
