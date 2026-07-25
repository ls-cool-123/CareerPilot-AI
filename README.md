# CareerPilot AI - 智能求职助手

基于 **LangGraph** 的多智能体 AI 求职助手，支持简历优化、JD 分析、GitHub 项目分析、岗位匹配和模拟面试。

## 功能特点

- 🤖 **多智能体协作**: 基于 LangGraph StateGraph 编排，支持条件路由和并行执行
- 📄 **简历分析**: PDF 上传 → 自动解析 → 技能提取 → ATS 评分 → 优化建议
- 📋 **JD 分析**: 技术栈拆解 → 技能权重打分 → 学习建议
- 🔗 **GitHub 评估**: 通过 MCP 协议调用 GitHub API → 项目分析 → 面试风险评估
- 🎯 **岗位匹配**: 技能覆盖率 → 匹配度计算 → 缺失技能 → 推荐结论
- 💬 **模拟面试**: 技术问 + 项目深挖 + 八股 + 行为面试 + 追问机制
- ⚡ **流式输出**: SSE 实时推送分析进度

## 技术栈

### 后端
- **框架**: LangGraph + LangChain + LangChain-OpenAI
- **API**: FastAPI + SSE Streaming
- **MCP**: GitHub MCP Server (via `langchain-mcp-adapters`)
- **LLM**: 支持 OpenAI 兼容 API（DeepSeek、GPT 等）
- **PDF**: PyPDF2

### 前端
- **框架**: Vue 3 + TypeScript
- **构建工具**: Vite
- **UI**: Ant Design Vue
- **HTTP**: Axios

## 项目结构

```
helloagents-trip-planner/
├── backend/
│   ├── app/
│   │   ├── agents/                # LangGraph Agent 定义
│   │   │   ├── state.py           # CareerState TypedDict
│   │   │   ├── coordinator.py     # 主编排图（路由 + 条件判断）
│   │   │   ├── resume_agent.py    # 简历分析节点
│   │   │   ├── jd_agent.py        # JD 分析节点
│   │   │   ├── github_agent.py    # GitHub 分析节点（含 MCP 工具）
│   │   │   ├── match_agent.py     # 岗位匹配节点
│   │   │   └── interview_agent.py # 模拟面试节点
│   │   ├── prompts/               # 外部 Prompt 文件（每 Agent 一个）
│   │   ├── tools/                 # MCP 工具适配
│   │   │   └── github_tools.py    # GitHub MCP → LangChain Tool
│   │   ├── api/                   # FastAPI 路由
│   │   │   ├── main.py
│   │   │   └── routes/
│   │   │       ├── career.py      # 主分析端点（流式 + 同步）
│   │   │       └── upload.py      # PDF 上传
│   │   ├── models/schemas.py      # Pydantic 模型
│   │   ├── services/              # 服务层
│   │   │   ├── llm_service.py     # ChatOpenAI 单例
│   │   │   └── pdf_service.py     # PDF 文本提取
│   │   └── config.py              # 配置管理
│   ├── requirements.txt
│   └── run.py
├── frontend/
│   ├── src/
│   │   ├── views/
│   │   │   ├── Home.vue           # 主页：输入表单 + 流式输出
│   │   │   └── Result.vue         # 结果页：Tab 切换展示各 Agent 结果
│   │   ├── services/api.ts        # API 客户端
│   │   └── types/index.ts         # TypeScript 类型
│   ├── package.json
│   └── vite.config.ts
└── README.md
```

## 快速开始

### 前提条件

- Python 3.10+
- Node.js 18+
- LLM API Key（DeepSeek 或 OpenAI 兼容）
- GitHub Personal Access Token（可选，用于 GitHub 分析功能）

### 后端安装

```bash
cd backend

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env 填入 LLM_API_KEY 和 GITHUB_TOKEN

# 启动
python run.py
```

### 前端安装

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

访问 `http://localhost:5173`

## 使用指南

1. 在首页选择分析模式（全面分析 / 简历分析 / JD分析 / GitHub / 岗位匹配）
2. 上传 PDF 简历、粘贴 JD、或输入 GitHub URL
3. 点击"开始分析"
4. 系统根据输入自动路由到对应 Agent，实时显示进度
5. 分析完成后跳转结果页，通过 Tab 查看各 Agent 的输出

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
- `POST /api/career/analyze` - 流式分析（SSE）
- `POST /api/career/analyze/sync` - 同步分析（JSON）
- `POST /api/upload/resume` - PDF 上传解析
- `GET /health` - 健康检查
