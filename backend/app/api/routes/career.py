"""CareerPilot 主业务 API —— 求职分析的核心入口

提供两种调用方式：
1. /analyze       — 流式 SSE（前端逐字展示分析过程）
2. /analyze/sync  — 同步等待（一次性返回完整 JSON，当前前端使用）
"""

import json
from fastapi import APIRouter, File, Form, UploadFile, Depends
from fastapi.responses import StreamingResponse
from typing import Optional

from ...agents.coordinator import get_coordinator_graph
from ...agents.state import CareerState
from ...services.pdf_service import extract_pdf_text
from ...services.redis_service import get_cached_result, set_cached_result
from ...models.schemas import CareerResponse
from ...models.db_models import User, AnalysisHistory
from ..deps import get_optional_user, get_db
from sqlalchemy.ext.asyncio import AsyncSession

# 路由实例 —— 挂载在 /api/career 下
router = APIRouter(prefix="/career", tags=["求职分析"])


@router.post("/analyze")
async def analyze_career(
    resume_file: Optional[UploadFile] = File(None),
    jd_text: Optional[str] = Form(None),
    github_url: Optional[str] = Form(None),
    need_interview: bool = Form(False),
):
    """
    流式分析端点 —— 返回 SSE（Server-Sent Events）

    参数全部可选，传什么分析什么：
    - resume_file: PDF 简历文件 → 提取文本后分析
    - jd_text: 岗位描述纯文本 → JD 分析
    - github_url: GitHub 仓库链接 → GitHub 项目评估
    - resume_file + jd_text → 额外触发岗位匹配
    - need_interview=true → 额外触发模拟面试

    返回格式：
    - {"type": "token", "content": "..."}  → LLM 流式输出的 token
    - {"type": "node_start", "node": "xxx"}  → Agent 开始执行
    - {"type": "node_complete", "node": "xxx"} → Agent 执行完成
    - {"type": "complete"} → 全部分析结束
    - {"type": "error", "message": "..."} → 出错
    """
    # 解析 PDF（如果有上传文件的话）
    resume_text = None
    if resume_file:
        file_bytes = await resume_file.read()
        resume_text = extract_pdf_text(file_bytes)

    # 构建 LangGraph 初始状态
    initial_state: CareerState = {
        "resume_text": resume_text,
        "jd_text": jd_text,
        "github_url": github_url,
        "need_interview": need_interview,
    }

    async def event_generator():
        """异步生成器 —— 逐条产出 SSE 事件"""
        # 空输入检查 —— 避免无意义调用
        if not any([(resume_text or "").strip(), (jd_text or "").strip(), (github_url or "").strip()]):
            msg = {"type": "error", "message": "请至少提供简历、JD 或 GitHub URL 中的一项"}
            yield f"data: {json.dumps(msg, ensure_ascii=False)}\n\n"
            return

        graph = get_coordinator_graph()

        try:
            # astream_events v2 会在每个节点开始/结束、每个 LLM token 时产生事件
            async for event in graph.astream_events(initial_state, version="v2"):
                kind = event.get("event", "")

                if kind == "on_chat_model_stream":
                    # LLM 在逐 token 输出 → 推送给前端实时显示
                    chunk = event.get("data", {}).get("chunk", {})
                    if hasattr(chunk, "content") and chunk.content:
                        yield f"data: {json.dumps({'type': 'token', 'content': chunk.content}, ensure_ascii=False)}\n\n"

                elif kind == "on_chain_start":
                    # 某个 Agent 节点开始运行
                    name = event.get("name", "")
                    if name in AGENT_NODE_NAMES:
                        yield f"data: {json.dumps({'type': 'node_start', 'node': name}, ensure_ascii=False)}\n\n"

                elif kind == "on_chain_end":
                    # 某个 Agent 节点运行结束
                    name = event.get("name", "")
                    if name in AGENT_NODE_NAMES:
                        yield f"data: {json.dumps({'type': 'node_complete', 'node': name}, ensure_ascii=False)}\n\n"

            # 全部完成
            yield f"data: {json.dumps({'type': 'complete'})}\n\n"

        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    # SSE 协议响应 —— 长连接，前端用 EventSource 或 fetch 读取
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",         # 禁止浏览器/代理缓存流数据
            "Connection": "keep-alive",           # 保持长连接
            "X-Accel-Buffering": "no",            # 禁用 nginx 缓冲（避免 SSE 被延迟）
        }
    )


