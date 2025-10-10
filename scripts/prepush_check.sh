#!/usr/bin/env bash
set -euo pipefail

# This script runs before push to prevent accidental secrets being pushed.
# It tries to run gitleaks if available; otherwise falls back to a conservative grep.

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"

echo "Running pre-push secret checks..."

if command -v gitleaks >/dev/null 2>&1; then
  echo "Using gitleaks to detect secrets"
  gitleaks detect --source="$ROOT_DIR" --report-format text || true
  if [ $? -ne 0 ]; then
    echo "gitleaks detected potential secrets. Aborting push. Run 'gitleaks detect' locally to inspect."
    exit 1
  fi
else
  echo "gitleaks not found; running fallback grep scans"
  # conservative patterns
  patterns=("HEYGEN_API_KEY" "HEYGEN_WEBHOOK_SECRET" "whsec_" "-----BEGIN PRIVATE KEY-----")
  for p in "${patterns[@]}"; do
    if git diff --cached --name-only | xargs grep -I --line-number -H -e "$p" >/dev/null 2>&1; then
      echo "Potential secret match for pattern: $p"
      git diff --cached --name-only | xargs grep -I --line-number -H -e "$p" || true
      echo "Aborting push. Remove secrets or run 'git reset' then add safe changes."
      exit 1
    fi
  done
fi

echo "Pre-push checks passed."
