# Japan Train Trip Planner API

基于 FastAPI 的日本电车旅行规划 API（默认连接 DeepSeek，OpenAI 兼容）＋ 前端单页 LP。

## 当前完成度
- 行程生成：`/travel/plan`（LLM），附带 Rail Pass & 预算建议。
- 日次局部再生成：`/travel/regenerate_day`，指定 day_index + 用户指示，保持其他天不变。
- 认证：注册/登录/JWT `/auth/register|login|me`。
- 旅程保存与分享：`POST /trips`（可绑定 user_id），公开查看 `/trips/{share_id}`，个人列表 `/me/trips`。
- 前端：Tailwind 单页（Hero/特徴/使い方/FAQ），登录模态＋旅程保存/分享 UI，Rail Pass 卡片，日次调优模态；轻量滚动/悬浮动画。
- 数据库：开发默认 SQLite，docker-compose 下使用 PostgreSQL。

## 技术栈
- Backend: FastAPI, SQLModel, JWT, passlib, python-jose, DeepSeek (OpenAI compatible)
- DB: SQLite（dev）/ PostgreSQL（docker-compose）
- Frontend: 静态 HTML + Tailwind + 原生 JS
- Infra: Dockerfile, docker-compose

## 功能清单
- 旅程生成 + Rail Pass 建议（规则）。
- 日次部分再生成（保持其他天，指定日重写）。
- 用户认证（JWT）+ 旅程保存/分享/个人列表。
- 共享链接生成（share_id）。
- 旅程保存后可复制分享链接；前端显示 Rail Pass 卡片与行程卡片。

## 环境准备（本地 venv）
1. 创建虚拟环境（Linux/macOS）：
   ```bash
   python -m venv venv
   source venv/bin/activate
   ```
   Windows：
   ```powershell
   python -m venv venv
   .\venv\Scripts\activate
   ```
2. 安装依赖：
   ```bash
   pip install -r requirements.txt
   ```
3. 配置环境变量：
   ```bash
   cp .env.example .env
   # 编辑 .env 填入 DEEPSEEK_API_KEY（必填），JWT_SECRET_KEY/DATABASE_URL 可按需调整
   ```

## 运行（本地）
```bash
uvicorn app.main:app --reload
```
打开文档：<http://127.0.0.1:8000/docs>

前端静态页（开发预览）：
```bash
python -m http.server 4173 -d frontend
# 浏览器打开 http://127.0.0.1:4173
```

### LLM 设置
- 只使用 DeepSeek：设置 `DEEPSEEK_API_KEY`（可自定义 `DEEPSEEK_BASE_URL` / `DEEPSEEK_MODEL`）。

### 认证与旅程保存
- 注册：`POST /auth/register`（email + password），登录：`POST /auth/login` 返回 JWT。
- 当前用户：`GET /auth/me`（Bearer JWT）。
- 保存旅程：`POST /trips`（可携 JWT 绑定 user_id，返回 share_id）。
- 公开查看：`GET /trips/{share_id}`，本人列表：`GET /me/trips`（需 JWT）。
- 日次再生成：`POST /travel/regenerate_day`（传入 trip_json、day_index、user_instruction，返回更新后的行程）。

### 运行示例（调用生成）
```bash
curl -X POST http://127.0.0.1:8000/travel/plan \
  -H "Content-Type: application/json" \
  -d '{"user_input": "从东京出发去关西玩5天，预算15万日元，喜欢温泉和美食", "lang": "ja"}'
```

## Docker 运行（PostgreSQL）
```bash
docker-compose up --build
```
默认会启动 api(8000) + postgres(5432)，可通过环境变量覆盖 `DEEPSEEK_API_KEY` / `JWT_SECRET_KEY` / `DATABASE_URL`。

## 开发体验
- 前端（静态）：`python -m http.server 4173 -d frontend` → 打开 `http://127.0.0.1:4173`
- 测试：`pip install -r requirements.txt` 后 `pytest`（LLM 已 mock，使用内存 SQLite；`psycopg2-binary` 已包含）

## 截图
> TODO: 放置前端页面截图（例如 docs/screenshot-hero.png）

## 项目结构（概要）
- `app/`：FastAPI 入口与路由（travel/auth/trips）、服务（llm/rail_pass）、DB 会话、模型与模式。
- `frontend/`：静态单页（Tailwind + JS），包含行程生成、保存/分享、日次再生成 UI。
- `tests/`：API 与服务测试（使用 TestClient + 内存 SQLite + LLM mock）。
- `docker-compose.yml` / `Dockerfile`：本地容器化（api + postgres）。

## 已知待办 / 展望
- 多语言 UI/i18n（已预留 lang 参数，但文案未全部键值化）
- 更完善的动画/交互与响应式优化
- 部署到 PaaS（Render/Fly.io 等）示例流水线

## 测试
```bash
pytest
```
