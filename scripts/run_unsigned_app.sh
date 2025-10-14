#!/usr/bin/env bash
# Helper for recipients to run an unsigned `gui_heygen.app` on macOS
# Usage: ./scripts/run_unsigned_app.sh /path/to/gui_heygen.app

set -euo pipefail

APP_PATH="${1:-./gui_heygen.app}"

if [ ! -e "$APP_PATH" ]; then
  echo "ERROR: app not found: $APP_PATH" >&2
  echo "Usage: $0 /path/to/gui_heygen.app" >&2
  exit 2
fi

echo "1) Inspecting: $APP_PATH"
echo
echo "xattr (extended attributes):"
xattr -l "$APP_PATH" || true

echo
echo "2) Remove com.apple.quarantine (if present) — this will NOT run if you don't consent"
read -p "Remove com.apple.quarantine recursively from this app? [y/N] " yn
case "$yn" in
  [Yy]*)
    echo "Removing...";
    xattr -dr com.apple.quarantine "$APP_PATH" || true
    ;;
  *)
    echo "Skipping xattr removal.";
    ;;
esac

echo
echo "3) Check architectures (your machine vs app)"
echo "Your machine: $(uname -m)"
APP_BIN="$APP_PATH/Contents/MacOS/gui_heygen"
if [ -e "$APP_BIN" ]; then
  echo "App binary:"; file "$APP_BIN"
else
  echo "WARNING: app binary not found at $APP_BIN" >&2
fi

if [ "$(uname -m)" = "arm64" ] && [ -e "$APP_BIN" ]; then
  if file "$APP_BIN" | grep -q "x86_64"; then
    echo
    echo "This machine is Apple Silicon (arm64) but the app is x86_64. You will need Rosetta to run it.";
    read -p "Install Rosetta now (requires sudo)? [y/N] " ryn
    case "$ryn" in
      [Yy]*)
        echo "Installing Rosetta...";
        /usr/sbin/softwareupdate --install-rosetta --agree-to-license;
        ;;
      *) echo "Skipping Rosetta installation. You can install it later with the command in the README.";;
    esac
  fi
fi

echo
echo "4) Attempt to open with Finder (may show a one-time 'Open' dialog)"
open "$APP_PATH" || true

echo
echo "5) If Finder open fails, run binary directly and capture logs to /tmp/gui_heygen_recipient.log"
if [ -e "$APP_BIN" ]; then
  "$APP_BIN" 2>&1 | tee /tmp/gui_heygen_recipient.log || true
  echo "Log saved: /tmp/gui_heygen_recipient.log"
fi

echo
echo "If you still can't open the app, please share /tmp/gui_heygen_recipient.log and the output of:"
echo "  xattr -l '$APP_PATH'"
echo "  spctl --assess --type execute -vv '$APP_PATH'"

echo "Notes:"
echo "- This script does NOT sign or notarize the app. For wide distribution you should codesign + notarize." 
echo "- Only run these steps for software you trust. Removing quarantine/trusting unsigned apps bypasses macOS security checks."
