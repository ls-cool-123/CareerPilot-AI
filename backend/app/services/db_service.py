"""数据库连接服务 —— 全局 SQLAlchemy 异步引擎单例 + 会话管理

使用示例:
    from app.services.db_service import get_session, init_db, close_db

    async with await get_session() as session:
        result = await session.execute(select(User))
"""

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.ext.asyncio import AsyncEngine

from ..config import get_settings

_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


def _get_engine() -> AsyncEngine:
    """获取或创建异步引擎（模块级单例）"""
    global _engine
    if _engine is None:
        settings = get_settings()
        _engine = create_async_engine(
            settings.database_url,
            echo=False,
            pool_size=10,
            max_overflow=20,
        )
    return _engine


def _get_session_factory() -> async_sessionmaker[AsyncSession]:
    """获取会话工厂"""
    global _session_factory
    if _session_factory is None:
        _session_factory = async_sessionmaker(
            _get_engine(),
            class_=AsyncSession,
            expire_on_commit=False,
        )
    return _session_factory


async def get_session() -> AsyncSession:
    """创建一个新的异步数据库会话

    调用方负责关闭会话，推荐用法:
        async with await get_session() as session:
            ...
    """
    factory = _get_session_factory()
    return factory()


async def init_db():
    """初始化数据库 —— 自动创建所有 ORM 模型对应的表

    在应用启动时调用，表不存在则创建，已存在则跳过。
    """
    from ..models.db_models import Base

    engine = _get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    settings = get_settings()
    print(f"[OK] Database connected: postgresql://{settings.db_user}@{settings.db_host}:{settings.db_port}/{settings.db_name}")


async def close_db():
    """关闭数据库连接池"""
    global _engine, _session_factory
    if _engine:
        await _engine.dispose()
        _engine = None
        _session_factory = None
        print("[OK] Database connection closed")
