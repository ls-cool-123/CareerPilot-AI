"""GitHub 分析 Agent —— 使用 MCP 工具获取数据后由 LLM 分析"""

import json as _json
import re as _re
from .state import CareerState
from .prompt_loader import load_prompt
from .resume_agent import parse_json_response
from ..services.llm_service import get_llm
from ..tools.github_tools import get_github_tools


def _parse_github_url(url: str) -> tuple[str, str] | None:
    """从 GitHub URL 提取 owner/repo"""
    # 支持格式: https://github.com/owner/repo, https://github.com/owner/repo.git
    # 也支持: github.com/owner/repo
    pattern = r"github\.com[:/]([a-zA-Z0-9_.-]+)/([a-zA-Z0-9_.-]+)"
    m = _re.search(pattern, url)
    if m:
        return m.group(1), m.group(2).removesuffix(".git")
    return None


def _extract_mcp_text(raw_result) -> str:
    """从 MCP / LangChain 工具响应中提取纯文本内容

    可能的格式：
    - [{"type": "text", "text": "..."}, {"type": "text", "text": "..."}]
    - {"type": "text", "text": "..."}
    - "plain string"
    - LangChain ToolMessage 的字符串表示
    """
    result_str = str(raw_result).strip()

    # 格式 1: JSON 数组 [{"type": "text", ...}, ...]
    try:
        parsed = _json.loads(result_str)
        if isinstance(parsed, list):
            texts = []
            for item in parsed:
                if isinstance(item, dict) and item.get("type") == "text":
                    t = str(item.get("text", ""))
                    if t.strip():
                        texts.append(t)
            if texts:
                return "\n".join(texts)
            # 如果所有 text 都是空的，返回空
            return ""
        if isinstance(parsed, dict):
            # 格式 2: 单条 {"type": "text", "text": "..."}
            if "type" in parsed and parsed["type"] == "text":
                return str(parsed.get("text", ""))
            # 格式 3: 已经是解析好的数据（如语言统计），直接返回 JSON
            return result_str
    except (_json.JSONDecodeError, TypeError):
        pass

    # 格式 4: Python 对象字符串表示 —— 提取 content 字段
    for pattern in [r"content='([^']*)'", r'content="([^"]*)"', r"content=\[(.*?)\]"]:
        m = _re.search(pattern, result_str, _re.DOTALL)
        if m:
            inner = m.group(1)
            # 递归提取
            if inner.strip():
                return _extract_mcp_text(inner)

    return result_str


def _is_clean_json(text: str) -> bool:
    """检查文本是否已经是干净的 JSON（非 MCP 包装）"""
    try:
        parsed = _json.loads(text)
        if isinstance(parsed, list) and len(parsed) > 0:
            if isinstance(parsed[0], dict) and "type" in parsed[0]:
                return False
        return True
    except (_json.JSONDecodeError, TypeError):
        return False


def _strip_mcp_wrappers(text: str) -> str:
    """反复剥离 MCP 包装层直到获得干净内容"""
    result = text
    for _ in range(5):  # 最多解 5 层，防止无限循环
        if not result:
            break
        # 尝试 JSON 解析
        try:
            parsed = _json.loads(result)
            if isinstance(parsed, list) and len(parsed) > 0:
                if isinstance(parsed[0], dict) and "type" in parsed[0]:
                    # 提取所有 text
                    texts = [str(i.get("text", "")) for i in parsed if isinstance(i, dict) and i.get("type") == "text"]
                    result = "\n".join(t for t in texts if t.strip())
                    continue
            if isinstance(parsed, dict) and "type" in parsed:
                result = str(parsed.get("text", ""))
                continue
            # 已经是普通 JSON，不用再解
            break
        except (_json.JSONDecodeError, TypeError):
            break
    return result


