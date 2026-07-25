"""简历分析 Agent"""

import json as _json
from .state import CareerState
from .prompt_loader import load_prompt
from ..services.llm_service import get_llm


def parse_json_response(content: str) -> dict:
    """从 LLM 响应中提取 JSON，带自动修复"""
    if "```json" in content:
        start = content.find("```json") + 7
        end = content.find("```", start)
        json_str = content[start:end].strip()
    elif "```" in content:
        start = content.find("```") + 3
        end = content.find("```", start)
        json_str = content[start:end].strip()
    elif "{" in content:
        start = content.find("{")
        end = content.rfind("}") + 1
        json_str = content[start:end]
    else:
        return {"raw_output": content}

    # 尝试1: 直接解析
    try:
        return _json.loads(json_str)
    except _json.JSONDecodeError:
        pass

    # 尝试2: 使用 json_repair (如果可用)
    try:
        from json_repair import repair_json  # type: ignore
        repaired = repair_json(json_str)
        return _json.loads(repaired)
    except (ImportError, Exception):
        pass

    # 尝试3: 手动修复中文引号等常见问题
    try:
        fixed = _fix_common_json_issues(json_str)
        return _json.loads(fixed)
    except _json.JSONDecodeError:
        pass

    return {"raw_output": content, "parse_error": str(json_str[:200])}


def _fix_common_json_issues(json_str: str) -> str:
    """修复 LLM 输出 JSON 中的常见问题"""
    result = json_str

    # 中文弯引号 (U+201C/U+201D) 替换为单引号，避免和 JSON 字符串分隔符冲突
    result = result.replace('“', "'")   # left double quotation mark
    result = result.replace('”', "'")   # right double quotation mark
    result = result.replace('‘', "'")   # left single quotation mark
    result = result.replace('’', "'")   # right single quotation mark

    return result


def resume_node(state: CareerState) -> dict:
    """简历分析节点 —— LLM 直接分析，不调工具"""
    llm = get_llm()
    prompt = load_prompt("resume.txt")
    resume_text = state.get("resume_text", "")

    if not resume_text:
        return {"resume_analysis": {"error": "无简历文本", "skills": []}}

    response = llm.invoke([
        {"role": "system", "content": prompt},
        {"role": "user", "content": f"请分析以下简历:\n\n{resume_text}"}
    ])

    analysis = parse_json_response(response.content)
    return {"resume_analysis": analysis}
