"""MCP GitHub 工具适配 —— 将 GitHub MCP Server 转为 LangChain Tool"""

from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_core.tools import BaseTool
from ..config import get_settings

_github_tools: list[BaseTool] | None = None
_client: MultiServerMCPClient | None = None


async def get_github_tools() -> list[BaseTool]:
    """获取 GitHub MCP 工具列表（单例）"""
    global _github_tools, _client

    if _github_tools is None:
        settings = get_settings()

        if not settings.github_token:
            print("[WARN] GITHUB_TOKEN not configured, GitHub tools unavailable")
            return []

        _client = MultiServerMCPClient({
            "github": {
                "command": "npx",
                "args": ["-y", "@modelcontextprotocol/server-github"],
                "env": {"GITHUB_PERSONAL_ACCESS_TOKEN": settings.github_token},
                "transport": "stdio",
            }
        })

        try:
            _github_tools = await _client.get_tools()
            print(f"[OK] GitHub MCP tools loaded: {len(_github_tools)} tools")
            for t in _github_tools:
                print(f"   - {t.name}")
        except Exception as e:
            print(f"[ERROR] Failed to load GitHub MCP tools: {e}")
            _github_tools = []

    return _github_tools
