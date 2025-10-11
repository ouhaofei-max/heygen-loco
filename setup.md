# Setup and Run (macOS)

简短说明（中文）

- 克隆仓库
- 创建并激活虚拟环境
- 安装依赖
- 配置 `HEYGEN_API_KEY`（通过 `.env.heygen` 或环境变量）
- 使 `启动视频生成器.command` 可执行并运行，或直接运行 `python gui_heygen.py`

Detailed steps

1. Clone the repository and checkout the release branch:

```bash
git clone https://github.com/ouhaofei-max/heygen-loco.git
cd heygen-loco
git checkout release/v1.1.27
```

2. Create and activate a virtual environment (recommended):

```bash
python3 -m venv .venv
source .venv/bin/activate
```

3. Install dependencies:

```bash
pip install --upgrade pip
pip install -r requirements_local.txt
```

4. Configure HeyGen API key (recommended `.env.heygen`):

```bash
cp .env.example .env.heygen
# Edit .env.heygen and replace <YOUR_HEYGEN_API_KEY_HERE>
```

5. Make the macOS launch script executable and run it (or run the GUI directly):

```bash
chmod +x 启动视频生成器.command
./启动视频生成器.command
# or
source .venv/bin/activate
python gui_heygen.py
```

Notes & Troubleshooting

- The launch script now checks for `.env.heygen` and activates `.venv` if present.
- If the script fails to run via double-click on macOS, use the Terminal and check System Settings → Privacy & Security to allow the app.
- If Python version mismatch occurs, ensure you use a compatible Python (3.7+; 3.10+ recommended).
- For CLI usage see `local_heygen.py` examples in README_local.md.

Troubleshooting (common issues)

- Launch script not executable or no response when double-clicking:
	```bash
	chmod +x 启动视频生成器.command
	./启动视频生成器.command
	```

- Wrong/hardcoded Python path in the original script:
	- Edit `启动视频生成器.command` to use `.venv` or `python3`, or run directly:
		```bash
		source .venv/bin/activate
		python gui_heygen.py
		```

- Dependency install failures:
	```bash
	python3 -m venv .venv
	source .venv/bin/activate
	python -m pip install --upgrade pip setuptools wheel
	python -m pip install -r requirements_local.txt
	```

- HEYGEN_API_KEY not set or API authentication failing:
	```bash
	export HEYGEN_API_KEY="your_key_here"
	python test_api.py
	```

- Network / proxy issues:
	- Try a different network (mobile hotspot) or configure proxy settings if in a corporate network.

- GUI errors or missing GUI libraries:
	- Run `python gui_heygen.py` in terminal and follow traceback to install missing libs.

- If you need help debugging a specific error, paste the terminal traceback and I will provide targeted fixes.


----

简体中文快速指南

1. 克隆并切换到 release 分支：

```bash
git clone https://github.com/ouhaofei-max/heygen-loco.git
cd heygen-loco
git checkout release/v1.1.27
```

2. 创建并激活虚拟环境：

```bash
python3 -m venv .venv
source .venv/bin/activate
```

3. 安装依赖：

```bash
pip install --upgrade pip
pip install -r requirements_local.txt
```

4. 配置 API Key：

```bash
cp .env.example .env.heygen
# 编辑 .env.heygen，填写 HEYGEN_API_KEY
```

5. 启动：

```bash
chmod +x 启动视频生成器.command
./启动视频生成器.command
# 或者
source .venv/bin/activate
python gui_heygen.py
```

常见问题：参考 README_local.md 中有关依赖与权限部分。
