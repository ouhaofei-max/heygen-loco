#!/usr/bin/env bash
set -euo pipefail

# bootstrap_install_deps.sh
# - Creates a Python venv in .venv
# - Installs pip and packages from requirements.txt
# - Optional: attempts to suggest installing Python via Homebrew if missing
# Usage: ./bootstrap_install_deps.sh [--non-interactive]

NONINTERACTIVE=0
if [ "${1-}" = "--non-interactive" ]; then
    NONINTERACTIVE=1
fi

# Helper: echo and exit
err() { echo "ERROR: $*" >&2; exit 1; }
info() { echo "INFO: $*"; }

# Check for python3
PYTHON_CMD=""
for cmd in python3 python; do
    if command -v "$cmd" >/dev/null 2>&1; then
        ver=$($cmd -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2>/dev/null || true)
        if [ -n "$ver" ]; then
            # Accept Python 3.8+ (py2app, dependencies prefer newer versions)
            major=$(echo "$ver" | cut -d. -f1)
            if [ "$major" -ge 3 ]; then
                PYTHON_CMD=$cmd
                break
            fi
        fi
    fi
done

if [ -z "$PYTHON_CMD" ]; then
    if [ "$NONINTERACTIVE" -eq 1 ]; then
        err "No suitable python3 found on PATH. Please install Python 3 and retry."
    else
        info "No python3 found. On macOS you can install via Homebrew:"
        echo "  brew install python@3.11"
        read -p "Install via Homebrew now? (y/N): " ans || true
        if [ "$ans" = "y" ] || [ "$ans" = "Y" ]; then
            if ! command -v brew >/dev/null 2>&1; then
                err "Homebrew not found. Install Homebrew first: https://brew.sh/"
            fi
            brew install python@3.11
            PYTHON_CMD=python3
        else
            err "Python 3 is required. Aborting."
        fi
    fi
fi

info "Using python: $(command -v $PYTHON_CMD)"

# Create venv
if [ ! -d ".venv" ]; then
    info "Creating virtualenv in .venv"
    $PYTHON_CMD -m venv .venv
fi

# Activate venv for this script
# shellcheck disable=SC1091
. .venv/bin/activate

info "Upgrading pip and setuptools"
python -m pip install --upgrade pip setuptools wheel

if [ ! -f requirements.txt ]; then
    err "requirements.txt not found in repo root"
fi

info "Installing dependencies from requirements.txt"
python -m pip install --no-cache-dir -r requirements.txt

info "Dependencies installed into .venv. Activate it with: source .venv/bin/activate"

# End
