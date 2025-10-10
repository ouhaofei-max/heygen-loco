#!/usr/bin/env bash
set -euo pipefail

# Create a sanitized release directory without secrets or raw reports
ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
OUT_DIR="$ROOT_DIR/tmp_release_clean"
ZIP_NAME="heygen-loco-clean-$(date +%Y%m%d%H%M%S).zip"

rm -rf "$OUT_DIR" && mkdir -p "$OUT_DIR"

echo "Copying files to release dir..."
rsync -av --exclude '.git' --exclude 'videos' --exclude '__pycache__' --exclude '.venv' --exclude '*.db' --exclude 'gitleaks*' --exclude '*.json' "$ROOT_DIR/" "$OUT_DIR/" >/dev/null

echo "Removing potential secret files from release dir..."
rm -f "$OUT_DIR/.env" "$OUT_DIR/.env.heygen" || true
find "$OUT_DIR" -type f -name 'gitleaks-report*.json' -delete || true

echo "Creating zip: $ZIP_NAME"
cd "$OUT_DIR" && zip -r "$ZIP_NAME" . >/dev/null
mv "$ZIP_NAME" "$ROOT_DIR/"

echo "Clean release zip created at: $ROOT_DIR/$ZIP_NAME"
