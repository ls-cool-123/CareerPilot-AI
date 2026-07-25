"""CareerPilot 主编排图 —— LangGraph StateGraph"""

from langgraph.graph import StateGraph, START, END
from .state import CareerState
from .resume_agent import resume_node
from .jd_agent import jd_node
from .github_agent import github_node
from .match_agent import match_node
from .interview_agent import interview_node

# ============ 条件路由 ============

def _has_input(value) -> bool:
    """检查输入字段是否有值"""
    return value is not None and len(str(value).strip()) > 0


def route_from_start(state: CareerState) -> list[str]:
    """根据输入决定跑哪些 Agent

    核心规则:
    - 简历+JD 同时提供 → 只走岗位匹配
    - 只有简历 → 简历分析
    - 只有JD → JD分析
    - 有GitHub URL → GitHub分析
    """
    has_resume = _has_input(state.get("resume_text"))
    has_jd = _has_input(state.get("jd_text"))
    has_github = _has_input(state.get("github_url"))

    targets = []

    # 简历+JD 同时存在 → 合并为岗位匹配
    if has_resume and has_jd:
        targets.append("job_match")
    else:
        if has_resume:
            targets.append("resume")
        if has_jd:
            targets.append("jd_analysis")

    if has_github:
        targets.append("github")

    if not targets:
        targets.append("no_input")

    return targets


def route_after_match(state: CareerState) -> str:
    """匹配完成后决定是否需要面试"""
    if state.get("need_interview", False):
        return "interview"
    return "end"


# ============ 节点函数 ============

def no_input_node(state: CareerState) -> dict:
    """无输入时的提示"""
    return {
        "final_summary": "请至少提供以下一项：\n- 上传 PDF 简历\n- 输入岗位描述（JD）\n- 输入 GitHub 仓库 URL"
    }


# ============ 图构建 ============

_coordinator_graph = None


def build_career_graph() -> StateGraph:
    """构建 CareerPilot 主编排图"""
    workflow = StateGraph(CareerState)

    # 添加节点
    workflow.add_node("no_input", no_input_node)
    workflow.add_node("resume", resume_node)
    workflow.add_node("jd_analysis", jd_node)
    workflow.add_node("github", github_node)
    workflow.add_node("job_match", match_node)
    workflow.add_node("interview", interview_node)

    # START → 根据输入并行派发
    workflow.add_conditional_edges(START, route_from_start, {
        "resume": "resume",
        "jd_analysis": "jd_analysis",
        "github": "github",
        "job_match": "job_match",
        "no_input": "no_input",
    })

    # 独立分析节点 → 结束（每个分析结果已自包含，无需额外汇总）
    workflow.add_edge("resume", END)
    workflow.add_edge("jd_analysis", END)
    workflow.add_edge("github", END)

    # 岗位匹配 → 面试 or 结束
    workflow.add_conditional_edges("job_match", route_after_match, {
        "interview": "interview",
        "end": END,
    })

    # 终点
    workflow.add_edge("interview", END)
    workflow.add_edge("no_input", END)

    return workflow.compile()


def get_coordinator_graph():
    """获取编译后的图（单例）"""
    global _coordinator_graph
    if _coordinator_graph is None:
        _coordinator_graph = build_career_graph()
        print("[OK] CareerPilot coordinator graph built")
    return _coordinator_graph
