"""FastAPI 依赖 —— 数据库会话、认证用户"""

from typing import Optional, AsyncGenerator

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..services.db_service import get_session
from ..services.auth_service import decode_access_token
from ..models.db_models import User

# OAuth2 密码流 —— /api/auth/login 是获取 token 的端点
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")
# 可选认证 —— 不传 token 也不报错
oauth2_scheme_optional = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """获取数据库会话（请求级别，自动关闭）"""
    session = await get_session()
    try:
        yield session
    finally:
        await session.close()


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    session: AsyncSession = Depends(get_db),
) -> User:
    """从 JWT Token 获取当前用户（必须登录，否则 401）"""
    payload = decode_access_token(token)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="登录已过期，请重新登录",
            headers={"WWW-Authenticate": "Bearer"},
        )

    username: str | None = payload.get("sub")
    if username is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="令牌无效，请重新登录",
            headers={"WWW-Authenticate": "Bearer"},
        )

    result = await session.execute(select(User).where(User.username == username))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户不存在",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


async def get_optional_user(
    token: Optional[str] = Depends(oauth2_scheme_optional),
    session: AsyncSession = Depends(get_db),
) -> Optional[User]:
    """可选认证 —— 未登录返回 None，不报错"""
    if token is None:
        return None
    try:
        return await get_current_user(token=token, session=session)
    except HTTPException:
        return None
