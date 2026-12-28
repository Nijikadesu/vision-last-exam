#!/usr/bin/env bash
set -euo pipefail
tests_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
log_dir="${VLE_LOG_DIR:-/logs/verifier}"
py_bin="${VLE_PYTHON:-python3}"
mkdir -p "$log_dir"
"$py_bin" -I -B "$tests_dir/evaluate.py" "$workspace/answer.json" "$log_dir/reward.txt" "$log_dir/report.json"
