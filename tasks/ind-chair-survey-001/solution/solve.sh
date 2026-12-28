#!/usr/bin/env bash
set -euo pipefail
solver_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
py_bin="${VLE_PYTHON:-python3}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
"$py_bin" -B "$solver_dir/survey.py" "$workspace" "$workspace/answer.json"
