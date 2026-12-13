#!/usr/bin/env bash
# Render the video (or one still) from wrapped.json.
# Usage:
#   bash render.sh <engine_dir> <wrapped.json> <out.mp4> [browser_path]
#   bash render.sh <engine_dir> <wrapped.json> --still <scene_index> <out.png> [browser_path]   # quick check of one scene
set -euo pipefail
abs() { echo "$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"; }
ENGINE="$1"; DATA="$(abs "$2")"; shift 2
if [ "${1:-}" = "--still" ]; then set -- "$1" "$2" "$(abs "$3")" "${4:-}"; else set -- "$(abs "$1")" "${2:-}"; fi
cd "$ENGINE"
if [ "${1:-}" = "--still" ]; then
  IDX="$2"; OUT="$3"; BR="${4:-}"
  python3 - "$DATA" "$IDX" > /tmp/ww_scene.json <<'EOF'
import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8")); d["index"] = int(sys.argv[2]); print(json.dumps(d, ensure_ascii=False))
EOF
  # middle-late frame of the scene, when text has settled
  FRAME=$(python3 -c "import json;d=json.load(open('/tmp/ww_scene.json'));print(int(d['data']['scenes'][d['index']]['dur']*30*0.75))")
  npx remotion still src/index.ts Scene "$OUT" --frame="$FRAME" --props=/tmp/ww_scene.json ${BR:+--browser-executable="$BR"} --log=error
else
  OUT="$1"; BR="${2:-}"
  # one concurrent tab keeps memory low on small machines; about 5-10 min for 36-41 s of video
  npx remotion render src/index.ts Recap "$OUT.part.mp4" --props="$DATA" --codec=h264 --crf=18 --concurrency=1 \
    ${BR:+--browser-executable="$BR"} --log=error
  mv "$OUT.part.mp4" "$OUT"
fi
echo "DONE $OUT"
