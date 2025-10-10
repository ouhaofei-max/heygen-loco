# HeyGen 本地工具与 GUI

这是一个用于与 HeyGen API 本地交互的工具集合。项目包含：

- `local_heygen.py`：与 HeyGen API 交互并下载生成视频的客户端封装。
- `gui_heygen.py`：用于批量生成与队列管理的本地 Tkinter GUI（适合在桌面运行）。
- `batch_generate.py` / `scripts/`：批量生成示例与测试脚本。

快速开始（本地）：

1. 复制示例环境文件并编辑你的 HeyGen API Key：

  cp .env.example .env
  # 编辑 .env 并设置 HEYGEN_API_KEY

2. 运行 GUI：

  python3 gui_heygen.py

3. 使用命令行批量生成：

  python3 batch_generate.py --input batch_example.json

更多使用说明请参见 `README_local.md`。

## Developer: local git hooks & secrets hygiene

To avoid accidentally committing secrets to the repository, this project includes
helper scripts and a git hook configuration. To enable local pre-push checks run:

```bash
# Install git hooks locally (run once per clone)
bash scripts/setup_hooks.sh
# or with Make (if you have make):
make install-hooks

## One-line installer (use with caution)
If you prefer a one-liner, you can run the setup script directly from the repository (review the script first):

# Review before running!
curl -fsSL https://raw.githubusercontent.com/ouhaofei-max/heygen-loco/release/v1.0/scripts/setup_hooks.sh | bash
```

The pre-push hook runs `gitleaks` if installed, or falls back to a conservative
grep-based scan (looks for `HEYGEN_API_KEY`, `HEYGEN_WEBHOOK_SECRET`, `whsec_`,
and private key headers). If secrets are detected the push will be blocked.

When creating a public release, use the provided clean-release tooling to
generate a sanitized zip that excludes runtime keys and raw reports:

```bash
bash scripts/make_clean_release.sh
# or trigger via GitHub Releases (automated in CI)
```

# HeyGen Dify Plugin

This plugin integrates the HeyGen API into Dify, allowing you to automate text-to-video generation by providing an audio URL. It's designed to work as a Dify Tool and leverages the HeyGen API to create videos from audio inputs.

## 🚀 Features

- **Automated Video Generation**: Converts an audio file (via URL) into a video using a default HeyGen template.
- **Simple Configuration**: Requires only a HeyGen API key and the audio URL to get started.
- **Customizable Naming**: Allows specifying language and chapter for output file naming conventions.
- **Real-time Feedback**: Provides status updates during the video generation process.

## 📦 Installation & Usage

1.  **Package the Plugin**: Compress the entire plugin directory into a `zip` file. The zip file should contain `manifest.yaml`, `requirements.txt`, the `tools/` directory, and other necessary files at the root level.
2.  **Upload to Dify**:
    *   Navigate to the "Tools" section in Dify.
    *   Click "Create Tool" and select "Upload".
    *   Upload the `zip` file you created.
3.  **Add to Your App**: Once uploaded, you can add the HeyGen plugin to your Dify application and use it in your workflows.

## 🛠️ Configuration

When adding the tool, you will need to configure the following:

### Credentials

