#!/bin/bash
set -euo pipefail

# bootstrap.sh - create a virtualenv and install local requirements
# Usage: ./bootstrap.sh

cd "$(dirname "$0")"

echo "[bootstrap] Working directory: $(pwd)"

# Create virtualenv if missing
if [ ! -d ".venv" ]; then
  echo "[bootstrap] Creating virtualenv .venv using python3..."
  python3 -m venv .venv
else
  echo "[bootstrap] .venv already exists"
fi

# Activate virtualenv
# shellcheck disable=SC1091
source .venv/bin/activate

echo "[bootstrap] Upgrading pip/setuptools/wheel"
python -m pip install --upgrade pip setuptools wheel

# Install requirements: prefer requirements_local.txt
if [ -f requirements_local.txt ]; then
  echo "[bootstrap] Installing requirements from requirements_local.txt"
  python -m pip install -r requirements_local.txt
elif [ -f requirements.txt ]; then
  echo "[bootstrap] Installing requirements from requirements.txt"
  python -m pip install -r requirements.txt
else
  echo "[bootstrap] No requirements file found (requirements_local.txt or requirements.txt)"
fi

# Create .env.heygen from example if present and not already created
if [ -f .env.example ] && [ ! -f .env.heygen ]; then
  cp .env.example .env.heygen
  echo "[bootstrap] Created .env.heygen from .env.example — please edit to add HEYGEN_API_KEY"
fi

# Make the macOS .command launch script executable if it exists
if [ -f "启动视频生成器.command" ]; then
  chmod +x "启动视频生成器.command" || true
  echo "[bootstrap] Ensured 启动视频生成器.command is executable"
fi

echo "[bootstrap] Bootstrapping complete. To start the GUI:"
echo "  source .venv/bin/activate"
echo "  ./启动视频生成器.command"