@router.post("/analyze/sync", response_model=CareerResponse)
async def analyze_sync(
    resume_file: Optional[UploadFile] = File(None),
    resume_text: Optional[str] = Form(None),
    jd_text: Optional[str] = Form(None),
    github_url: Optional[str] = Form(None),
    need_interview: bool = Form(False),
    force_refresh: bool = Form(False),
    current_user: Optional[User] = Depends(get_optional_user),
    session: AsyncSession = Depends(get_db),
):
    """
    同步分析端点 —— 等待所有 Agent 完成后一次性返回 JSON

    参数：
    - resume_file / resume_text: 简历内容（PDF 优先）
    - jd_text: 岗位描述
    - github_url: GitHub 仓库链接
    - need_interview: 是否生成模拟面试题
    - force_refresh: 跳过缓存，强制重新分析

    相同输入会走 Redis 缓存，24 小时内重复调用秒级返回。
    """
    # 解析 PDF（如果有），纯文本作为后备
    pdf_text = None
    if resume_file:
        file_bytes = await resume_file.read()
        pdf_text = extract_pdf_text(file_bytes)

    # PDF 优先，没有 PDF 才用手动输入的文本
    final_resume_text = pdf_text or resume_text

    # 空输入检查 —— 避免无意义调用
    has_any_input = any([
        (final_resume_text or "").strip(),
        (jd_text or "").strip(),
        (github_url or "").strip(),
    ])
    if not has_any_input:
        return CareerResponse(
            success=False,
            message="请至少提供简历、JD 或 GitHub URL 中的一项",
            error="no_input"
        )

    # ===== 缓存查询 =====
    if not force_refresh:
        cached = await get_cached_result(
            final_resume_text, jd_text, github_url, need_interview
        )
        if cached:
            return CareerResponse(
                success=True,
                message="分析完成 (来自缓存)",
                data=cached,
            )

    # ===== 执行分析 =====
    # 构建 LangGraph 初始状态
    initial_state: CareerState = {
        "resume_text": final_resume_text,
        "jd_text": jd_text,
        "github_url": github_url,
        "need_interview": need_interview,
    }

    try:
        # 获取编译好的 LangGraph 图，同步执行（ainvoke 等待全部节点完成）
        graph = get_coordinator_graph()
        result = await graph.ainvoke(initial_state)

        # 岗位匹配模式下不暴露单独的简历/JD分析
        # 因为匹配结果里已经整合了双方的信息
        match_exists = result.get("match_result") is not None

        data = {
            "resume_analysis": result.get("resume_analysis") if not match_exists else None,
            "jd_analysis": result.get("jd_analysis") if not match_exists else None,
            "github_analysis": result.get("github_analysis"),
            "match_result": result.get("match_result"),
            "interview_result": result.get("interview_result"),
        }

        # ===== 缓存写入 =====
        # 成功后异步写入缓存（不阻塞响应返回）
        await set_cached_result(
            final_resume_text, jd_text, github_url, need_interview, data
        )

        # ===== 历史保存 =====
        # 登录用户自动保存分析历史（不包含面试题）
        if current_user is not None:
            title = _build_history_title(final_resume_text, jd_text, github_url)
            input_info = {
                "resume_text": final_resume_text or "",
                "jd_text": jd_text or "",
                "github_url": github_url or "",
            }
            # 历史记录中排除面试题
            history_data = {
                "resume_analysis": data.get("resume_analysis"),
                "jd_analysis": data.get("jd_analysis"),
                "github_analysis": data.get("github_analysis"),
                "match_result": data.get("match_result"),
            }
            history = AnalysisHistory(
                user_id=current_user.id,
                title=title,
                input_info=input_info,
                result_data=history_data,
            )
            session.add(history)
            await session.commit()

        return CareerResponse(
            success=True,
            message="分析完成",
            data=data,
        )
    except Exception as e:
        return CareerResponse(
            success=False,
            message=f"分析失败: {str(e)}",
            error=str(e)
        )


# Agent 节点名称集合 —— 用于过滤流式事件
# 只有这些节点开始/结束时才通知前端，忽略内部匿名节点
AGENT_NODE_NAMES = {"resume", "jd_analysis", "github", "job_match", "interview", "summarize"}


def _build_history_title(resume_text: Optional[str], jd_text: Optional[str], github_url: Optional[str]) -> str:
    """根据输入参数生成可读的历史记录标题"""
    parts = []
    if resume_text and jd_text:
        parts.append("岗位匹配分析")
    elif resume_text:
        parts.append("简历分析")
    elif jd_text:
        parts.append("JD分析")
    if github_url:
        parts.append("GitHub分析")
    return " + ".join(parts) if parts else "分析记录"
