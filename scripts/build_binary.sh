#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BUILD_DIR="$ROOT_DIR/.build"
DIST_DIR="$ROOT_DIR/dist"

BUNDLE_PLAYWRIGHT="${BUNDLE_PLAYWRIGHT:-0}"
BROWSERS_DIR="$BUILD_DIR/playwright-browsers"

mkdir -p "$BUILD_DIR" "$DIST_DIR"

if [[ "$BUNDLE_PLAYWRIGHT" == "1" ]]; then
  echo "[build] Installing Playwright Chromium into $BROWSERS_DIR"
  PLAYWRIGHT_BROWSERS_PATH="$BROWSERS_DIR" uv run playwright install chromium
fi

echo "[build] Building single-file binary with PyInstaller"
BUNDLE_PLAYWRIGHT="$BUNDLE_PLAYWRIGHT" uv run pyinstaller \
  --noconfirm \
  --clean \
  "$ROOT_DIR/gmaps.spec"

echo "[build] Done. Binary: $DIST_DIR/gmaps"
echo "[build] Default DB path at runtime: ~/.gmaps-scrape-config/gmaps_businesses.db"
