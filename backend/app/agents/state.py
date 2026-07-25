"""CareerPilot State 定义"""

from typing import TypedDict, Optional, Annotated
from langgraph.graph.message import add_messages


class CareerState(TypedDict, total=False):
    """CareerPilot 全局状态"""

    # === 用户输入 ===
    resume_text: Optional[str]       # PDF 解析后的简历文本
    jd_text: Optional[str]           # JD 原始文本
    github_url: Optional[str]        # GitHub 仓库 URL
    need_interview: bool             # 是否生成面试题

    # === 各 Agent 输出 ===
    resume_analysis: Optional[dict]   # Resume Agent 输出
    jd_analysis: Optional[dict]       # JD Agent 输出
    github_analysis: Optional[dict]   # GitHub Agent 输出
    match_result: Optional[dict]      # Match Agent 输出
    interview_result: Optional[dict]  # Interview Agent 输出

    # === 汇总输出 ===
    final_summary: Optional[str]

    # === 控制字段 ===
    error: Optional[str]
