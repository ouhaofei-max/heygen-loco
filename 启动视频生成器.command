#!/bin/bash
set -e

# Change to the script directory so relative paths work
cd "$(dirname "$0")"

# If a .env.heygen file exists, export its variables (ignore comments and blank lines)
if [ -f ".env.heygen" ]; then
	# shellcheck disable=SC2046
	# Use a safe export method: read line by line to avoid word-splitting issues
	while IFS= read -r line || [ -n "$line" ]; do
		case "$line" in
			''|\#*) continue ;;
		esac
		if echo "$line" | grep -q '='; then
			export "$line"
		fi
	done < .env.heygen
fi

# Activate virtualenv if available
if [ -f ".venv/bin/activate" ]; then
	# shellcheck disable=SC1091
	source .venv/bin/activate
fi

# Prefer Python from the activated venv; fall back to system python3
PYTHON="${PYTHON:-python3}"

# If the original hardcoded python exists on this machine, prefer it as a fallback
if [ -x "/Library/Frameworks/Python.framework/Versions/3.13/bin/python3" ]; then
	PYTHON="/Library/Frameworks/Python.framework/Versions/3.13/bin/python3"
fi

echo "Using python: $(command -v "$PYTHON" 2>/dev/null || echo $PYTHON)"

exec "$PYTHON" gui_heygen.py