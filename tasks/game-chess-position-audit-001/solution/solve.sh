#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
"${VLE_PYTHON:-python3}" -I -B "$root/solve.py" "${VLE_WORKSPACE_DIR:-/workspace}"
