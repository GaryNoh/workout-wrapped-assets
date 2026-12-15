#!/usr/bin/env bash
# Prepare a working copy of the video engine: copy, install, fetch backgrounds, find a browser.
# Usage: bash setup_engine.sh <work_dir>
# Prints the line "BROWSER=<path or empty>" at the end; pass it to render.sh.
set -euo pipefail
SKILL_DIR="$(cd "$(dirname "$0")/.." && pwd)"
WORK="${1:-$PWD/ww-work}"
# Public repository that holds the six background loops (Wrapped Gradient Studio exports, 1080x1920, 8 s).
BG_BASE_URL="${WW_BG_BASE_URL:-https://raw.githubusercontent.com/GaryNoh/workout-wrapped-assets/main/bg}"
BGS="echo orbit spectrum portal scatter flow"

mkdir -p "$WORK"
if [ ! -d "$WORK/engine" ]; then
  cp -r "$SKILL_DIR/engine" "$WORK/engine"
fi
cd "$WORK/engine"

if [ ! -d node_modules/remotion ]; then
  npm install --no-audit --no-fund --loglevel=error
fi

mkdir -p public/bg
for b in $BGS; do
  f="public/bg/$b.mp4"
  if [ ! -s "$f" ]; then
    curl -fsSL --retry 2 -o "$f.part" "$BG_BASE_URL/$b.mp4" && mv "$f.part" "$f" || { rm -f "$f.part"; echo "BG_DOWNLOAD_FAILED $b"; exit 3; }
  fi
done

BROWSER=""
for c in google-chrome google-chrome-stable chromium chromium-browser; do
  if command -v "$c" >/dev/null 2>&1; then BROWSER="$(command -v "$c")"; break; fi
done
if [ -z "$BROWSER" ]; then
  # Remotion's own headless browser (downloads once). May be blocked by a network allowlist.
  npx remotion browser ensure >/dev/null 2>&1 || echo "BROWSER_ENSURE_FAILED"
fi
echo "ENGINE=$WORK/engine"
echo "BROWSER=$BROWSER"
