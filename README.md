# TestAgent：面向课程订单系统的自主测试 Agent

姓名：陈珉玥 · 学号：24336016 · 《软件测试》理论大作业选题 1

**GitHub：** https://github.com/WSAEHSDG841/test-agent-order-processor

## 一键复现（推荐）

Windows：

```bat
run_demo.bat
```

Linux / macOS / WSL：

```bash
bash run_demo.sh
```

脚本会安装依赖、跑主实验（3 基线 + Agent）以及加分实验（消融 / 改进前后 / 变异测试），并输出：

- `experiments/results/comparison.md`
- `experiments/results/bonus/bonus_summary.md`
- `experiments/results/agent_local_run/agent_run_report.md`

## 手动命令

```bash
pip install -r requirements.txt
python -m experiments.run_all
python -m experiments.run_bonus
python -m agent --planner local
```

可选 LLM 规划器：

```bash
# Windows PowerShell
$env:TEST_AGENT_API_KEY="your_key"
# $env:TEST_AGENT_BASE_URL="https://api.openai.com/v1"
python -m agent --planner llm
```

## 示例结果（本机已跑通）

| 方法 | 行覆盖 | 植入 Bug |
|---|---:|---:|
| B1 初始 | 76% | 0 |
| B2 手工白盒 | 98% | 0 |
| B3 无反馈 | 70% | 0 |
| **TestAgent** | **98%** | **2** |

消融：Oneshot 82%/0 Bug vs Iterative 98%/2 Bug  
改进：V0 96% → V1 98%  
变异：Agent mutation score = 1.0；植入缺陷检出 2/2

## 目录

```
agent/           Agent 闭环、规划器、工具
baselines/       B1/B2/B3
sut/             被测 order_processor.py
experiments/     主实验与加分实验
docs/            流程图与代码截图
reports/         期末报告
run_demo.bat/.sh 一键复现
```

## 复用与本人工作

- 复用：课程 SUT、pytest、coverage、可选 OpenAI SDK  
- 本人：ReAct 闭环、覆盖引导、缺陷预言、消融/改进/变异与报告

## 报告

`reports/陈珉玥-24336016-选题1-测试Agent工作报告.docx`
