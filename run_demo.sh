#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
echo "============================================"
echo " TestAgent one-click demo"
echo "============================================"
python -m pip install -r requirements.txt
echo
echo "[1/3] Baselines + Agent main experiment..."
python -m experiments.run_all
echo
echo "[2/3] Bonus: ablation / improvement / mutation..."
python -m experiments.run_bonus
echo
echo "[3/3] Done. Key outputs:"
echo "  experiments/results/comparison.md"
echo "  experiments/results/bonus/bonus_summary.md"
echo "  experiments/results/agent_local_run/agent_run_report.md"
echo "============================================"
