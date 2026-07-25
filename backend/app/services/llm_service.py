"""LLM服务模块 —— 使用 LangChain ChatOpenAI"""

from langchain_openai import ChatOpenAI
from ..config import get_settings
import os

# 全局LLM实例
_llm_instance = None


def get_llm() -> ChatOpenAI:
    """
    获取 LLM 实例(单例模式)

    Returns:
        ChatOpenAI 实例（兼容 DeepSeek 等 OpenAI 格式的 API）
    """
    global _llm_instance

    if _llm_instance is None:
        settings = get_settings()

        # 优先从环境变量读取（兼容旧 .env 中的变量名）
        api_key = os.getenv("LLM_API_KEY") or settings.llm_api_key
        base_url = os.getenv("LLM_BASE_URL") or settings.llm_base_url
        model = os.getenv("LLM_MODEL_ID") or settings.llm_model

        _llm_instance = ChatOpenAI(
            model=model,
            api_key=api_key,
            base_url=base_url,
            temperature=settings.llm_temperature,
            streaming=True,
        )

        print(f"[OK] LLM service initialized")
        print(f"   Model: {model}")
        print(f"   Base URL: {base_url}")

    return _llm_instance


def reset_llm():
    """重置LLM实例(用于测试或重新配置)"""
    global _llm_instance
    _llm_instance = None
