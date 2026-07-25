"""Pydantic 数据模型定义"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


# ============ 请求模型 ============

class CareerRequest(BaseModel):
    """求职分析请求"""
    resume_text: Optional[str] = Field(default=None, description="简历文本内容")
    jd_text: Optional[str] = Field(default=None, description="岗位描述文本")
    github_url: Optional[str] = Field(default=None, description="GitHub 仓库 URL")
    need_interview: bool = Field(default=False, description="是否生成模拟面试题")


# ============ 各 Agent 输出模型 ============

class SkillItem(BaseModel):
    name: str = Field(..., description="技能名称")
    level: int = Field(default=3, description="掌握程度 1-5")
    category: str = Field(default="", description="技能分类")


class ProjectItem(BaseModel):
    name: str = Field(..., description="项目名称")
    tech_stack: List[str] = Field(default_factory=list, description="技术栈")
    description: str = Field(default="", description="项目描述")


class ResumeAnalysis(BaseModel):
    skills: List[str] = Field(default_factory=list, description="技能列表")
    skill_categories: Dict[str, List[str]] = Field(default_factory=dict, description="技能分类")
    projects: List[ProjectItem] = Field(default_factory=list, description="项目经验")
    work_experience: Dict[str, Any] = Field(default_factory=dict, description="工作经验")
    education: Dict[str, str] = Field(default_factory=dict, description="教育背景")
    optimization_suggestions: List[Dict[str, str]] = Field(default_factory=list, description="优化建议")
    overall_assessment: str = Field(default="", description="综合评价")


class TechStackItem(BaseModel):
    name: str = Field(..., description="技术名")
    level: int = Field(default=3, description="重要程度 1-5星")
    required: bool = Field(default=True, description="是否必须")
    description: str = Field(default="", description="说明")


class JDAnalysis(BaseModel):
    position_title: str = Field(default="", description="岗位名称")
    company: str = Field(default="", description="公司名称")
    tech_stack: List[TechStackItem] = Field(default_factory=list, description="技术栈")
    skill_categories: Dict[str, List[str]] = Field(default_factory=dict, description="技能分类")
    experience_required: Dict[str, Any] = Field(default_factory=dict, description="经验要求")
    learning_suggestions: List[Dict[str, str]] = Field(default_factory=list, description="学习建议")
    role_summary: str = Field(default="", description="岗位总结")


class GitHubAnalysis(BaseModel):
    repo_info: Dict[str, Any] = Field(default_factory=dict, description="仓库信息")
    strengths: List[Dict[str, str]] = Field(default_factory=list, description="优点")
    weaknesses: List[Dict[str, str]] = Field(default_factory=list, description="问题")
    resume_recommendation: Dict[str, Any] = Field(default_factory=dict, description="简历推荐")
    interview_risks: List[Dict[str, str]] = Field(default_factory=list, description="面试风险")
    improvement_suggestions: List[Dict[str, str]] = Field(default_factory=list, description="改进建议")
    overall_assessment: str = Field(default="", description="综合评价")


class MatchResult(BaseModel):
    match_score: int = Field(default=0, description="匹配度 0-100")
    score_breakdown: Dict[str, int] = Field(default_factory=dict, description="分项得分")
    matching_skills: List[Dict[str, str]] = Field(default_factory=list, description="匹配技能")
    missing_skills: List[Dict[str, str]] = Field(default_factory=list, description="缺失技能")
    partial_match_skills: List[Dict[str, str]] = Field(default_factory=list, description="部分匹配技能")
    advantages: List[str] = Field(default_factory=list, description="优势")
    risks: List[str] = Field(default_factory=list, description="风险")
    overall_recommendation: str = Field(default="", description="推荐等级")
    preparation_suggestions: List[str] = Field(default_factory=list, description="准备建议")


class InterviewResult(BaseModel):
    questions: List[Dict[str, Any]] = Field(default_factory=list, description="面试题目")
    total_questions: int = Field(default=0, description="总题数")
    estimated_duration: str = Field(default="", description="预估时长")


# ============ 响应模型 ============


class CareerResponse(BaseModel):
    """求职分析响应"""
    success: bool = Field(default=True, description="是否成功")
    message: str = Field(default="", description="消息")
    data: Optional[Dict[str, Any]] = Field(default=None, description="分析结果")
    error: Optional[str] = Field(default=None, description="错误信息")

