#!/usr/bin/env bash
# Reproduce the sole public image using the complete original, without metadata.
set -euo pipefail
src="$1"
dest="$2"
test ! -e "$dest"
djpeg -rgb -pnm "$src" | ffmpeg -nostdin -v error -f image2pipe -c:v ppm -i pipe:0 -map_metadata -1 -pix_fmt rgb24 -frames:v 1 -c:v png -bitexact -f image2pipe pipe:1 > "$dest"
