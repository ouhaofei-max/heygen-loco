# 本地HeyGen视频生成器

这是一个独立的Python脚本，用于在本地调用HeyGen API生成视频，而不需要Dify平台。

## ✨ 功能特点

- 🎬 从音频URL生成视频
- 📝 从文字内容生成视频
- � **批量文字生成**：一次性输入多段文本，生成多个视频
- �🔧 支持自定义模板变量（高级用法）
- 🌐 支持多语言（中文、英文、日文、韩文）
- 📊 实时状态监控和进度显示
- 💾 **自动下载生成的视频**
- 📁 **智能文件夹整理**：按语言和章节自动组织文件
- 📊 **下载进度显示*- **输入模式选择**：
  - 📝 **多段文字模式**：输入多段文字内容（默认），支持动态增减输入框
  - 🎵 **多段音频模式**：输入多个音频URL，支持动态增减输入框
  - 🔧 **高级变量模式**：输入自定义JSON变量示下载进度和文件大小
- 📋 **视频管理**：查看已下载视频的详细信息
- 🖥️ 直观的图形界面
- ⚡ 命令行批量处理
- 🔧 灵活的参数配置
- 📁 **智能文件名格式**：`ai-{lang}-{chapter}-v{num}.mp4`

## ⚠️ 重要限制

**HeyGen模板必须支持动态输入变量**，否则某些功能可能无法正常工作：

- 🎵 **音频URL输入**：需要模板支持音频变量
- 📝 **文字内容输入**：需要模板支持文字变量
- 🔧 **自定义变量**：需要模板支持对应的变量名

### 如何解决

要使用完整的生成功能，你需要：

1. **使用支持变量的模板**：确保HeyGen模板配置了相应的输入变量
2. **检查模板变量**：使用`--list-vars`参数查看模板支持的变量
3. **提供正确的变量**：根据模板要求提供音频URL、文字或自定义变量

### 当前可用功能

- ✅ API连接测试
- ✅ 音频URL生成功能（如果模板支持）
- ✅ 文字生成功能（如果模板支持）
- ✅ 自定义变量生成功能（完全支持）
- ✅ 文件下载和管理
- ✅ 图形界面操作

## 安装依赖

```bash
pip install -r requirements_local.txt
```

## 配置API密钥

你有两种方式设置API密钥：

### 方式1：环境变量（推荐）

```bash
export HEYGEN_API_KEY="<YOUR_HEYGEN_API_KEY_HERE>"
```

### 方式2：.env.heygen 文件（可选）

为避免把明文密钥放入仓库，我们提供了一个示例文件 `.env.example` 或 `.env.heygen.example`，你可以复制并填入自己的 API 密钥：

```bash
cp .env.example .env.heygen
# 然后编辑 .env.heygen，把 <YOUR_HEYGEN_API_KEY_HERE> 替换为你自己的密钥
```

请不要将带有真实密钥的文件直接提交到版本库。

### 测试API连接

运行测试脚本验证配置：

```bash
python test_api.py
```

如果看到"✅ API连接成功！"说明配置正确。

## 使用方法

### 命令行方式

#### 基本用法

```bash
# 从音频URL生成
python local_heygen.py --audio-url "https://example.com/audio.mp3" --lang zh --chapter 1 --title "我的视频"

# 从文字内容生成
python local_heygen.py --text "你好，世界！" --lang zh --chapter 1 --title "文字视频"

# 使用自定义变量（高级）
python local_heygen.py --custom-vars '{"audio_url": "https://example.com/audio.mp3", "text": "自定义文字"}' --template-id "your-template-id"
```

#### 批量处理示例

```bash
# 使用批量任务文件进行批量生成
python local_heygen.py --batch-file batch_example.json --max-concurrent 3 --timeout 900
```

批量任务文件格式（JSON数组）：

```json
[
  {
    "audio_url": "https://example.com/audio1.mp3",
    "lang": "zh",
    "chapter": 1,
    "title": "第一章",
    "template_id": "your-template-id"
  },
  {
    "text": "第二章的内容",
    "lang": "zh", 
    "chapter": 2,
    "title": "第二章",
    "template_id": "your-template-id"
  }
]
```

## 📁 文件夹结构和视频管理

### 自动文件夹整理

生成的视频会自动按照以下结构整理：

```
videos/
├── zh/                    # 语言文件夹
│   ├── chapter_1/        # 章节文件夹
│   │   ├── ai-cn-1-v001.mp4
│   │   └── ai-cn-1-v002.mp4
│   └── chapter_2/
│       └── ai-cn-2-v003.mp4
├── en/
│   └── chapter_1/
│       └── ai-en-1-v004.mp4
└── ...
```

### 查看已下载视频

#### 命令行方式

