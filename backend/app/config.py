"""配置管理模块"""

import os
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()


class Settings(BaseSettings):
    """应用配置"""

    # 应用基本配置
    app_name: str = "CareerPilot AI"
    app_version: str = "1.0.0"
    debug: bool = False

    # 服务器配置
    host: str = "0.0.0.0"
    port: int = 8000

    # CORS配置
    cors_origins: str = "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173,http://127.0.0.1:3000"

    # LLM配置 (DeepSeek 兼容 OpenAI API)
    llm_api_key: str = ""
    llm_base_url: str = "https://api.deepseek.com/v1"
    llm_model: str = "deepseek-chat"
    llm_temperature: float = 0.1

    # GitHub 配置
    github_token: str = ""

    # Redis 配置
    redis_url: str = "redis://localhost:6379/0"

    # PostgreSQL 配置
    db_host: str = "localhost"
    db_port: int = 5432
    db_user: str = "careerpilot"
    db_password: str = "careerpilot"
    db_name: str = "careerpilot"

    # JWT 配置
    jwt_secret_key: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440  # 24 小时

    # PDF 上传配置
    pdf_max_size_mb: int = 10

    # 日志配置
    log_level: str = "INFO"

    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"

    @property
    def database_url(self) -> str:
        """获取异步数据库连接 URL"""
        return f"postgresql+asyncpg://{self.db_user}:{self.db_password}@{self.db_host}:{self.db_port}/{self.db_name}"

    def get_cors_origins_list(self) -> List[str]:
        """获取CORS origins列表"""
        return [origin.strip() for origin in self.cors_origins.split(',')]


# 创建全局配置实例
settings = Settings()


def get_settings() -> Settings:
    """获取配置实例"""
    return settings


def validate_config():
    """验证配置是否完整"""
    errors = []
    warnings = []

    llm_key = os.getenv("LLM_API_KEY") or settings.llm_api_key
    if not llm_key:
        errors.append("LLM_API_KEY未配置")

    if not settings.github_token:
        warnings.append("GITHUB_TOKEN未配置,GitHub分析功能可能无法使用")

    if errors:
        error_msg = "配置错误:\n" + "\n".join(f"  - {e}" for e in errors)
        raise ValueError(error_msg)

    if warnings:
        print("\n[WARN] Config warnings:")
        for w in warnings:
            print(f"  - {w}")

    return True


def print_config():
    """打印当前配置(隐藏敏感信息)"""
    print(f"应用名称: {settings.app_name}")
    print(f"版本: {settings.app_version}")
    print(f"服务器: {settings.host}:{settings.port}")

    llm_key = os.getenv("LLM_API_KEY") or settings.llm_api_key
    print(f"LLM API Key: {'已配置' if llm_key else '未配置'}")
    print(f"LLM Base URL: {os.getenv('LLM_BASE_URL') or settings.llm_base_url}")
    print(f"LLM Model: {os.getenv('LLM_MODEL') or settings.llm_model}")
    print(f"GitHub Token: {'已配置' if settings.github_token else '未配置'}")
    print(f"日志级别: {settings.log_level}")
