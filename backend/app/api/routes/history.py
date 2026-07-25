"""分析历史 API —— 列表、详情、删除"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy import select, func, delete
from sqlalchemy.ext.asyncio import AsyncSession

from ..deps import get_db, get_current_user
from ...models.db_models import User, AnalysisHistory
from ...models.schemas_auth import HistoryItem, HistoryListResponse, HistoryDetailResponse

router = APIRouter(prefix="/history", tags=["分析历史"])


@router.get("", response_model=HistoryListResponse)
async def list_history(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页条数"),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """获取当前用户的全部分析历史（分页、按时间倒序）"""
    # 总数
    count_result = await session.execute(
        select(func.count()).select_from(AnalysisHistory).where(
            AnalysisHistory.user_id == current_user.id
        )
    )
    total = count_result.scalar() or 0

    # 分页查询
    result = await session.execute(
        select(AnalysisHistory)
        .where(AnalysisHistory.user_id == current_user.id)
        .order_by(AnalysisHistory.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    records = result.scalars().all()

    items = []
    for r in records:
        match_score = None
        has_match = False
        rd = r.result_data or {}
        match_result = rd.get("match_result")
        if match_result and isinstance(match_result, dict):
            has_match = True
            match_score = match_result.get("match_score")

        items.append(HistoryItem(
            id=r.id,
            title=r.title,
            created_at=r.created_at.isoformat() if r.created_at else "",
            has_match=has_match,
            match_score=match_score,
        ))

    return HistoryListResponse(total=total, items=items)


@router.get("/{history_id}", response_model=HistoryDetailResponse)
async def get_history(
    history_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """查看某条历史记录详情"""
    result = await session.execute(
        select(AnalysisHistory).where(
            AnalysisHistory.id == history_id,
            AnalysisHistory.user_id == current_user.id,
        )
    )
    record = result.scalar_one_or_none()
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="记录不存在或无权访问",
        )

    return HistoryDetailResponse(
        id=record.id,
        title=record.title,
        input_info=record.input_info or {},
        result_data=record.result_data or {},
        created_at=record.created_at.isoformat() if record.created_at else "",
    )


@router.delete("/{history_id}")
async def delete_history(
    history_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """删除某条历史记录"""
    result = await session.execute(
        delete(AnalysisHistory).where(
            AnalysisHistory.id == history_id,
            AnalysisHistory.user_id == current_user.id,
        )
    )
    if result.rowcount == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="记录不存在或无权访问",
        )
    await session.commit()
    return {"message": "记录已删除"}
