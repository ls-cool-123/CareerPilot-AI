"""模拟面试 Agent"""

import json as _json

from .state import CareerState
from .prompt_loader import load_prompt
from .resume_agent import parse_json_response
from ..services.llm_service import get_llm


def interview_node(state: CareerState) -> dict:
    """模拟面试节点 —— 基于 resume + JD + match 结果生成面试题"""
    llm = get_llm()
    prompt = load_prompt("interview.txt")

    # 优先用原始输入（匹配流程中 resume_analysis/jd_analysis 为空）
    resume_text = state.get("resume_text", "") or ""
    jd_text = state.get("jd_text", "") or ""
    match_result = state.get("match_result", {}) or {}

    user_message = f"""请根据以下信息生成模拟面试题目:

**求职者简历:**
{resume_text[:5000]}

**岗位描述(JD):**
{jd_text[:5000]}

**匹配结果:**
{_json.dumps(match_result, ensure_ascii=False, indent=2)}

请重点考察匹配结果中列出的缺失技能和部分匹配技能。
"""

    response = llm.invoke([
        {"role": "system", "content": prompt},
        {"role": "user", "content": user_message}
    ])

    analysis = parse_json_response(response.content)
    return {"interview_result": analysis}