```bash
# 列出所有已下载的视频
python3 local_heygen.py --list-videos
```

输出示例：
```
📁 已下载视频整理:

🌍 语言: zh
  📖 章节 1:
    🎬 ai-cn-1-v001.mp4 (45.2 MB)
       路径: videos/zh/chapter_1/ai-cn-1-v001.mp4

📊 统计: 共 1 个视频，总大小 45.2 MB
📂 视频存放目录: videos
```

#### 图形界面方式

在GUI中点击"查看已下载视频"按钮，可以：
- 查看所有已下载视频的详细信息
- 按语言和章节分类显示
- 显示文件大小和完整路径
- 一键打开视频存放文件夹

### 下载进度显示

下载过程中会显示实时进度：

```
💾 正在下载视频到 videos/zh/chapter_1/ai-cn-1-v001.mp4...
50.2%...75.8%...100%
✅ 下载完成！文件大小: 45.2 MB
```

````

#### 查看模板变量

```bash
# 列出模板支持的变量
python local_heygen.py --list-vars --template-id "your-template-id"
```

如果设置了环境变量或.env.heygen文件，API密钥会自动读取，无需每次输入。

### 参数说明

- `--api-key`: HeyGen API密钥（可选，如果已设置环境变量）
- `--audio-url`: 音频文件的URL（用于音频输入模式）
- `--text`: 文字内容（用于文字输入模式）
- `--custom-vars`: 自定义变量的JSON字符串（用于高级模板变量模式）
- `--batch-file`: 批量任务的JSON文件路径（用于批量处理）
- `--template-id`: HeyGen模板ID（可选，默认使用内置模板）
- `--lang`: 语言代码，默认"zh"
- `--chapter`: 章节号，默认1
- `--title`: 视频标题，默认"New Video"
- `--timeout`: 生成超时时间（秒），默认600秒（10分钟）
- `--max-concurrent`: 批量处理的最大并发数，默认2
- `--list-vars`: 列出指定模板支持的变量（需要提供--template-id）

**注意**：三种输入模式（音频、文字、自定义变量、批量文件）只能选择一种使用。

## 📁 文件名格式

生成的视频文件使用统一的命名格式：

```
ai-{lang}-{chapter}-v{num}.mp4
```

### 格式说明
- `ai-`：固定前缀，表示AI生成的内容
- `{lang}`：语言代码
  - `cn`：中文 (对应 zh)
  - `en`：英文 (对应 en)
  - `jp`：日文 (对应 ja)
  - `ko`：韩文 (对应 ko)
- `{chapter}`：章节号
- `v{num}`：素材序号（三位数字，从001开始递增）

### 示例
- `ai-cn-1-v001.mp4`：中文，第1章，第1个视频
- `ai-en-2-v005.mp4`：英文，第2章，第5个视频
- `ai-jp-3-v012.mp4`：日文，第3章，第12个视频

### 示例

#### 音频输入示例
```bash
python local_heygen.py --audio-url "https://example.com/audio.mp3" --lang zh --chapter 1
```

#### 文字输入示例
```bash
python local_heygen.py --text "欢迎来到我的频道！今天我们来学习Python编程。" --lang zh --chapter 1 --title "编程教程"
```

#### 自定义变量示例
```bash
# 先查看模板变量
python local_heygen.py --list-vars --template-id "abc123"

# 使用自定义变量生成
python local_heygen.py --custom-vars '{"audio_url": "https://example.com/audio.mp3", "subtitle": "我的字幕", "background": "blue"}' --template-id "abc123"
```

成功后会输出类似：
```
Success! Video saved as: ai-cn-1-v001.mp4
```

## 图形界面使用

运行GUI版本：

```bash
python gui_heygen.py
```

### GUI功能

- **输入模式选择**：
  - 🎵 **音频模式**：输入音频URL
  - 📝 **单段文字模式**：输入一段文字内容
  - � **批量文字模式**：输入多段文字，每行生成一个视频
  - �🔧 **高级变量模式**：输入自定义JSON变量

- **参数设置**：
  - 语言选择（zh/en/ja/ko）
  - 章节号设置（批量模式下自动递增）
  - 视频标题
  - 模板ID（可选）

- **批量生成特性**：
  - 每个视频独立进度跟踪
  - 最多3个并发生成
  - 实时显示每个视频的状态
  - 自动按章节编号

- **状态监控**：
  - 实时进度显示
  - 详细状态信息
  - 错误提示

### GUI使用步骤

1. **默认模式**：GUI启动后默认进入"多段文字"模式，显示3个文本输入框
2. 如需切换模式，可以选择其他输入模式：
   - **多段文字**：输入多段文字内容，支持增减输入框数量（默认）
   - **多段音频**：输入多个音频URL，支持增减输入框数量
   - **高级变量**：输入JSON格式的自定义变量

