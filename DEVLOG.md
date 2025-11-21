## Dev Log (2025-11-21)

### 当前状态
- 前端：`frontend/index.html` + `frontend/main.js`（Tailwind CDN）。API 目标为 `http://127.0.0.1:8000/travel/plan`，`USE_MOCK_ONLY=false`，`FALLBACK_TO_MOCK_ON_ERROR=true`。新增登录/注册模态、行程保存/分享、Rail Pass アドバイスカード、日次調整モーダル（`/travel/regenerate_day` を叩く）。
- 后端：`/travel/plan` 只走 DeepSeek LLM；Rail Pass 建议由 `rail_pass_advisor` 注入；`/travel/regenerate_day` 允许指定 day_index 重新生成；认证 `/auth/*`；旅程保存 `/trips`、公开 `/trips/{share_id}`、本人一覧 `/me/trips`。SQLite + SQLModel，JWT（HS256）。
- 配置：`.env` 需 `DEEPSEEK_API_KEY`，可选 `JWT_SECRET_KEY`（默认 dev 值）、`DATABASE_URL`（默认 sqlite:///./app.db）。不要把 `.env` 提交远程（包含密钥）。

### 启动指令
- 后端（仓库根）：`uvicorn app.main:app --reload`
- 前端（静态）：`python3 -m http.server 4173 -d frontend` 然后浏览器打开 `http://127.0.0.1:4173`
- Docker（api+postgres）：`docker-compose up --build`

### 操作提示
- 要切回示例 mock：`frontend/main.js` 将 `USE_MOCK_ONLY` 设为 `true`。
- 如果前端换域名/端口，更新 `.env` 中的 `CORS_ALLOW_ORIGINS`（或 `app/config.py` 默认）并重启；同时调整 `API_ENDPOINT` 为完整 URL。
- 如需干净部署，设置强随机的 `JWT_SECRET_KEY`，并考虑将 DB 切到 Postgres。

### 待办/想法
- 深度优化：如 LLM 仍慢，可考虑流式返回或更短超时时间并在前端展示进度。
- 前端：增加“超时/重试”提示或按钮，当前只显示“生成中…”直到超时。
