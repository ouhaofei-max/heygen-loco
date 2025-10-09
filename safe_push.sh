#!/usr/bin/env bash
# Safe push helper for the cleaned release repo
set -euo pipefail

if [ -z "${1:-}" ]; then
  echo "Usage: $0 <git-remote-url>"
  echo "Example: $0 git@github.com:YOUR_ORG/heygen-dify-plugin.git"
  exit 2
fi

REMOTE_URL=$1

echo "About to push cleaned release repo to: $REMOTE_URL"
echo "Recommended: run a secrets scan (gitleaks) before pushing."

read -p "Proceed to push to remote (this will create branch release/v1.0 on remote)? (y/N) " yn
if [[ "$yn" != "y" && "$yn" != "Y" ]]; then
  echo "Aborted by user."
  exit 0
fi

git remote add origin "$REMOTE_URL" || true
git push -u origin release/v1.0
echo "Pushed. Create a GitHub release from the release/v1.0 branch if desired."
