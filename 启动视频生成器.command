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

# If a venv exists, verify key packages are present; if missing, attempt bootstrap
if [ -d ".venv" ]; then
	VENV_PY=".venv/bin/python"
	if [ -x "$VENV_PY" ]; then
		echo "Checking venv packages..."
		# check for a few key imports: requests, dotenv
		if ! "$VENV_PY" -c "import importlib,sys; sys.exit(0 if importlib.util.find_spec('requests') and importlib.util.find_spec('dotenv') else 1)" 2>/dev/null; then
			echo "Required packages missing in .venv — running bootstrap to (re)install. Logs: /tmp/bootstrap_install.log"
			if [ -x "./bootstrap_install_deps.sh" ]; then
				./bootstrap_install_deps.sh 2>&1 | tee /tmp/bootstrap_install.log || echo "bootstrap failed; check /tmp/bootstrap_install.log" >&2
				# activate again in case bootstrap created a different venv
				if [ -f ".venv/bin/activate" ]; then
					# shellcheck disable=SC1091
					source .venv/bin/activate
				fi
			else
				echo "bootstrap_install_deps.sh not found or not executable; skipping." >&2
			fi
		fi
	fi
fi
# If no virtualenv exists, attempt to bootstrap dependencies automatically
if [ ! -d ".venv" ]; then
	echo "No .venv found — attempting to bootstrap dependencies..."
	if [ -x "./bootstrap_install_deps.sh" ]; then
		# Run interactive bootstrap; log output so double-click users can inspect failures
		echo "Running bootstrap_install_deps.sh (logs -> /tmp/bootstrap_install.log)"
		./bootstrap_install_deps.sh 2>&1 | tee /tmp/bootstrap_install.log || {
			echo "Bootstrap failed. See /tmp/bootstrap_install.log for details." >&2
			# Try to open the log for the user (works when launched from Finder)
			if command -v open >/dev/null 2>&1; then
				open -a TextEdit /tmp/bootstrap_install.log || true
			fi
			# Continue anyway (fall back to system python)
		}
		# If bootstrap succeeded, activate venv
		if [ -f ".venv/bin/activate" ]; then
			# shellcheck disable=SC1091
			source .venv/bin/activate
			# show the successful log briefly for user visibility
			if [ -f /tmp/bootstrap_install.log ] && command -v open >/dev/null 2>&1; then
				open -a TextEdit /tmp/bootstrap_install.log || true
			fi
		fi
	else
		echo "bootstrap_install_deps.sh not found or not executable; skipping automatic bootstrap." >&2
	fi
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
# Allow forcing the launcher to run the source instead of the bundled app by creating a file named
# .use_source in the repository root or by setting environment variable USE_SOURCE=1. This makes it
# easy to test code changes without rebuilding the .app.
if [ "${USE_SOURCE-}" = "1" ] || [ -f ".use_source" ]; then
    echo "USE_SOURCE active: running source gui_heygen.py instead of bundled app"
else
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
fi
fi

# Fallback: run the python script (same as before)
exec "$PYTHON" gui_heygen.py