-   **HeyGen API Key** (`heygen_api_key`): Your API key from the HeyGen platform. You can obtain it from your [HeyGen account settings](https://app.heygen.com/settings/api-key).

### Parameters

-   **Audio URL** (`audio_url`): **(Required)** The public URL of the audio file you want to convert into a video.
-   **Language** (`lang`): (Optional) The language code for the video (e.g., `en`, `zh`). Defaults to `zh`. This is used for naming the output file.
-   **Chapter** (`chapter`): (Optional) The chapter number. Defaults to `1`. This is also used for naming the output file.

## 📝 Output

The plugin will return a JSON object containing the following information upon successful video generation:

```json
{
  "video_filename": "zh_ai_1_v001_a.mp4",
  "video_url": "https://.../video.mp4",
  "video_id": "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
}
```

-   `video_filename`: The generated name for the video file.
-   `video_url`: The direct URL to download the generated video.
-   `video_id`: The unique identifier for the video on the HeyGen platform.

## 📄 License

This project is licensed under the MIT License. See the `LICENSE` file for details.
# HeyGen Dify Plugin

This plugin integrates the HeyGen API into Dify, allowing you to automate text-to-video generation by providing an audio URL. It's designed to work as a Dify Tool and leverages the HeyGen API to create videos from audio inputs.

## 🚀 Features

- **Automated Video Generation**: Converts an audio file (via URL) into a video using a default HeyGen template.
- **Simple Configuration**: Requires only a HeyGen API key and the audio URL to get started.
- **Customizable Naming**: Allows specifying language and chapter for output file naming conventions.
- **Real-time Feedback**: Provides status updates during the video generation process.

## 📦 Installation & Usage

1.  **Package the Plugin**: Compress the entire plugin directory into a `zip` file. The zip file should contain `manifest.yaml`, `requirements.txt`, the `tools/` directory, and other necessary files at the root level.
2.  **Upload to Dify**:
    *   Navigate to the "Tools" section in Dify.
    *   Click "Create Tool" and select "Upload".
    *   Upload the `zip` file you created.
3.  **Add to Your App**: Once uploaded, you can add the HeyGen plugin to your Dify application and use it in your workflows.

## 🛠️ Configuration

When adding the tool, you will need to configure the following:

### Credentials

-   **HeyGen API Key** (`heygen_api_key`): Your API key from the HeyGen platform. You can obtain it from your [HeyGen account settings](https://app.heygen.com/settings/api-key).

### Parameters

-   **Audio URL** (`audio_url`): **(Required)** The public URL of the audio file you want to convert into a video.
-   **Language** (`lang`): (Optional) The language code for the video (e.g., `en`, `zh`). Defaults to `zh`. This is used for naming the output file.
-   **Chapter** (`chapter`): (Optional) The chapter number. Defaults to `1`. This is also used for naming the output file.

## 📝 Output

The plugin will return a JSON object containing the following information upon successful video generation:

```json
{
  "video_filename": "zh_ai_1_v001_a.mp4",
  "video_url": "https://.../video.mp4",
  "video_id": "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
}
```

-   `video_filename`: The generated name for the video file.
-   `video_url`: The direct URL to download the generated video.
-   `video_id`: The unique identifier for the video on the HeyGen platform.

## 📄 License

This project is licensed under the MIT License. See the `LICENSE` file for details.
<<<<<<< HEAD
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
=======
# HeyGen Dify Plugin

This plugin integrates the HeyGen API into Dify, allowing you to automate text-to-video generation by providing an audio URL. It's designed to work as a Dify Tool and leverages the HeyGen API to create videos from audio inputs.

## 🚀 Features

- **Automated Video Generation**: Converts an audio file (via URL) into a video using a default HeyGen template.
- **Simple Configuration**: Requires only a HeyGen API key and the audio URL to get started.
- **Customizable Naming**: Allows specifying language and chapter for output file naming conventions.
- **Real-time Feedback**: Provides status updates during the video generation process.

## 📦 Installation & Usage

1.  **Package the Plugin**: Compress the entire plugin directory into a `zip` file. The zip file should contain `manifest.yaml`, `requirements.txt`, the `tools/` directory, and other necessary files at the root level.
2.  **Upload to Dify**:
    *   Navigate to the "Tools" section in Dify.
    *   Click "Create Tool" and select "Upload".
    *   Upload the `zip` file you created.
3.  **Add to Your App**: Once uploaded, you can add the HeyGen plugin to your Dify application and use it in your workflows.

## 🛠️ Configuration

When adding the tool, you will need to configure the following:

### Credentials

-   **HeyGen API Key** (`heygen_api_key`): Your API key from the HeyGen platform. You can obtain it from your [HeyGen account settings](https://app.heygen.com/settings/api-key).

### Parameters

-   **Audio URL** (`audio_url`): **(Required)** The public URL of the audio file you want to convert into a video.
-   **Language** (`lang`): (Optional) The language code for the video (e.g., `en`, `zh`). Defaults to `zh`. This is used for naming the output file.
-   **Chapter** (`chapter`): (Optional) The chapter number. Defaults to `1`. This is also used for naming the output file.

## 📝 Output

The plugin will return a JSON object containing the following information upon successful video generation:

```json
{
  "video_filename": "zh_ai_1_v001_a.mp4",
  "video_url": "https://.../video.mp4",
  "video_id": "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
}
```

-   `video_filename`: The generated name for the video file.
-   `video_url`: The direct URL to download the generated video.
-   `video_id`: The unique identifier for the video on the HeyGen platform.

## 📄 License

This project is licensed under the MIT License. See the `LICENSE` file for details.




>>>>>>> 76ee9b6 (fix: normalize icon paths and manifest for packaging; update assets)
