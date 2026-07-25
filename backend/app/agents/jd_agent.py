"""JD 分析 Agent"""

from .state import CareerState
from .prompt_loader import load_prompt
from .resume_agent import parse_json_response
from ..services.llm_service import get_llm


def jd_node(state: CareerState) -> dict:
    """JD 分析节点 —— LLM 直接分析，不调工具"""
    llm = get_llm()
    prompt = load_prompt("jd.txt")
    jd_text = state.get("jd_text", "")

    if not jd_text:
        return {"jd_analysis": {"error": "无JD文本", "tech_stack": []}}

    response = llm.invoke([
        {"role": "system", "content": prompt},
        {"role": "user", "content": f"请分析以下岗位描述(JD):\n\n{jd_text}"}
    ])

    analysis = parse_json_response(response.content)
    return {"jd_analysis": analysis}
