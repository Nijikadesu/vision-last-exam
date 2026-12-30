#!/usr/bin/env bash
# Protocol-based oracle. See authoring/PROVENANCE.md for the video-only reconstruction.
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
cat > "$workspace/answer.json" <<'JSON'
{
    "V1": "SyTwW+SyTwM4",
    "V2": "SyTwW4+SyTwM1",
    "V3": "SyTwW4+SyTwM4",
    "V4": "SyTwW1+SyTwM4"
}
JSON
