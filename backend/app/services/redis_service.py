"""Redis 连接服务 —— 提供全局 Redis 客户端单例 + 分析结果缓存

使用示例:
    from app.services.redis_service import get_redis, get_cached_result, set_cached_result

    r = await get_redis()
    await r.set("key", "value", ex=3600)

    cached = await get_cached_result(resume_text, jd_text, ...)  # 返回 dict 或 None
"""

import hashlib
import json as _json
import re as _re
import httpx
from redis.asyncio import Redis
import redis.asyncio as aioredis

from ..config import get_settings

_redis_client: Redis | None = None

# 缓存 Key 前缀
CACHE_PREFIX = "careerpilot:analysis"
# GitHub SHA 指纹缓存前缀（短 TTL，避免每次请求都调 GitHub API）
GITHUB_SHA_PREFIX = "careerpilot:github_sha"
# GitHub SHA 指纹缓存 TTL（秒）—— 5 分钟内内容变化检测不到，可接受
GITHUB_SHA_TTL = 300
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


async def _get_github_fingerprint(github_url: str | None) -> str:
    """获取 GitHub 仓库内容指纹（最新 commit SHA）

    关键设计：URL 是"引用"不是"内容"——URL 相同但仓库内容可能已更新。
    用最新 commit SHA 作为内容指纹参与缓存键计算：
    - 内容变了 → SHA 变了 → 缓存键变了 → 重新分析
    - 内容没变 → SHA 没变 → 命中旧缓存

    SHA 本身也缓存到 Redis（5 分钟 TTL），避免每次请求都调 GitHub API。
    任何失败都降级返回 URL 本身（保持旧行为，不阻塞主流程）。
    """
    if not github_url:
        return ""

    # 解析 owner/repo
    m = _re.search(r"github\.com[:/]([a-zA-Z0-9_.-]+)/([a-zA-Z0-9_.-]+)", github_url)
    if not m:
        return github_url.strip()
    owner, repo = m.group(1), m.group(2).removesuffix(".git")

    # 先查 Redis 里的 SHA 缓存（5 分钟 TTL）
    sha_cache_key = f"{GITHUB_SHA_PREFIX}:{owner}:{repo}"
    try:
        r = await get_redis()
        cached_sha = await r.get(sha_cache_key)
        if cached_sha:
            return f"{github_url.strip()}@{cached_sha}"
    except Exception:
        pass

    try:
        settings = get_settings()
        headers = {"Accept": "application/vnd.github+json"}
        if settings.github_token:
            headers["Authorization"] = f"Bearer {settings.github_token}"

        async with httpx.AsyncClient(timeout=5) as client:
            # 获取默认分支
            repo_resp = await client.get(
                f"https://api.github.com/repos/{owner}/{repo}",
                headers=headers,
            )
            if repo_resp.status_code != 200:
                return github_url.strip()
            default_branch = repo_resp.json().get("default_branch", "main")

            # 获取最新 commit SHA
            commit_resp = await client.get(
                f"https://api.github.com/repos/{owner}/{repo}/commits/{default_branch}",
                headers=headers,
            )
            if commit_resp.status_code != 200:
                return github_url.strip()
            sha = commit_resp.json().get("sha", "")
            if sha:
                # 缓存 SHA 5 分钟，避免每次请求都调 GitHub API
                try:
                    await r.set(sha_cache_key, sha, ex=GITHUB_SHA_TTL)
                except Exception:
                    pass
                return f"{github_url.strip()}@{sha}"
    except Exception as e:
        print(f"[Cache] GitHub fingerprint failed (fallback to URL): {e}")

    return github_url.strip()


def _build_cache_key(
    resume_text: str | None,
    jd_text: str | None,
    github_url: str | None,
    need_interview: bool,
    github_fingerprint: str = "",
) -> str:
    """根据输入参数构建缓存键

    相同的输入 → 相同的 MD5 → 相同的缓存键 → 命中缓存
    github_fingerprint 优先于 github_url：
    - 传了指纹（URL@SHA）→ 内容变了 key 就变 → 重新分析
    - 没传指纹（降级）→ 退回用 URL，保持旧行为
    """
    raw = _json.dumps(
        {
            "resume": (resume_text or "").strip()[:5000],
            "jd": (jd_text or "").strip()[:5000],
            "github": github_fingerprint or (github_url or "").strip(),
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
        fingerprint = await _get_github_fingerprint(github_url)
        key = _build_cache_key(resume_text, jd_text, github_url, need_interview, fingerprint)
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
        fingerprint = await _get_github_fingerprint(github_url)
        key = _build_cache_key(resume_text, jd_text, github_url, need_interview, fingerprint)
        value = _json.dumps(data, ensure_ascii=False)
        await r.set(key, value, ex=ttl)
        print(f"[Cache] SET  {key}  (TTL={ttl}s)")
    except Exception as e:
        print(f"[Cache] SET failed (Redis unavailable?): {e}")