async def github_node(state: CareerState) -> dict:
    """GitHub 分析节点

    策略：自己调用 MCP 工具获取仓库数据，组装后交给 LLM 分析。
    不依赖 LLM 的 tool calling / ReAct 循环，更稳定。
    """
    llm = get_llm()
    prompt = load_prompt("github.txt")
    github_url = (state.get("github_url") or "").strip()

    if not github_url:
        return {"github_analysis": {"error": "无 GitHub URL"}}

    parsed = _parse_github_url(github_url)
    if not parsed:
        return {"github_analysis": {"error": f"无法解析 GitHub URL: {github_url}"}}

    owner, repo = parsed
    print(f"[GitHub Agent] 分析仓库: {owner}/{repo}")

    tools = await get_github_tools()
    tools_by_name = {t.name: t for t in tools} if tools else {}

    # === 第 1 步：收集仓库数据 ===
    collected_data = {"owner": owner, "repo": repo, "url": github_url}

    # 搜索仓库基本信息
    search_tool = tools_by_name.get("search_repositories")
    if search_tool:
        try:
            raw = await search_tool.ainvoke({"query": f"repo:{owner}/{repo}"})
            result = _strip_mcp_wrappers(_extract_mcp_text(raw))
            if result and len(result) > 10:
                collected_data["search_result"] = result[:8000]
                print(f"[GitHub Agent] search_repositories done ({len(result)} chars)")
        except Exception as e:
            print(f"[GitHub Agent] search_repositories failed: {e}")

    # 读取 README
    readme_tool = tools_by_name.get("get_file_contents")
    if readme_tool:
        for readme_name in ["README.md", "README.rst", "readme.md", "Readme.md"]:
            try:
                raw = await readme_tool.ainvoke({"owner": owner, "repo": repo, "path": readme_name})
                result = _strip_mcp_wrappers(_extract_mcp_text(raw))
                if result and "Not Found" not in result and len(result) > 50:
                    collected_data["readme"] = result[:6000]
                    print(f"[GitHub Agent] {readme_name} loaded ({len(result)} chars)")
                    break
            except Exception as e:
                print(f"[GitHub Agent] {readme_name} failed: {e}")

    # 获取语言统计
    lang_tool = tools_by_name.get("get_repo_languages")
    if lang_tool:
        try:
            raw = await lang_tool.ainvoke({"owner": owner, "repo": repo})
            result = _strip_mcp_wrappers(_extract_mcp_text(raw))
            if result and len(result) > 5:
                collected_data["languages"] = result[:2000]
                print(f"[GitHub Agent] languages loaded ({len(result)} chars)")
        except Exception as e:
            print(f"[GitHub Agent] languages failed: {e}")

    # 获取最近提交
    commits_tool = tools_by_name.get("list_commits")
    if commits_tool:
        try:
            raw = await commits_tool.ainvoke({"owner": owner, "repo": repo, "per_page": 5})
            result = _strip_mcp_wrappers(_extract_mcp_text(raw))
            if result and len(result) > 10:
                collected_data["recent_commits"] = result[:3000]
                print(f"[GitHub Agent] commits loaded ({len(result)} chars)")
        except Exception as e:
            print(f"[GitHub Agent] commits failed: {e}")

    # === 第 2 步：清理数据，确保传给 LLM 的是纯 JSON ===
    # 过滤掉显然无效的数据（如空字符串、Python repr 格式等）
    clean_data = {}
    for key, value in collected_data.items():
        v = str(value).strip()
        if not v:
            continue
        # 检测是否是 Python 对象 repr（以 < 开头或以类名开头）
        if v.startswith("<") or v.startswith("content=") or v.startswith("ToolMessage"):
            # 尝试再次提取
            v = _extract_mcp_text(value)
            if not v or v.startswith("<"):
                continue
        # 限制大小
        if len(v) > 10000:
            v = v[:10000]
        clean_data[key] = v

    data_text = _json.dumps(clean_data, ensure_ascii=False, indent=2)
    print(f"[GitHub Agent] Clean data size: {len(data_text)} chars")

    # === 第 3 步：LLM 分析 ===
    response = llm.invoke([
        {"role": "system", "content": prompt},
        {"role": "user", "content": f"请基于以下 GitHub 仓库数据进行分析:\n\n{data_text}"}
    ])

    analysis = parse_json_response(response.content)

    # JSON 解析失败时，让 LLM 修复
    if "raw_output" in analysis:
        print(f"[GitHub Agent] JSON parse failed, attempting repair...")
        repair_response = llm.invoke([
            {"role": "system", "content": "你是 JSON 修复专家。只输出合法的 JSON 对象，不要 markdown 标记，不要任何解释。"},
            {"role": "user", "content": f"修复为合法 JSON（不要包含嵌套 JSON 字符串）:\n\n{response.content[:6000]}"}
        ])
        analysis = parse_json_response(repair_response.content)

    # 仍然失败：返回干净的错误信息，不暴露原始数据
    if "raw_output" in analysis:
        print(f"[GitHub Agent] All parse attempts failed")
        analysis = {
            "error": "分析结果解析失败，请重试",
            "overall_assessment": "无法完成分析，LLM 返回格式异常",
        }

    return {"github_analysis": analysis}
