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

# If a bundled app exists in dist, prefer running its executable. This helps
# exercise the same runtime as distributed users will run.
APP_EXEC="dist/gui_heygen.app/Contents/MacOS/gui_heygen"
if [ -x "$APP_EXEC" ]; then
	echo "Found app executable: $APP_EXEC"
	HOST_ARCH=$(uname -m)
	BIN_ARCH=$(file "$APP_EXEC" | awk -F: '{print $2}')
	if [ "$HOST_ARCH" = "arm64" ] && echo "$BIN_ARCH" | grep -q "x86_64"; then
		if command -v arch >/dev/null 2>&1; then
			echo "Running bundled executable under Rosetta: arch -x86_64 $APP_EXEC"
			exec arch -x86_64 "$APP_EXEC"
		fi
	fi
	exec "$APP_EXEC"
fi

# Fallback: run the python script (same as before)
exec "$PYTHON" gui_heygen.py