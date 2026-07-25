"""Redis 连接服务 —— 提供全局 Redis 客户端单例 + 分析结果缓存

使用示例:
    from app.services.redis_service import get_redis, get_cached_result, set_cached_result

    r = await get_redis()
    await r.set("key", "value", ex=3600)

    cached = await get_cached_result(resume_text, jd_text, ...)  # 返回 dict 或 None
"""

import hashlib
import json as _json
from redis.asyncio import Redis
import redis.asyncio as aioredis

from ..config import get_settings

_redis_client: Redis | None = None

# 缓存 Key 前缀
CACHE_PREFIX = "careerpilot:analysis"
# 默认过期时间（秒），可通过配置覆盖
DEFAULT_TTL = 86400  # 24 小时


async def get_redis() -> Redis:
    """获取 Redis 异步客户端（单例、惰性初始化）"""
    global _redis_client

    if _redis_client is None:
        settings = get_settings()
        _redis_client = aioredis.from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
        )
        await _redis_client.ping()
        print(f"[OK] Redis connected: {settings.redis_url}")

    return _redis_client


async def close_redis():
    """关闭 Redis 连接"""
    global _redis_client
    if _redis_client:
        await _redis_client.close()
        _redis_client = None
        print("[OK] Redis connection closed")


# ========== 分析结果缓存 ==========


def _build_cache_key(
    resume_text: str | None,
    jd_text: str | None,
    github_url: str | None,
    need_interview: bool,
) -> str:
    """根据输入参数构建缓存键

    相同的输入 → 相同的 MD5 → 相同的缓存键 → 命中缓存
    """
    raw = _json.dumps(
        {
            "resume": (resume_text or "").strip()[:5000],
            "jd": (jd_text or "").strip()[:5000],
            "github": (github_url or "").strip(),
            "interview": need_interview,
        },
        ensure_ascii=False,
        sort_keys=True,
    )
    digest = hashlib.md5(raw.encode("utf-8")).hexdigest()
    return f"{CACHE_PREFIX}:{digest}"


async def get_cached_result(
    resume_text: str | None,
    jd_text: str | None,
    github_url: str | None,
    need_interview: bool,
) -> dict | None:
    """从缓存获取分析结果，未命中返回 None

    Redis 不可用时静默失败，不影响主流程。
    """
    try:
        r = await get_redis()
        key = _build_cache_key(resume_text, jd_text, github_url, need_interview)
        cached = await r.get(key)
        if cached:
            print(f"[Cache] HIT  {key}")
            return _json.loads(cached)
        print(f"[Cache] MISS {key}")
        return None
    except Exception as e:
        print(f"[Cache] GET failed (Redis unavailable?): {e}")
        return None


async def set_cached_result(
    resume_text: str | None,
    jd_text: str | None,
    github_url: str | None,
    need_interview: bool,
    data: dict,
    ttl: int = DEFAULT_TTL,
):
    """将分析结果存入缓存

    Redis 不可用时静默失败，不影响主流程。
    """
    try:
        r = await get_redis()
        key = _build_cache_key(resume_text, jd_text, github_url, need_interview)
        value = _json.dumps(data, ensure_ascii=False)
        await r.set(key, value, ex=ttl)
        print(f"[Cache] SET  {key}  (TTL={ttl}s)")
    except Exception as e:
        print(f"[Cache] SET failed (Redis unavailable?): {e}")
