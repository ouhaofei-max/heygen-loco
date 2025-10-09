# Copilot Instructions for HeyGen local tools (edited)

本文件包含对项目中主要脚本与开发约定的简短说明，已从原始 Dify 插件文档中移除平台特有的细节，聚焦于本地开发与发布。

核心脚本：
- `local_heygen.py`：HeyGen API 客户端封装，用于生成并下载视频。
- `gui_heygen.py`：桌面 GUI，用于批量生成和队列管理。
- `download_queue.py`：SQLite 后端的持久化下载/序号分配队列。

开发约定（摘要）：
- 不要把真实 API Key 提交到仓库；使用 `.env.example` 提供示例并将 `.env` 加入 `.gitignore`。
- 所有运行时依赖写入 `requirements.txt`。
- 项目建议使用 Python 3.11+。

典型本地用例示例：
- 启动 GUI：`python3 gui_heygen.py`
- 使用脚本批量生成：`python3 batch_generate.py --input batch_example.json`

参见 `README_local.md` 了解详细使用说明与开发者须知。
