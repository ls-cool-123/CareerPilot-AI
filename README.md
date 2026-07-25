# CareerPilot AI - 智能求职助手

基于 **LangGraph** 的多智能体 AI 求职助手，支持简历优化、JD 分析、GitHub 项目分析、岗位匹配和模拟面试。

## 功能特点

- 🤖 **多智能体协作**: 基于 LangGraph StateGraph 编排，支持条件路由和并行执行
- 📄 **简历分析**: PDF 上传 → 自动解析 → 技能提取 → ATS 评分 → 优化建议
- 📋 **JD 分析**: 技术栈拆解 → 技能权重打分 → 学习建议
- 🔗 **GitHub 评估**: 通过 MCP 协议调用 GitHub API → 项目分析 → 面试风险评估
- 🎯 **岗位匹配**: 技能覆盖率 → 匹配度计算 → 缺失技能 → 推荐结论
- 💬 **模拟面试**: 技术问 + 项目深挖 + 八股 + 行为面试 + 追问机制
- 👤 **用户系统**: 注册/登录 → JWT Token 认证 → 分析历史记录
- 📊 **分析历史**: 自动保存每次分析（含原始输入和完整结果），支持回看和删除
- ⚡ **流式输出**: SSE 实时推送分析进度

## 技术栈

### 后端
- **框架**: LangGraph + LangChain + LangChain-OpenAI
- **API**: FastAPI + SSE Streaming
- **MCP**: GitHub MCP Server (via `langchain-mcp-adapters`)
- **LLM**: 支持 OpenAI 兼容 API（DeepSeek、GPT 等）
- **缓存**: Redis 7（分析结果缓存，24h 过期）
- **数据库**: PostgreSQL 16（用户系统 + 分析历史）
- **ORM**: SQLAlchemy 2.0 (async) + asyncpg
- **认证**: bcrypt 密码哈希 + python-jose JWT
- **PDF**: PyPDF2

### 前端
- **框架**: Vue 3 + TypeScript
- **构建工具**: Vite
- **UI**: Ant Design Vue
- **HTTP**: Axios（JWT 拦截器自动附加 Token）

### 基础设施
- **容器化**: Docker Compose（一键启动全部服务）
- **网络**: 独立 bridge 网络（服务间 DNS 通信）

## 项目结构

```
CareerPilotAI/
├── docker-compose.yml               # Docker 编排（Redis + PostgreSQL + 前后端）
├── .env                             # 容器项目名（COMPOSE_PROJECT_NAME）
├── backend/
│   ├── Dockerfile
│   ├── .env                         # 敏感配置（LLM Key、JWT 密钥、数据库密码）
│   ├── .env.example                 # 配置模板（可提交到 Git）
│   ├── requirements.txt
│   ├── run.py
│   └── app/
│       ├── config.py                # 全局配置管理（pydantic-settings）
│       ├── agents/                  # LangGraph Agent 定义
│       │   ├── state.py             # CareerState TypedDict
│       │   ├── coordinator.py       # 主编排图（路由 + 条件判断）
│       │   ├── resume_agent.py      # 简历分析节点
│       │   ├── jd_agent.py          # JD 分析节点
│       │   ├── github_agent.py      # GitHub 分析节点（MCP 工具调用 + 数据清洗）
│       │   ├── match_agent.py       # 岗位匹配节点
│       │   ├── interview_agent.py   # 模拟面试节点
│       │   └── prompt_loader.py     # Prompt 文件加载器
│       ├── prompts/                 # 外部 Prompt 模板（每 Agent 一个 .txt）
│       ├── tools/                   # MCP 工具适配
│       │   └── github_tools.py      # GitHub MCP → LangChain Tool
│       ├── models/                  # 数据模型
│       │   ├── schemas.py           # 响应 Pydantic 模型
│       │   ├── schemas_auth.py      # 认证 Pydantic 模型（注册/登录/历史）
│       │   └── db_models.py         # SQLAlchemy ORM 模型（User + AnalysisHistory）
│       ├── services/                # 服务层
│       │   ├── llm_service.py       # ChatOpenAI 单例
│       │   ├── pdf_service.py       # PDF 文本提取
│       │   ├── redis_service.py     # Redis 缓存服务（连接池 + 单例）
│       │   ├── db_service.py        # PostgreSQL 数据库服务（连接池 + 单例）
│       │   └── auth_service.py      # 认证服务（bcrypt 哈希 + JWT 签发/验证）
│       └── api/                     # FastAPI 路由
│           ├── main.py              # 应用入口（生命周期：初始化/关闭 DB 和 Redis）
│           ├── deps.py              # 依赖注入（get_db / get_current_user）
│           └── routes/
│               ├── career.py        # 主分析端点（流式 SSE + 同步 JSON）
│               ├── auth.py          # 用户认证（注册/登录/个人信息）
│               └── history.py       # 分析历史（列表/详情/删除）
├── frontend/
│   ├── Dockerfile
│   ├── .env                         # Vite 环境变量
│   ├── .env.example
│   ├── package.json
│   ├── vite.config.ts               # Vite 配置 + API 代理
│   └── src/
│       ├── App.vue                  # 根组件（Header：登录状态 + 导航）
│       ├── main.ts                  # Vue 路由入口
│       ├── views/
│       │   ├── Home.vue             # 主页：输入表单 + 流式输出
│       │   ├── Result.vue           # 结果页：Tab 切换展示各 Agent 结果
│       │   ├── Login.vue            # 登录/注册页（Tab 切换）
│       │   └── History.vue          # 历史记录页（分页 + 详情弹窗）
│       ├── services/api.ts          # API 客户端（Axios + JWT 拦截器）
│       └── types/index.ts           # TypeScript 类型定义
└── .gitignore
```

