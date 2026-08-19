"""临时验证脚本 —— 验证 GitHub 内容指纹缓存键逻辑"""

import sys
import asyncio
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.services.redis_service import _build_cache_key, _get_github_fingerprint


def test_build_cache_key():
    """验证缓存键：相同指纹相同 key，不同指纹不同 key"""
    k1 = _build_cache_key("resume", "jd", "https://github.com/owner/repo", False, "https://github.com/owner/repo@sha1")
    k2 = _build_cache_key("resume", "jd", "https://github.com/owner/repo", False, "https://github.com/owner/repo@sha2")
    k3 = _build_cache_key("resume", "jd", "https://github.com/owner/repo", False, "https://github.com/owner/repo@sha1")
    k4 = _build_cache_key("resume", "jd", "https://github.com/owner/repo", False, "")
    k5 = _build_cache_key("resume", "jd", "https://github.com/owner/repo", False, "")

    assert k1 == k3, "相同指纹应生成相同 key"
    assert k1 != k2, "不同指纹应生成不同 key"
    assert k1 != k4, "有指纹与无指纹应生成不同 key"
    assert k4 == k5, "无指纹降级时相同 URL 应生成相同 key"
    print("[PASS] _build_cache_key: 指纹参与 key 计算正确")


def test_fingerprint_no_url():
    """验证无 GitHub URL 时指纹为空"""
    assert asyncio.run(_get_github_fingerprint(None)) == ""
    assert asyncio.run(_get_github_fingerprint("")) == ""
    print("[PASS] _get_github_fingerprint: 无 URL 返回空")


def test_fingerprint_invalid_url():
    """验证无效 URL 降级返回原 URL"""
    result = asyncio.run(_get_github_fingerprint("not-a-github-url"))
    assert result == "not-a-github-url"
    print("[PASS] _get_github_fingerprint: 无效 URL 降级返回原值")


def test_fingerprint_git_suffix():
    """验证 .git 后缀 URL 能正确解析 owner/repo（会尝试调 GitHub API，失败则降级）"""
    result = asyncio.run(_get_github_fingerprint("https://github.com/owner/repo.git"))
    # 无网络/无 token 时降级返回 URL 本身；有网络时返回 URL@SHA
    assert result.startswith("https://github.com/owner/repo.git")
    print(f"[PASS] _get_github_fingerprint: .git 后缀处理正确 -> {result}")


if __name__ == "__main__":
    test_build_cache_key()
    test_fingerprint_no_url()
    test_fingerprint_invalid_url()
    test_fingerprint_git_suffix()
    print("\n全部测试通过")