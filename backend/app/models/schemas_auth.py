"""认证相关 Pydantic 模型"""

from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, Field, EmailStr


class RegisterRequest(BaseModel):
    """用户注册请求"""
    username: str = Field(..., min_length=3, max_length=50, description="用户名")
    email: str = Field(..., description="邮箱地址")
    password: str = Field(..., min_length=6, max_length=100, description="密码")


class LoginRequest(BaseModel):
    """用户登录请求"""
    username: str = Field(..., description="用户名")
    password: str = Field(..., description="密码")


class TokenResponse(BaseModel):
    """JWT Token 响应"""
    access_token: str = Field(..., description="访问令牌")
    token_type: str = Field(default="bearer", description="令牌类型")
    username: str = Field(..., description="用户名")


class UserResponse(BaseModel):
    """用户信息响应"""
    id: int
    username: str
    email: str
    created_at: datetime


class HistoryItem(BaseModel):
    """历史记录摘要（列表用）"""
    id: int
    title: str
    created_at: str  # ISO 格式字符串
    has_match: bool = Field(default=False, description="是否包含岗位匹配")
    match_score: Optional[int] = Field(default=None, description="匹配分数")


class HistoryListResponse(BaseModel):
    """历史记录列表响应"""
    total: int
    items: List[HistoryItem]


class HistoryDetailResponse(BaseModel):
    """历史记录详情"""
    id: int
    title: str
    input_info: dict
    result_data: dict
    created_at: str