## 快速开始

### 方式一：Docker Compose（推荐）

一条命令启动全部服务（Redis + PostgreSQL + 后端 + 前端）：

```bash
# 1. 配置环境变量
cp backend/.env.example backend/.env
# 编辑 backend/.env，填入 LLM_API_KEY、GITHUB_TOKEN 等

# 2. 拉取镜像并启动
docker-compose up -d

# 3. 查看运行状态
docker-compose ps

# 4. 查看日志
docker-compose logs -f
```

服务端口：
- 前端：`http://localhost:8080`
- 后端 API：`http://localhost:8000`
- API 文档：`http://localhost:8000/docs`

停止服务（保留数据）：

```bash
docker-compose down
```

停止并删除数据卷（⚠️ 清空 Redis 缓存和数据库）：

```bash
docker-compose down -v
```

### Docker 服务说明

| 服务 | 镜像 | 端口 | 用途 |
|------|------|------|------|
| **backend** | 本地构建 (Dockerfile) | 8000 | FastAPI 应用 |
| **frontend** | 本地构建 (Dockerfile) | 8080 | Nginx 静态文件 + API 反向代理 |
| **redis** | `redis:7-alpine` | 6379 | 分析结果缓存（AOF 持久化，24h TTL） |
| **postgres** | `postgres:16-alpine` | 5432 | 用户数据 + 分析历史记录 |

### Redis

- **作用**: 缓存分析结果，相同输入 24h 内秒级返回，避免重复消耗 LLM Token
- **持久化**: AOF (appendonly yes)，容器重启不丢数据
- **数据卷**: `redis-data` 挂载到宿主机
- **健康检查**: `redis-cli ping`，10s 间隔

### PostgreSQL

- **作用**: 存储用户账号（注册/登录）和分析历史记录
- **数据库**: `careerpilot`，用户 `careerpilot`
- **数据卷**: `postgres-data` 挂载到宿主机，数据持久化
- **健康检查**: `pg_isready -U careerpilot`，10s 间隔
- **ORM**: SQLAlchemy 2.0 async + asyncpg，启动时自动建表（`create_all`）

关键数据表：

| 表名 | 说明 |
|------|------|
| `users` | id, username(唯一), email(唯一), hashed_password, created_at |
| `analysis_histories` | id, user_id(FK), title, input_info(JSONB), result_data(JSONB), created_at |

> **注意**: 生产环境务必修改 `POSTGRES_PASSWORD` 和 `backend/.env` 中的 JWT 密钥。

### 方式二：本地手动启动

**前提条件**

- Python 3.10+
- Node.js 18+
- Docker Desktop（运行 Redis 和 PostgreSQL 容器）
- LLM API Key（DeepSeek 或 OpenAI 兼容）
- GitHub Personal Access Token（可选，用于 GitHub 分析功能）

**启动基础设施**

```bash
# 只启动 Redis 和 PostgreSQL（前后端手动跑）
docker-compose up -d redis postgres
```

**后端**

```bash
cd backend

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env 填入 LLM_API_KEY、DB_HOST=localhost 等

# 启动
python run.py
```

**前端**

```bash
cd frontend

npm install
npm run dev
```

访问 `http://localhost:5173`

## 使用指南

1. **注册/登录** — 点击右上角"登录"按钮，创建账号
2. **输入分析材料** — 上传 PDF 简历、粘贴 JD、或输入 GitHub URL
3. **开始分析** — 系统根据输入自动路由到对应 Agent，实时显示进度
4. **查看结果** — 分析完成后通过 Tab 查看各 Agent 的详细输出
5. **历史回顾** — 进入"分析历史"页面，查看过往每次分析的原始输入和完整结果

> 未登录用户也可以使用分析功能，但不会保存历史记录。

## Agent 工作流

```
用户输入 → check_inputs（纯逻辑判断）
               │
      ┌────────┼────────┐
      │        │        │
   简历分析  JD分析  GitHub分析    ← 三者可并行
      │        │        │
      └────────┼────────┘
               │
        resume+JD都有？
        ┌──────┴──────┐
        │ 是          │ 否
     岗位匹配       汇总输出
        │
    需要面试？
    ┌──┴──┐
 模拟面试  汇总输出
```

## API 文档

启动后端后访问 `http://localhost:8000/docs`

主要端点：

### 分析
- `POST /api/career/analyze` — 流式分析（SSE）
- `POST /api/career/analyze/sync` — 同步分析（JSON）

### 认证
- `POST /api/auth/register` — 注册
- `POST /api/auth/login` — 登录（返回 JWT Token）
- `GET /api/auth/me` — 当前用户信息（需要 Token）

### 历史
- `GET /api/history` — 分析历史列表（分页，需要 Token）
- `GET /api/history/{id}` — 历史详情（需要 Token）
- `DELETE /api/history/{id}` — 删除记录（需要 Token）

### 其他
- `GET /health` — 健康检查
