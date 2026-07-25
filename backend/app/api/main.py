"""FastAPI 主应用

应用入口 —— 负责创建 FastAPI 实例、注册中间件和路由、生命周期管理。
通过 `uvicorn app.api.main:app` 启动。
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from ..config import get_settings, validate_config, print_config
from ..services.redis_service import get_redis, close_redis
from ..services.db_service import init_db, close_db
from .routes import career, auth, history

# ========== 配置 ==========

# 获取全局配置单例（读取 .env / 环境变量）
settings = get_settings()

# ========== 创建应用 ==========

app = FastAPI(
    title=settings.app_name,          # "CareerPilot AI"
    version=settings.app_version,     # 从 .env 读取
    description="基于 LangGraph 的智能求职助手 API",
    docs_url="/docs",                 # Swagger UI 地址
    redoc_url="/redoc",               # ReDoc 地址
)

# ========== CORS 中间件 ==========
# 允许前端跨域访问（开发时前后端可能在不同端口）

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.get_cors_origins_list(),  # 从 .env 的 CORS_ORIGINS 解析
    allow_credentials=True,                           # 允许携带 cookie
    allow_methods=["*"],                              # 允许所有 HTTP 方法
    allow_headers=["*"],                              # 允许所有请求头
)

# ========== 注册路由 ==========
# 所有业务 API 统一挂载在 /api 前缀下
# 路由文件位于 routes/ 目录，按业务模块拆分

app.include_router(career.router, prefix="/api")   # 主分析 API（流式 + 同步）
app.include_router(auth.router, prefix="/api")    # 用户认证（注册 / 登录 / 我的）
app.include_router(history.router, prefix="/api") # 分析历史（列表 / 详情 / 删除）


# ========== 生命周期事件 ==========


@app.on_event("startup")
async def startup_event():
    """应用启动时执行：打印信息、验证配置"""
    print("\n" + "=" * 60)
    print(f"  {settings.app_name} v{settings.app_version}")
    print("=" * 60)

    # 打印当前配置（隐藏敏感信息）
    print_config()

    # 验证必要配置项（LLM_API_KEY、GITHUB_TOKEN 等）
    # 验证失败会抛出异常，阻止应用启动
    try:
        validate_config()
        print("\n[OK] Config validation passed")
    except ValueError as e:
        print(f"\n[ERROR] Config validation failed:\n{e}")
        print("\nPlease check your .env file")
        raise

    # 初始化 Redis 连接（非关键，失败不阻止启动）
    try:
        await get_redis()
    except Exception as e:
        print(f"\n[WARN] Redis connection failed (app will run without cache): {e}")

    # 初始化数据库连接（非关键，失败不阻止启动）
    try:
        await init_db()
    except Exception as e:
        print(f"\n[WARN] Database connection failed (app will run without persistence): {e}")

    print("\n" + "=" * 60)
    print("  API docs: http://localhost:8000/docs")
    print("=" * 60 + "\n")


@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭时执行：清理资源"""
    print("\n" + "=" * 60)
    print("  Application shutting down...")

    # 关闭数据库和 Redis 连接
    await close_db()
    await close_redis()

    print("=" * 60 + "\n")


# ========== 基础端点 ==========


@app.get("/")
async def root():
    """根路径 —— 返回应用基本信息"""
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health")
async def health():
    """健康检查端点 —— 供外部监控/负载均衡探测"""
    return {
        "status": "healthy",
        "service": settings.app_name,
        "version": settings.app_version,
    }


# ========== 直接启动 ==========
# `python main.py` 时以开发模式启动（reload=True）
# 生产环境应使用 `uvicorn app.api.main:app`（不带 reload）

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.api.main:app",
        host=settings.host,
        port=settings.port,
        reload=True,  # 开发模式：文件变更自动重启
    )
