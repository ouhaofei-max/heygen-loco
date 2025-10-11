#!/bin/bash
# Launch HeyGen GUI using python3 from PATH.
# Use this script on macOS by double-clicking or running ./启动视频生成器.command

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

if command -v python3 >/dev/null 2>&1; then
	PYTHON_BIN="python3"
else
	echo "python3 未找到，请先安装 Python 3." >&2
	exit 1
fi

exec "$PYTHON_BIN" gui_heygen.py