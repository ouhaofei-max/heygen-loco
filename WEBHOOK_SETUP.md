# HeyGen Webhook — 本地开发与部署指南

本文档说明如何在本地运行并保护 HeyGen 的 webhook 回调端点，如何使用 cloudflared/ngrok 暴露到公网，并如何注册到 HeyGen（包含安全建议）。

快速概览
- 本地 webhook 服务： `webhook_server.py`（FastAPI），监听 `/heygen/webhook`。
- 本地测试脚本： `simulate_webhook_event.py`（可模拟 HeyGen 事件并触发下载）。
- 生产建议：把下载任务入队（Redis/RQ），并由 worker 处理（`worker.py`）。

运行与测试（本地）
1. 安装依赖（推荐使用项目虚拟环境）：
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. 初始化本地 DB（只需一次）
   ```bash
   python3 -c "import webhook_store; webhook_store.init_db()"
   ```

3. 设置 HeyGen 回调校验 secret（可选但强烈建议）
   把 HeyGen 返回的 endpoint secret 保存到环境变量：
   ```bash
   export HEYGEN_WEBHOOK_SECRET="whsec_tNJB--1MVU8NuOtCiRIvyA=="
   ```

4. 启动本地服务：
   ```bash
   # 使用虚拟环境里的 uvicorn
   .venv/bin/uvicorn webhook_server:app --host 0.0.0.0 --port 8000 &>/tmp/uvicorn_webhook.log &
   ```

5. 测试 OPTIONS（HeyGen 预检必须在 1s 内响应）
   ```bash
   curl -i -X OPTIONS http://localhost:8000/heygen/webhook
   # 期望返回 200
   ```

6. 本地模拟事件（测试下载/状态逻辑）
   ```bash
   # 可选：启动一个简单静态服务器作为可下载的文件
   mkdir -p test_assets; printf 'dummy' > test_assets/sample.bin; python3 -m http.server 8001 --directory test_assets &

   SAMPLE_VIDEO_URL=http://localhost:8001/sample.bin python3 simulate_webhook_event.py
   ```

暴露到公网（两种常见方式）
- cloudflared（推荐快速可用）
  ```bash
  # 安装（macOS Homebrew）
  brew install cloudflare/cloudflare/cloudflared
  # 运行 quick-tunnel（首次可能在日志中显示公网地址）
  /opt/homebrew/opt/cloudflared/bin/cloudflared tunnel --url http://localhost:8000
  ```

- ngrok（需注册并配置 authtoken）
  ```bash
  ngrok config add-authtoken <YOUR_AUTHTOKEN>
  ngrok http 8000
  ```

在 HeyGen 注册回调
- 使用 curl（替换 <YOUR_HEYGEN_API_KEY> 与 <PUBLIC_URL>）：
  ```bash
  curl --location 'https://api.heygen.com/v1/webhook/endpoint.add' \
    --header 'Content-Type: application/json' \
    --header 'X-Api-Key: <YOUR_HEYGEN_API_KEY>' \
    --data '{"url":"<PUBLIC_URL>/heygen/webhook","events":["avatar_video.success","avatar_video.fail"]}'
  ```

安全建议（必须）
- 使用 HTTPS（cloudflared/ngrok 提供），生产请使用自有域名与证书。
- 使用 HeyGen 返回的 `secret` 或自定义 header 做请求校验；设置 `HEYGEN_WEBHOOK_SECRET` 并确保 `webhook_server.py` 校验该 header。
- 不要在 webhook 请求的处理线程里直接下载大文件：把任务入队（Redis/RQ 或其他队列），由 worker 消费并处理。
- 日志与监控：记录原始 payload、处理状态、失败原因和重试次数。

运维建议
- 生产环境请使用 PostgreSQL 或其他可扩展数据库替代 SQLite。
- 使用 systemd / docker-compose / k8s 部署 cloudflared/nginx/uvicorn，配置自动重启与日志收集。

常见问题
- 如果 ngrok 报错需要 dev domain，请在 ngrok 仪表盘删除 dev domain 或使用 cloudflared 替代。
- 若想我帮你注册 endpoint 或配置 secret，请将 HEYGEN_API_KEY 或 secret 通过安全渠道提供（或在本地执行我给的命令）。

----
文件位置：
- webhook 服务： `webhook_server.py`
- 本地模拟： `simulate_webhook_event.py`
- worker（RQ）： `worker.py`
- 数据库： `webhook_events.db`（SQLite，开发用）

如果需要，我可以把这套流程打包成 `docker-compose` (uvicorn + redis + cloudflared) 并提交到仓库，便于在任何主机上快速部署。
