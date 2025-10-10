# HeyGen 本地工具与 GUI

这是一个用于与 HeyGen API 本地交互的工具集合，包含本地 GUI、批量生成脚本和若干辅助工具，方便在本地进行开发、测试与发布。

主要组件：

- `local_heygen.py`：HeyGen API 客户端封装（提交生成请求、轮询状态、下载视频）。
- `gui_heygen.py`：基于 Tkinter 的本地 GUI，用于批量生成与队列管理。
- `batch_generate.py` / `scripts/`：批量生成示例、发布与钩子安装脚本。

## 快速开始（本地）

1. 复制示例环境文件并设置 API Key：

```bash
cp .env.example .env
# 编辑 .env 并设置 HEYGEN_API_KEY
```

2. 启动 GUI（桌面环境）：

```bash
python3 gui_heygen.py
```

3. 使用命令行批量生成：

```bash
python3 batch_generate.py --input batch_example.json
```

更多使用说明请参见 `README_local.md`。

## 开发者：本地 git hooks 与敏感信息防护

为避免意外将密钥提交到仓库，项目提供辅助脚本和 git hook 配置。请启用本地 pre-push 检查：

```bash
# 在每次 clone 后运行一次以安装 hooks
bash scripts/setup_hooks.sh
# 或使用 Make（如果安装了 make）:
make install-hooks
```

更多关于本地 hooks 的说明见 `CONTRIBUTING.md` 的对应小节。

预推送钩子会在系统上检测到 `gitleaks` 时调用它，也会回退到保守的 grep 检查（查找如 `HEYGEN_API_KEY`、`HEYGEN_WEBHOOK_SECRET`、`whsec_`、以及私钥头部等）。若检测到敏感信息，push 操作会被阻止。

## 插件与打包

仓库中也包含面向 Dify 的插件/打包说明（用于将本项目作为 Dify Tool 上传）。打包时请确保：

- 在 zip 根目录包含 `manifest.yaml`、`requirements.txt` 与 `tools/`（如适用）。
- 不要将密钥或 `.env` 文件包含在打包产物中（使用 CI 的 clean-release 工具可生成已净化的 zip）。

## 输出示例

生成成功后，工具会返回类似的 JSON：

```json
{
  "video_filename": "zh_ai_1_v001_a.mp4",
  "video_url": "https://.../video.mp4",
  "video_id": "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
}
```

## 许可证

本项目采用 MIT 许可证，详见 `LICENSE` 文件。
