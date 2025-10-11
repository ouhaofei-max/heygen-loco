# HeyGen 视频生成器

一个基于 HeyGen API 的图形化视频生成工具，支持多种输入方式和批量处理。

## 🚀 快速开始

### 环境要求
- Python 3.9+ 
- 支持的操作系统：macOS、Windows、Linux

### 安装步骤

1. **克隆仓库**
   ```bash
   git clone https://github.com/ouhaofei-max/heygen-loco.git
   cd heygen-loco
   ```

2. **安装依赖**
   ```bash
   pip install -r requirements.txt
   ```

3. **配置API密钥**
   
   创建 `.env.heygen` 文件：
   ```bash
   cp .env.heygen.example .env.heygen
   ```
   
   编辑 `.env.heygen` 文件，添加你的HeyGen API密钥：
   ```
   HEYGEN_API_KEY="your_api_key_here"
   ```

4. **启动程序**
   
   **macOS/Linux:**
   ```bash
   chmod +x 启动视频生成器.command
   ./启动视频生成器.command
   ```
   
   **或者直接运行Python脚本:**
   ```bash
   python3 gui_heygen.py
   ```

## ✨ 功能特性

### 🎯 输入模式
- **多段文字**：输入多段文字，自动生成对应视频
- **多段音频**：通过音频URL生成视频
- **高级变量**：使用JSON格式自定义参数

### ⚙️ 配置选项
- **语言支持**：中文、英文、日文、韩文
- **视频质量**：360p、480p、720p、1080p（根据API套餐）
- **预设配置**：dongshuo、shuhei、william等角色预设
- **自定义配置**：Avatar ID、Voice ID、模板ID等

### 🔐 API密钥管理
- **安全存储**：密钥掩码显示，防止泄露
- **实时更新**：支持运行时更改API密钥
- **状态显示**：直观显示API密钥配置状态

### 📊 监控功能
- **实时状态**：显示生成进度和状态信息
- **队列管理**：支持批量任务处理
- **错误处理**：友好的错误提示和解决建议

## 🔒 脱密使用

程序支持在没有API密钥的情况下启动，方便：
- 演示和展示
- 开发和测试
- 部署前验证

当未配置API密钥时，程序会显示友好提示，指导用户进行配置。

## 📁 项目结构

```
heygen-loco/
├── gui_heygen.py              # 主GUI程序
├── local_heygen.py            # HeyGen API调用模块
├── batch_generate.py          # 批量生成功能
├── download_queue.py          # 下载队列管理
├── worker.py                  # 工作线程
├── webhook_server.py          # Webhook服务
├── 启动视频生成器.command      # macOS启动脚本
├── requirements.txt           # Python依赖
├── .env.heygen.example        # 环境变量示例
└── README.md                  # 项目说明
```

## 🛠️ 开发说明

### 本地开发
```bash
# 安装开发依赖
pip install -r requirements_local.txt

# 运行测试
python3 -m pytest tests/

# 启动开发模式
python3 gui_heygen.py
```

### 环境变量
- `HEYGEN_API_KEY`: HeyGen API密钥
- `HEYGEN_API_PLAN`: API套餐类型 (free/pro/scale)
- `HEYGEN_GUI_STATUS_PATH`: 状态文件路径
- `HEYGEN_GUI_STATUS_HISTORY`: 状态历史条数

## 📝 使用说明

1. **启动程序**：双击启动脚本或运行Python文件
2. **配置API**：在API Key管理区域配置您的密钥
3. **选择模式**：选择输入模式（多段文字/音频/高级变量）
4. **输入内容**：根据选择的模式输入相应内容
5. **配置参数**：设置语言、质量、角色等参数
6. **开始生成**：点击生成按钮开始制作视频

## ⚠️ 注意事项

- 请保管好您的API密钥，不要分享给他人
- 生成视频需要网络连接和足够的API配额
- 视频文件将保存在配置的输出目录中
- 建议定期备份重要的配置和生成的视频

## 🤝 贡献

欢迎提交Issue和Pull Request来改进项目！

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。