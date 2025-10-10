#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
HOOKS_DIR="$ROOT_DIR/.githooks"

echo "Installing git hooks from $HOOKS_DIR"
git config core.hooksPath "$HOOKS_DIR"

echo "Hooks installed. Pre-push hook will run pre-push checks."