3. 根据选择的模式填写内容：
   - 多段文字模式：在每个文本框中输入一段文字内容
   - 多段音频模式：在每个输入框中输入一个音频URL
   - 高级变量模式：输入JSON格式的变量

4. **动态调整输入框数量**：
   - 点击"➕ 添加"按钮添加新的输入框
   - 点击"➖ 删除"按钮删除最后一个输入框
   - 至少保留1个输入框

5. 设置语言、章节、标题等参数
6. 点击"开始生成视频"
7. 等待生成完成：
   - 单个输入：显示单个进度条
   - 多个输入：为每个视频显示独立的进度条
8. 查看生成结果和状态信息

### 多段文字输入示例

在"多段文字"模式下，你可以在每个输入框中输入一段文字：

**输入框1：**
```
欢迎来到我们的课程第一讲
```

**输入框2：**
```
今天我们将学习Python基础知识
包括变量、数据类型和基本运算
```

**输入框3：**
```
第二讲我们继续学习控制流程
条件语句和循环结构
```

每个输入框的内容将生成一个独立的视频文件，自动递增章节号。

## 注意事项

- 需要有效的HeyGen API密钥
- 音频URL或文字内容必须有效且符合模板要求
- 自定义变量JSON必须是有效的JSON格式
- 视频生成可能需要几分钟时间
- 生成的视频会保存到当前目录

## 获取API密钥

在[HeyGen官网](https://app.heygen.com/settings/api-key)获取API密钥。

## 常见故障与排查

下面列出本地运行时常见的问题和可执行的排查/修复命令。

- 启动脚本（`启动视频生成器.command`）双击无反应或不可执行：
  - 确保脚本可执行：
    ```bash
    chmod +x 启动视频生成器.command
    ./启动视频生成器.command
    ```
  - 如果双击提示未受信任，打开“系统设置 → 隐私与安全”并允许运行，或用终端运行查看错误信息。

- 脚本指向了错误的 Python 路径或硬编码了 Python 版本：
  - 编辑 `启动视频生成器.command`，改为激活 `.venv` 或使用系统 `python3`；或直接运行：
    ```bash
    source .venv/bin/activate
    python gui_heygen.py
    ```
  - 检查 Python 路径与版本：
    ```bash
    which python3
    python3 --version
    ```

- 依赖安装失败（pip 报错、模块缺失）：
  - 使用 venv 并升级安装工具，再安装依赖：
    ```bash
    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install --upgrade pip setuptools wheel
    python -m pip install -r requirements_local.txt
    ```
  - 如果使用 Homebrew Python，确保 PATH 中优先使用 Homebrew 的 Python（通常在 `/opt/homebrew/bin` 或 `/usr/local/bin`）。

- 环境变量 `HEYGEN_API_KEY` 未生效或 API 验证失败：
  - 测试 API 连接：
    ```bash
    python test_api.py
    ```
  - 临时导出：
    ```bash
    export HEYGEN_API_KEY="your_key_here"
    ```
  - 或使用 `.env.heygen` 并在运行前加载：
    ```bash
    cp .env.example .env.heygen
    source .env.heygen
    ```

- HTTP/网络/代理问题（请求超时、连接被拒绝）：
  - 检查网络和代理设置，确认能访问 HeyGen API 域名。
  - 如果在公司网络，尝试使用个人热点或 VPN 排查防火墙。

- 生成超时或模板报错：
  - 增加超时时间（例如 `--timeout 1200`），或检查模板是否支持你传入的变量（使用 `--list-vars`）。

- 视频无法保存或权限错误：
  - 检查 `videos/` 目录权限并确保磁盘空间足够：
    ```bash
    ls -la videos || mkdir -p videos
    du -sh .
    df -h .
    chmod -R u+rw videos
    ```

- GUI 启动报错或窗口不显示：
  - 在终端运行 `python gui_heygen.py`，查看 traceback 并按提示安装缺失库。
  - 如果错误与 GUI 库（如 tkinter、PyQt）相关，安装相应系统依赖，例如 macOS 下可能需要安装 `tcl-tk`：
    ```bash
    brew install tcl-tk
    ```

- 日志与调试：
  - 在终端运行可获得实时日志，或将输出重定向到文件以便分析：
    ```bash
    ./启动视频生成器.command > ./app.log 2>&1
    tail -n 200 ./app.log
    ```

- Webhook / 本地服务器问题：
  - 如果使用 `webhook_server.py` 或本地回调，请确认端口可访问并且未被防火墙阻拦；在公网回调场景中，使用 ngrok 或类似工具做端口映射测试。

如果遇到具体错误（traceback 或日志），请把错误粘贴出来，我可以进一步根据错误给出精确修复步骤。
