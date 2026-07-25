"""岗位匹配 Agent —— 接收原始简历+JD，一步完成分析和匹配"""

import json as _json
from .state import CareerState
from .prompt_loader import load_prompt
from .resume_agent import parse_json_response
from ..services.llm_service import get_llm


def match_node(state: CareerState) -> dict:
    """岗位匹配节点 —— 直接分析简历+JD，产出匹配结果

    不再依赖 resume_analysis / jd_analysis。
    接收原始 resume_text + jd_text，内部完成全部分析。
    """
    llm = get_llm()
    prompt = load_prompt("match.txt")

    resume_text = state.get("resume_text", "") or ""
    jd_text = state.get("jd_text", "") or ""

    if not resume_text or not jd_text:
        return {"match_result": {"error": "需要同时提供简历和JD", "match_score": 0}}

    user_message = f"""请分析以下求职者与岗位的匹配程度。

=== 求职者简历 ===
{resume_text[:5000]}

=== 岗位描述(JD) ===
{jd_text[:5000]}

请根据以上信息，分析匹配程度并给出学习建议。"""

    response = llm.invoke([
        {"role": "system", "content": prompt},
        {"role": "user", "content": user_message}
    ])

    analysis = parse_json_response(response.content)

    # JSON 解析失败时尝试修复
    if "raw_output" in analysis:
        print(f"[Match Agent] JSON parse failed, attempting repair...")
        repair_response = llm.invoke([
            {"role": "system", "content": "你是 JSON 修复专家。请将以下内容整理成严格合法的 JSON。只输出纯 JSON，不要 markdown 标记。"},
            {"role": "user", "content": f"修复为合法 JSON:\n\n{response.content[:8000]}"}
        ])
        analysis = parse_json_response(repair_response.content)
        if "raw_output" not in analysis:
            print(f"[Match Agent] JSON repair succeeded")

    # 不生成 resume_analysis 和 jd_analysis（岗位匹配模式下不暴露）
    return {"match_result": analysis}
