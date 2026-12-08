"""Build course-compliant Word report: 小四宋体, 1.25 line spacing."""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, Inches

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent / "陈珉玥-24336016-选题1-测试Agent工作报告.docx"


def set_run_font(run, name_cn="宋体", name_en="Times New Roman", size=12, bold=False):
    run.bold = bold
    run.font.size = Pt(size)
    run.font.name = name_en
    r = run._element
    r.rPr.rFonts.set(qn("w:eastAsia"), name_cn)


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
    # Manual heading to keep Songti control
    size = 16 if level == 1 else 14 if level == 2 else 12
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    pf.line_spacing = 1.25
    pf.space_before = Pt(8)
    pf.space_after = Pt(4)
    run = p.add_run(text)
    set_run_font(run, size=size, bold=True)
    return p


def add_table(doc, headers, rows):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = ""
        p = cell.paragraphs[0]
        run = p.add_run(h)
        set_run_font(run, size=10.5, bold=True)
    for r_idx, row in enumerate(rows, start=1):
        for c_idx, val in enumerate(row):
            cell = table.rows[r_idx].cells[c_idx]
            cell.text = ""
            p = cell.paragraphs[0]
            run = p.add_run(str(val))
            set_run_font(run, size=10.5)
    doc.add_paragraph()


