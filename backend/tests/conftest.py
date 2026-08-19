"""DeepEval 全局配置 —— 用项目 DeepSeek API 做评估裁判"""
import os
import sys
import pytest

# 确保 backend 在 Python 路径中
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# 从项目根目录加载 .env
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.deepseek.com/v1")
LLM_MODEL = os.getenv("LLM_MODEL", "deepseek-chat")

# ---- DeepEval 评估模型 ----
# DeepSeek API 不支持 log_probs，而 GEval 内部会调用 generate_raw_response
# 需要 log_probs。通过子类化让 generate_raw_response 抛异常，
# DeepEval 收到异常后自动走 schema-based fallback 路径（不需要 log_probs）
from deepeval.models.llms.openai_model import GPTModel
from deepeval.errors import DeepEvalError


class DeepSeekEvalModel(GPTModel):
    """GPTModel 子类，绕过 log_probs 限制"""

    def generate_raw_response(self, _prompt, _top_logprobs=5):
        raise DeepEvalError("DeepSeek 不支持 log_probs，走 schema fallback")

    async def a_generate_raw_response(self, _prompt, _top_logprobs=5):
        raise DeepEvalError("DeepSeek 不支持 log_probs，走 schema fallback")

    def supports_log_probs(self):
        return False


_eval_model = None


def get_eval_model() -> DeepSeekEvalModel:
    """获取 DeepSeek 评估裁判模型（单例）"""
    global _eval_model
    if _eval_model is None:
        _eval_model = DeepSeekEvalModel(
            model=LLM_MODEL,
            api_key=LLM_API_KEY,
            base_url=LLM_BASE_URL,
            temperature=0.0,
        )
    return _eval_model


@pytest.fixture(scope="session")
def eval_model():
    """评估裁判模型 fixture"""
    return get_eval_model()


@pytest.fixture(scope="session")
def llm_api_key():
    """验证 API Key 可用，未配置时跳过评估"""
    if not LLM_API_KEY:
        pytest.skip("LLM_API_KEY 未配置，跳过 DeepEval 评估")
    return LLM_API_KEY
