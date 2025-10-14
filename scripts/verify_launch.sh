#!/usr/bin/env bash
# One-shot local verification and diagnostics for gui_heygen.app
# Usage: cd to dist/ and run ./scripts/verify_launch.sh

set -euo pipefail

APP_PATH="${1:-./gui_heygen.app}"

echo "Checking app path: $APP_PATH"
if [ ! -e "$APP_PATH" ]; then
  echo "ERROR: app not found: $APP_PATH" >&2
  exit 2
fi

echo "Listing attributes (xattr):"
xattr -l "$APP_PATH" || true

echo
echo "spctl assessment:" 
spctl --assess --type execute -vv "$APP_PATH" || true

echo
echo "Attempting to open with open (may prompt):"
open "$APP_PATH" || true

echo
echo "Running binary directly and saving log to /tmp/gui_heygen_run.log"
"$APP_PATH/Contents/MacOS/gui_heygen" 2>&1 | tee /tmp/gui_heygen_run.log || true

echo
echo "Done. If you still see problems, attach /tmp/gui_heygen_run.log and the output above."
