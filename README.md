# TestAgent：面向课程订单系统的自主测试 Agent

学号：24336016  
姓名：陈珉玥  
课程：《软件测试》理论大作业 · 选题 1（搭建测试 Agent）

## 项目简介

本仓库实现了一个可对选定软件项目开展测试的 **AI Testing Agent**（`TestAgent`）。Agent 形成如下闭环：

**获取测试任务与项目上下文 → 生成/选择测试 → 调用工具执行 → 读取覆盖率与失败反馈 → 调整测试或输出报告**

被测对象（SUT）为本学期实验课白盒测试作业中的电商订单处理模块 `order_processor.py`（含植入缺陷）。

## 快速复现

```bash
# 建议 Python >= 3.10
pip install -r requirements.txt

# 运行全部实验（3 个基线 + Agent）
python -m experiments.run_all

# 仅运行 Agent（本地结构化规划器，无需 API Key）
python -m agent --planner local

# 可选：接入 OpenAI 兼容接口
# set TEST_AGENT_API_KEY=...
# set TEST_AGENT_BASE_URL=...   # 可选
# set TEST_AGENT_MODEL=gpt-4o-mini
# python -m agent --planner llm
```

实验结果输出到 `experiments/results/`，Agent 轨迹与生成测试在 `experiments/results/agent_local_run/`。

## 目录结构

```
sut/                 被测项目 order_processor.py
agent/               Agent 主体（工具层、规划器、闭环）
baselines/           基线测试套件
experiments/         实验脚本与结果
docs/                流程图等材料
reports/             期末论文
generated/           默认生成目录
```

## 复用与本人工作说明

- **复用**：pytest / coverage 执行与度量；被测代码来自课程实验；可选 OpenAI SDK 作为 LLM 后端。
- **本人工作**：ReAct 风格闭环、工具封装、覆盖率引导规划策略、缺陷预言阶段、基线对比实验与报告。

## 主要实验结论（本地可复现）

| 方法 | 用例数 | 行覆盖率 | 检出植入 Bug 数 |
|---|---:|---:|---:|
| B1 初始用例 | 1 | 76% | 0 |
| B2 手工白盒 | 11 | 98% | 0 |
| B3 无反馈一次生成 | 4 | 70% | 0 |
| TestAgent | 11 | 98% | 2 |

## 报告

见 `reports/陈珉玥-24336016-选题1-测试Agent工作报告.md` 与同目录 Word 版本。