def main():
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(2.54)
    section.right_margin = Cm(2.54)

    # Cover
    for _ in range(2):
        doc.add_paragraph()
    add_para(doc, "《软件测试》理论大作业", size=18, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, first_indent=False)
    add_para(doc, "选题1：搭建测试 Agent 工作报告", size=16, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, first_indent=False)
    doc.add_paragraph()
    meta = [
        "题目：面向订单处理系统的自主测试 Agent 设计与实验评估",
        "姓名：陈珉玥",
        "学号：24336016",
        "代码仓库：见正文第4节 / README",
        "日期：2026年12月",
    ]
    for line in meta:
        add_para(doc, line, size=12, align=WD_ALIGN_PARAGRAPH.CENTER, first_indent=False)
    doc.add_page_break()

    # Body
    add_heading_cn(doc, "1 摘要", 1)
    add_para(
        doc,
        "本文针对本学期白盒测试实验中的电商订单处理模块 order_processor.py，搭建了一个可形成完整闭环的自主测试 Agent（TestAgent）。"
        "Agent 以 ReAct 风格组织工作流：分析被测上下文、按覆盖率缺口选择测试、调用 pytest/coverage 执行、解析缺失行与失败信息，"
        "并在覆盖率阶段后切换到规格预言（spec oracle）以探测植入缺陷。实验设置 3 个基线：课程初始用例、手工白盒用例、以及无反馈一次性模板生成。"
        "结果表明，TestAgent 将行覆盖率从初始 76% 提升至 98%，与手工白盒持平，并额外稳定检出 2 个课程植入缺陷；而无反馈生成仅达 70% 覆盖且未发现缺陷。"
        "分析显示：反馈闭环是覆盖提升的关键，规格预言是缺陷发现的关键；同时 Agent 对不可达代码与错误规格仍存在局限。",
    )
    add_para(doc, "关键词：软件测试；测试 Agent；覆盖率引导；白盒测试；缺陷探测", first_indent=False)

    add_heading_cn(doc, "2 背景与相关工作", 1)
    add_para(
        doc,
        "软件测试长期依赖等价类划分、边界值分析、控制流覆盖等人工设计方法[1]。近年来，大模型与 Agent 被用于测试生成、缺陷定位与相关自动化任务[2][3]。"
        "与一次性让模型写测试不同，Agent 强调工具调用与多轮反馈：观察—推理—行动—再观察[4]。",
    )
    add_para(
        doc,
        "本方案定位为课程项目规模的覆盖率引导测试 Agent：验证闭环反馈是否优于一次性生成，以及能否在接近手工白盒覆盖的同时提升缺陷发现。"
        "实现上复用 pytest 与 coverage 作为执行与度量工具[5][6]，规划器提供本地结构化策略，并预留 OpenAI 兼容 LLM 接口[7]。"
        "自动化测试生成研究亦表明反馈信号对提升覆盖至关重要[8]，与本文实验结论一致。",
    )

    add_heading_cn(doc, "3 被测项目与测试目标", 1)
    add_heading_cn(doc, "3.1 被测项目来源", 2)
    add_para(
        doc,
        "被测项目取自本学期《软件测试》实验课白盒测试作业：简易电商订单处理系统 order_processor.py。"
        "系统包含商品库、优惠券库与核心函数 process_order，并划分为输入验证、商品/库存处理、折扣计算、运费计算、账单生成五个模块。"
        "课程中植入折扣逻辑缺陷，便于评估缺陷发现能力。",
    )
    add_heading_cn(doc, "3.2 选取模块与预期功能", 2)
    add_para(
        doc,
        "以 process_order 全函数为测试目标。预期功能包括：拒绝非法订单；校验商品与库存；正确应用优惠券与会员折扣；按规则计算运费；返回结构化结果。",
    )
    add_heading_cn(doc, "3.3 测试难点", 2)
    add_para(
        doc,
        "路径组合多，手工易遗漏；高覆盖的表征测试可能放过逻辑错误；现有价格域下第 116 行负值钳制分支难以触发；缺陷探测需要独立于错误实现的规格期望。",
    )

    add_heading_cn(doc, "4 Agent 设计与实现", 1)
    add_para(doc, "代码仓库：请将本项目推送至 GitHub 后，在此处填写完整 URL（提交包同时附本地仓库）。运行入口：python -m agent --planner local；对比实验：python -m experiments.run_all。", first_indent=True)
    add_heading_cn(doc, "4.1 复用内容与本人工作", 2)
    add_table(
        doc,
        ["类别", "内容"],
        [
            ["复用", "被测 order_processor.py；pytest / coverage；可选 OpenAI SDK"],
            ["本人工作", "工具层、ReAct 闭环、覆盖率引导规划、缺陷预言阶段、基线实验与报告"],
        ],
    )
    add_heading_cn(doc, "4.2 工作流程", 2)
    add_para(
        doc,
        "Agent 闭环为：获取上下文 → 生成/选择测试 → 调用工具执行 → 读取覆盖率与失败 → 反馈调整或形成报告。"
        "流程图如下。",
    )
    flow = ROOT / "docs" / "agent_flowchart.png"
    if flow.exists():
        doc.add_picture(str(flow), width=Inches(5.8))
        cap = doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = cap.add_run("图1 TestAgent 闭环工作流")
        set_run_font(run, size=10.5)

    add_heading_cn(doc, "4.3 上下文、提示词、工具与终止条件", 2)
    add_para(
        doc,
        "上下文来源于源码/AST、模块注释、上一轮缺失行与失败列表，以及候选用例元数据。"
        "本地规划器在 cover 阶段优先选择与 missing_lines 交集最大的 behavior 用例；无可达增益后进入 bug_hunt，加入 spec oracle；"
        "LLM 规划器（可选）通过系统提示词约束只能输出 JSON 工具调用并在候选 case_id 中选择。"
        "工具包括 analyze_sut_structure、write_and_run、finalize。终止条件为缺陷阶段完成或达到最大步数；轨迹写入 agent_run_trace.json。",
    )

    add_heading_cn(doc, "5 实验设计", 1)
    add_para(
        doc,
        "基线包括：B1 课程初始用例；B2 手工白盒套件（不含 Bug 预言，对应本学期白盒方法）；B3 无反馈一次性模板生成。"
        "任务集合为提升行覆盖并发现植入缺陷 Bug1（百分比券单商品未生效）与 Bug2（会员折扣覆盖优惠券）。"
        "评价指标为行覆盖率、用例通过/失败、缺陷发现数、步数与耗时。控制变量为同一 SUT、同一工具链与统一采集脚本。"
        "覆盖率反映代码行使程度，不能直接等同于缺陷发现能力，故同时报告 Bug 计数。",
    )

    add_heading_cn(doc, "6 结果与分析", 1)
    add_heading_cn(doc, "6.1 总体对比", 2)
    add_table(
        doc,
        ["方法", "用例数", "Pass", "Fail", "行覆盖率", "检出Bug", "步数"],
        [
            ["B1_initial", "1", "1", "0", "76%", "0", "-"],
            ["B2_manual_whitebox", "11", "11", "0", "98%", "0", "-"],
            ["B3_nofeedback", "4", "4", "0", "70%", "0", "-"],
            ["TestAgent", "11", "9", "2", "98%", "2", "13"],
        ],
    )
    chart = ROOT / "experiments" / "results" / "comparison_chart.png"
    if chart.exists():
        doc.add_picture(str(chart), width=Inches(5.8))
        cap = doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = cap.add_run("图2 基线与 TestAgent 覆盖率及缺陷发现对比")
        set_run_font(run, size=10.5)
    add_para(
        doc,
        "相对 B1，Agent 覆盖率提升 22 个百分点；相对 B3，闭环反馈显著优于一次性生成；相对 B2，覆盖率持平但额外检出 2 个缺陷。"
        "Agent 因多轮写测-执行，耗时高于纯执行基线。",
    )

    add_heading_cn(doc, "6.2 成功案例：Bug2", 2)
    add_para(
        doc,
        "规格期望会员折扣与优惠券累加；实现使用赋值覆盖先前折扣。Agent 在 bug_hunt 阶段选择 Bug2_Member_Overwrites_Coupon，"
        "期望 discount=15，实际为 5，断言失败，从而确认缺陷。该失败是有效缺陷证据而非误报。",
    )
    add_heading_cn(doc, "6.3 局限案例：第 116 行不可达", 2)
    add_para(
        doc,
        "B2 与 Agent 最终均残留缺失行 116。现有商品最低价 25、固定券 10，无法触发负值钳制分支。"
        "Agent 在无剩余可命中缺失行的 behavior 用例后停止追覆盖，避免无效循环。这说明覆盖率上限受输入域约束。",
    )

    add_heading_cn(doc, "7 局限与改进方向", 1)
    add_para(
        doc,
        "当前候选用例库针对本订单系统，迁移需重建目录或启用 LLM 自由生成并加强执行过滤；规格错误会导致假缺陷；"
        "LLM 模式依赖 API 资源；缺少形式化不可达证明。改进方向包括引入变异测试、LLM 候选+执行过滤、从需求自动生成 oracle，以及扩展到 API/GUI 测试。",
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
        p = add_para(doc, r, first_indent=False)
        # hyperlinks in Word via python-docx are complex; keep URL plain text for clickability after PDF export with proper tools
        _ = p

    doc.add_page_break()
    add_heading_cn(doc, "附录 A 复现命令", 1)
    add_para(doc, "pip install -r requirements.txt", first_indent=False)
    add_para(doc, "python -m experiments.run_all", first_indent=False)
    add_para(doc, "python -m agent --planner local", first_indent=False)
    add_heading_cn(doc, "附录 B 关键文件", 1)
    add_para(
        doc,
        "agent/loop.py, agent/planner_local.py, agent/tools.py；experiments/results/comparison.json；"
        "experiments/results/agent_local_run/test_agent_generated.py；docs/agent_flowchart.png。",
        first_indent=False,
    )

    doc.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
