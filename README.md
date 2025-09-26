<<<<<<< HEAD
# heygen-locolize

此仓库包含 HeyGen 与 Dify 集成相关的工具及本地 GUI，原始代码来自 HeyGen Dify 插件项目。

---

# HeyGen Dify 插件（项目片段）

## 简介
本插件用于将 HeyGen API 集成到 Dify 工作流，实现音频转视频自动化。仓库同时包含一个本地运行的 GUI 工具和批量生成脚本，方便在本地进行测试与自动化。

## 使用说明（精简）
1. 在 Dify 插件管理页面上传 `dify_plugin.py` 和 `requirements.txt`（如果用于 Dify）。
2. 在插件或本地环境中设置 `HEYGEN_API_KEY`（请勿将密钥提交到仓库）。
3. 输入数据需包含 `audio_url` 或完整的 `variables` 字段（模板变量）。
4. 本地 GUI (`gui_heygen.py`) 支持多段文字/音频输入并批量生成视频。

## 依赖
- Python 3.7+
- requests
- python-dotenv

## 主要文件
- `dify_plugin.py`：插件主逻辑
- `local_heygen.py`：HeyGen API 本地包装器（生成/轮询/下载）
- `batch_generate.py`：批量生成与回调 plumbing
- `gui_heygen.py`：本地 GUI
- `requirements.txt`、`requirements_local.txt`：依赖清单

## 注意事项
- 请使用 `.env.heygen` 或环境变量注入 API Key，仓库已将 `.env.heygen` 列入 `.gitignore`。
- 视频命名格式为 `{lang}_ai_{chapter}_v{num}_a.mp4`。
- 本地脚本使用轮询检测 HeyGen 视频生成状态，必要时可改为 webhook 推送以减少轮询频率。

=======
# heygen-dify-plugin
/
>>>>>>> 9722b7b (Initial commit)
