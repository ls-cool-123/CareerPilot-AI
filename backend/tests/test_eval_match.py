"""岗位匹配 Agent DeepEval 评估

运行方式:
    cd backend
    pytest tests/test_eval_match.py -v -s

覆盖 3 个质量维度:
    1. 技能覆盖度   —— 匹配结果是否覆盖 JD 所有关键技能
    2. 建议可执行性 —— missing_skills 的学习路径是否具体可操作
    3. 评分一致性   —— match_score 数值与文字描述是否自洽
"""
import json
import os
import pytest
from deepeval import assert_test
from deepeval.test_case import LLMTestCase, SingleTurnParams
from deepeval.metrics import GEval

from app.agents.state import CareerState
from app.agents.match_agent import match_node


# ===== 加载测试数据集 =====
DATASET_PATH = os.path.join(os.path.dirname(__file__), "datasets", "match_cases.json")
with open(DATASET_PATH, "r", encoding="utf-8") as f:
    MATCH_CASES = json.load(f)


# ===== 评估指标定义 =====
# 通过 fixture 获取自定义 DeepSeek 评估模型
# （字符串 model 参数不适用于非 OpenAI 兼容 API）

def _make_metrics(eval_model):
    """创建三个评估指标，共用同一个评估裁判模型"""
    skill_coverage = GEval(
        name="技能覆盖度",
        criteria=(
            "评估匹配分析结果中 matching_skills / partial_match_skills / missing_skills "
            "是否完整覆盖了 JD 中所有明确要求的技术技能。"
            "检查要点:"
            "1. JD 中列出的核心技术栈是否都在结果中被提及（无论匹配/部分匹配/缺失）"
            "2. 是否有 JD 明确要求但匹配结果完全遗漏的技能"
            "3. matching_skills 中的技能是否确实在简历中存在"
            "每遗漏一个 JD 核心技术扣 25 分，每误判一个技能扣 25 分。满分 100。"
        ),
        evaluation_steps=[
            "从 JD 中列出所有明确要求的技术技能（编程语言、框架、数据库、中间件、工具）",
            "从匹配结果的 matching_skills / partial_match_skills / missing_skills 中列出所有被提及的技能",
            "逐一对比：每个 JD 技能是否在上述三类中出现了至少一次",
            "如有遗漏，扣分；如有不存在的技能被标记为 matching（简历里没有），扣分",
        ],
        evaluation_params=[SingleTurnParams.INPUT, SingleTurnParams.ACTUAL_OUTPUT, SingleTurnParams.EXPECTED_OUTPUT],
        threshold=0.7,
        model=eval_model,
    )

    suggestion_quality = GEval(
        name="建议可执行性",
        criteria=(
            "评估匹配结果中的学习建议是否具体、可执行、有时间估算。"
            "评估规则:"
            "1. missing_skills 为空 或 只含占位条目（如'无'/'无关键技能缺失'）→ 说明没有缺失技能，给满分"
            "2. missing_skills 有实质内容但 learning_path 空洞 → 扣分"
            "3. preparation_suggestions 具体可操作的 → 加分"
            "好建议: 明确指出学什么 + 学到什么程度 + 需要多少天"
            "差建议: '学习XX'、'无'、空字符串。满分 100。"
        ),
        evaluation_steps=[
            "检查 missing_skills 是否为空或仅含占位条目（'无'/'无关键技能缺失'等）",
            "如果实质缺失技能：检查每个是否有具体的 learning_path（不是'无'/'学习XX'这种）",
            "检查 preparation_suggestions 是否具体可执行",
        ],
        evaluation_params=[SingleTurnParams.INPUT, SingleTurnParams.ACTUAL_OUTPUT, SingleTurnParams.EXPECTED_OUTPUT],
        threshold=0.6,
        model=eval_model,
    )

    score_consistency = GEval(
        name="评分一致性",
        criteria=(
            "评估 match_score 的数值是否与 advantages / risks / overall_recommendation 的文字描述自洽。"
            "一致性原则:"
            "- match_score >= 80 时 overall_recommendation 应包含'推荐'"
            "- match_score < 50 时不应出现'强烈推荐'"
            "- risks 数量和严重程度应与 match_score 负相关"
            "- advantages 数量和质量应与 match_score 正相关"
            "如果分数与文字明显矛盾（如分很低但结论是强烈推荐），扣分。满分 100。"
        ),
        evaluation_steps=[
            "读取 match_score 数值",
            "读取 overall_recommendation 文字",
            "检查两者是否在逻辑上一致（高分→推荐，低分→不推荐）",
            "检查 risks/advantages 的语调是否与分数匹配",
        ],
        evaluation_params=[SingleTurnParams.INPUT, SingleTurnParams.ACTUAL_OUTPUT, SingleTurnParams.EXPECTED_OUTPUT],
        threshold=0.7,
        model=eval_model,
    )

    return [skill_coverage, suggestion_quality, score_consistency]


# ===== 参数化测试 =====

@pytest.mark.parametrize("case", MATCH_CASES, ids=lambda c: c["name"])
def test_match_agent_coverage(llm_api_key, eval_model, case):
    """评估: 技能覆盖度 + 建议可执行性 + 评分一致性"""
    state: CareerState = {
        "resume_text": case["resume_text"],
        "jd_text": case["jd_text"],
        "need_interview": False,
    }

    result = match_node(state)

    match_result = result.get("match_result", result)
    match_score = match_result.get("match_score", "N/A") if isinstance(match_result, dict) else "N/A"
    print(f"\n  [{case['name']}] match_score={match_score}, expected_range={case['expected_score_range']}")

    # 将 Agent 输出转为 JSON 字符串（DeepEval 要求 string）
    actual_output = json.dumps(match_result, ensure_ascii=False)

    # 期望输出: 告诉裁判预期标准
    expected_output = json.dumps(
        {
            "expected_skills_coverage": case["expected_key_skills"],
            "expected_score_range": case["expected_score_range"],
            "expected_recommendation_pattern": case["expected_recommendation_contains"],
        },
        ensure_ascii=False,
    )

    input_text = (
        f"=== 简历 ===\n{case['resume_text'][:800]}\n\n"
        f"=== 岗位描述 ===\n{case['jd_text'][:800]}"
    )

    test_case = LLMTestCase(
        input=input_text,
        actual_output=actual_output,
        expected_output=expected_output,
    )

    metrics = _make_metrics(eval_model)
    assert_test(test_case, metrics)
