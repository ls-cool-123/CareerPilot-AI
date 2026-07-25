<template>
  <div class="result-container">
    <!-- 页面头部 -->
    <div class="page-header">
      <a-button size="large" @click="goBack" class="back-btn">
        ← 返回首页
      </a-button>
      <span class="header-title">分析结果</span>
      <div></div>
    </div>

    <div v-if="resultData" class="content-wrapper">
      <!-- Tab 切换 -->
      <a-card :bordered="false" class="tabs-card">
        <a-tabs v-model:activeKey="activeTab" type="card">
          <a-tab-pane
            v-for="tab in availableTabs"
            :key="tab.key"
            :tab="`${tab.icon} ${tab.label}`"
          >
            <!-- 简历分析 -->
            <template v-if="tab.key === 'resume'">
              <ResumeAnalysisView v-if="resultData.resume_analysis" :data="resultData.resume_analysis" />
              <a-empty v-else description="暂无简历分析数据" />
            </template>

            <!-- JD 分析 -->
            <template v-if="tab.key === 'jd'">
              <JDAnalysisView v-if="resultData.jd_analysis" :data="resultData.jd_analysis" />
              <a-empty v-else description="暂无 JD 分析数据" />
            </template>

            <!-- GitHub 分析 -->
            <template v-if="tab.key === 'github'">
              <GitHubAnalysisView v-if="resultData.github_analysis" :data="resultData.github_analysis" />
              <a-empty v-else description="暂无 GitHub 分析数据" />
            </template>

            <!-- 岗位匹配 -->
            <template v-if="tab.key === 'match'">
              <MatchResultView v-if="resultData.match_result" :data="resultData.match_result" />
              <a-empty v-else description="暂无匹配数据" />
            </template>

            <!-- 面试题 -->
            <template v-if="tab.key === 'interview'">
              <InterviewView v-if="resultData.interview_result" :data="resultData.interview_result" />
              <a-empty v-else description="暂无面试数据" />
            </template>

          </a-tab-pane>
        </a-tabs>
      </a-card>
    </div>

    <a-empty v-else description="没有找到分析数据">
      <template #image>
        <div style="font-size: 64px;">🔍</div>
      </template>
      <a-button type="primary" @click="goBack">返回首页创建分析</a-button>
    </a-empty>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, h } from 'vue'
import { useRouter } from 'vue-router'
import type { CareerResultData, ResumeAnalysis, JDAnalysis, GitHubAnalysis, MatchResult, InterviewResult } from '@/types'

const router = useRouter()
const resultData = ref<CareerResultData | null>(null)
const activeTab = ref('resume')

// ============ 可用 Tab ============

const availableTabs = computed(() => {
  if (!resultData.value) return []
  const tabs: { key: string; icon: string; label: string }[] = []
  const hasMatch = !!resultData.value.match_result

  // 有岗位匹配时，不单独显示简历分析和 JD 分析（已整合进匹配视图）
  if (resultData.value.resume_analysis && !hasMatch) tabs.push({ key: 'resume', icon: '📄', label: '简历分析' })
  if (resultData.value.jd_analysis && !hasMatch) tabs.push({ key: 'jd', icon: '📋', label: 'JD 分析' })
  if (resultData.value.github_analysis) tabs.push({ key: 'github', icon: '🔗', label: 'GitHub' })
  if (hasMatch) tabs.push({ key: 'match', icon: '🎯', label: '岗位匹配' })
  if (resultData.value.interview_result) tabs.push({ key: 'interview', icon: '💬', label: '模拟面试' })
  return tabs
})

// ============ 子组件 ============

// 简历分析视图
const ResumeAnalysisView = {
  props: { data: Object as () => ResumeAnalysis },
  setup(props: { data: ResumeAnalysis }) {
    return () => {
      const d = props.data
      console.log('[ResumeAnalysis] 完整数据:', JSON.parse(JSON.stringify(d)))

      const children: any[] = []

      // 优化建议
      const suggestions = d.optimization_suggestions
      console.log('[ResumeAnalysis] optimization_suggestions:', suggestions, 'type:', typeof suggestions, 'isArray:', Array.isArray(suggestions))

      if (Array.isArray(suggestions) && suggestions.length > 0) {
        children.push(h('h3', { style: 'margin-bottom: 12px;' }, '优化建议'))
        suggestions.forEach((s: any, i: number) => {
          children.push(
            h('div', {
              key: i,
              style: 'background: #fafafa; border-left: 3px solid #1677ff; padding: 12px; margin-bottom: 12px; border-radius: 4px;'
            }, [
              h('div', { style: 'font-weight: 600; color: #1677ff; margin-bottom: 6px;' }, `【${s.section || '未分类'}】`),
              s.current ? h('div', { style: 'color: #999; font-size: 13px; margin-bottom: 4px;' }, `原文：${s.current}`) : null,
              s.improved ? h('div', { style: 'color: #333; font-size: 14px; margin-bottom: 4px;' }, `优化：${s.improved}`) : null,
              s.reason ? h('div', { style: 'color: #666; font-size: 12px;' }, `原因：${s.reason}`) : null,
            ])
          )
        })
      } else {
        children.push(h('p', { style: 'color: #ff4d4f;' }, `[DEBUG] optimization_suggestions 为空或不是数组: ${JSON.stringify(suggestions)}`))
      }

      // 综合评价
      if (d.overall_assessment) {
        children.push(h('h3', { style: 'margin-top: 20px; margin-bottom: 8px;' }, '综合评价'))
        children.push(h('p', { style: 'line-height: 1.8; color: #333;' }, d.overall_assessment))
      } else {
        children.push(h('p', { style: 'color: #ff4d4f;' }, '[DEBUG] overall_assessment 为空'))
      }

      return h('div', children)
    }
  }
}

// JD 分析视图
const JDAnalysisView = {
  props: { data: Object as () => JDAnalysis },
  setup(props: { data: JDAnalysis }) {
    return () => {
      const d = props.data
      console.log('[JDAnalysis] 完整数据:', JSON.parse(JSON.stringify(d)))

      const children: any[] = []

      // 岗位信息
      if (d.position_title) {
        children.push(h('div', { style: 'margin-bottom: 16px;' }, [
          h('h2', { style: 'margin: 0 0 4px;' }, d.position_title),
          d.company ? h('p', { style: 'color: #666; margin: 0;' }, d.company) : null,
        ]))
      }

      // 技术栈要求
      const techStack = d.tech_stack
      if (Array.isArray(techStack) && techStack.length > 0) {
        children.push(h('h3', { style: 'margin-top: 16px;' }, '技术栈要求'))
        techStack.forEach((t: any) => {
          const stars = '★'.repeat(Math.min(t.level || 0, 5)) + '☆'.repeat(Math.max(5 - (t.level || 0), 0))
          children.push(h('div', {
            style: 'display: flex; justify-content: space-between; align-items: center; padding: 10px 14px; margin-bottom: 8px; background: #fafafa; border-radius: 6px; border-left: 3px solid ' + (t.required ? '#ff4d4f' : '#1677ff') + ';'
          }, [
            h('div', [
              h('strong', { style: 'font-size: 15px;' }, t.name || '?'),
              t.description ? h('p', { style: 'margin: 2px 0 0; color: #999; font-size: 12px;' }, t.description) : null,
            ]),
            h('span', {
              style: 'padding: 2px 10px; border-radius: 12px; font-size: 12px; font-weight: 600; color: #fff; background: ' + (t.required ? '#ff4d4f' : '#1677ff') + '; white-space: nowrap;'
            }, [
              h('span', { style: 'margin-right: 6px;' }, stars),
              t.required ? '必须' : '加分',
            ]),
          ]))
        })
      }

      // 技能分类
      if (d.skill_categories && Object.keys(d.skill_categories).length > 0) {
        children.push(h('h3', { style: 'margin-top: 16px;' }, '技能分类'))
        Object.entries(d.skill_categories).forEach(([cat, skills]: [string, any]) => {
          children.push(h('div', { style: 'margin-bottom: 8px;' }, [
            h('strong', { style: 'color: #1677ff;' }, cat + ': '),
            h('span', Array.isArray(skills) ? skills.join('、') : String(skills)),
          ]))
        })
      }

      // 经验要求
      if (d.experience_required && Object.keys(d.experience_required).length > 0) {
        const exp = d.experience_required
        children.push(h('h3', { style: 'margin-top: 16px;' }, '经验要求'))
        children.push(h('div', { style: 'padding: 12px; background: #f0f5ff; border-radius: 6px;' }, [
          exp.years ? h('span', { style: 'margin-right: 16px;' }, `${exp.years} 年经验`) : null,
          exp.level ? h('span', { style: 'margin-right: 16px;' }, exp.level) : null,
          exp.industry ? h('span', exp.industry) : null,
        ].filter(Boolean)))
      }

      // 学习建议
      const suggestions = d.learning_suggestions
      if (Array.isArray(suggestions) && suggestions.length > 0) {
        children.push(h('h3', { style: 'margin-top: 16px;' }, '学习建议'))
        suggestions.forEach((s: any, i: number) => {
          children.push(h('div', {
            key: i,
            style: 'background: #fafafa; border-left: 3px solid #1677ff; padding: 10px 14px; margin-bottom: 8px; border-radius: 4px;'
          }, [
            h('div', { style: 'font-weight: 600; margin-bottom: 4px;' }, `${s.skill || ''}  ${s.importance || ''}`),
            s.reason ? h('p', { style: 'color: #666; font-size: 13px; margin: 0 0 4px;' }, `原因: ${s.reason}`) : null,
            s.learning_path ? h('p', { style: 'color: #999; font-size: 12px; margin: 0;' }, `路径: ${s.learning_path}`) : null,
          ]))
        })
      }

      // 岗位总结
      if (d.role_summary) {
        children.push(h('h3', { style: 'margin-top: 16px;' }, '岗位总结'))
        children.push(h('p', { style: 'line-height: 1.8; color: #333;' }, d.role_summary))
      }

      // DEBUG
      if (children.length === 0) {
        children.push(h('div', { style: 'color: #ff4d4f; padding: 16px; background: #fff2f0; border-radius: 8px;' }, [
          h('h3', '[DEBUG] JD 分析数据为空'),
          h('p', `data keys: ${Object.keys(d).join(', ')}`),
          h('p', `tech_stack: ${JSON.stringify(d.tech_stack)}`),
        ]))
      }

      return h('div', children)
    }
  }
}

// GitHub 分析视图
const GitHubAnalysisView = {
  props: { data: Object as () => GitHubAnalysis },
  setup(props: { data: GitHubAnalysis }) {
    return () => {
      const d = props.data
      console.log('[GitHubAnalysis] 完整数据:', JSON.parse(JSON.stringify(d)))

      const children: any[] = []

      // 仓库信息
      if (d.repo_info && d.repo_info.name) {
        children.push(h('div', { style: 'margin-bottom: 20px; padding: 16px; background: #f0f5ff; border-radius: 8px;' }, [
          h('h3', { style: 'margin-top: 0;' }, `📦 ${d.repo_info.full_name || d.repo_info.name}`),
          d.repo_info.description ? h('p', { style: 'color: #666;' }, d.repo_info.description) : null,
          h('div', { style: 'display: flex; gap: 16px; flex-wrap: wrap; margin-top: 8px;' }, [
            d.repo_info.stars ? h('span', `⭐ ${d.repo_info.stars}`) : null,
            d.repo_info.forks ? h('span', `🍴 ${d.repo_info.forks}`) : null,
            d.repo_info.language ? h('span', `🔧 ${d.repo_info.language}`) : null,
            d.repo_info.license ? h('span', `📄 ${d.repo_info.license}`) : null,
          ].filter(Boolean)),
        ]))
      }

      // 项目优点
      if (Array.isArray(d.strengths) && d.strengths.length > 0) {
        children.push(h('h3', { style: 'color: #52c41a;' }, '✅ 项目优点'))
        d.strengths.forEach((s: any) => {
          children.push(h('div', {
            style: 'background: #f6ffed; border-left: 3px solid #52c41a; padding: 8px 12px; margin-bottom: 8px; border-radius: 4px;'
          }, [
            h('strong', s.point || ''),
            s.detail ? h('p', { style: 'margin: 4px 0 0; color: #666; font-size: 13px;' }, s.detail) : null,
          ]))
        })
      }

      // 存在问题
      if (Array.isArray(d.weaknesses) && d.weaknesses.length > 0) {
        children.push(h('h3', { style: 'color: #ff4d4f; margin-top: 16px;' }, '⚠️ 存在问题'))
        d.weaknesses.forEach((w: any) => {
          children.push(h('div', {
            style: 'background: #fff2f0; border-left: 3px solid #ff4d4f; padding: 8px 12px; margin-bottom: 8px; border-radius: 4px;'
          }, [
            h('strong', w.point || ''),
            w.detail ? h('p', { style: 'margin: 4px 0 0; color: #666; font-size: 13px;' }, w.detail) : null,
          ]))
        })
      }

      // 简历推荐
      if (d.resume_recommendation && d.resume_recommendation.score) {
        children.push(h('div', {
          style: 'margin: 16px 0; padding: 16px; background: #f0f5ff; border-radius: 8px;'
        }, [
          h('h3', { style: 'margin-top: 0;' }, `📝 简历推荐: ${'★'.repeat(Math.min(d.resume_recommendation.score, 5))}`),
          d.resume_recommendation.reason ? h('p', d.resume_recommendation.reason) : null,
        ]))
      }

      // 面试风险
      if (Array.isArray(d.interview_risks) && d.interview_risks.length > 0) {
        children.push(h('h3', { style: 'margin-top: 16px;' }, '🎯 面试风险'))
        d.interview_risks.forEach((r: any) => {
          children.push(h('div', {
            style: 'background: #fffbe6; border-left: 3px solid #faad14; padding: 8px 12px; margin-bottom: 8px; border-radius: 4px;'
          }, [
            h('strong', `Q: ${r.question || ''}`),
            r.context ? h('p', { style: 'margin: 4px 0 0; color: #666; font-size: 13px;' }, r.context) : null,
          ]))
        })
      }

      // 改进建议
      if (Array.isArray(d.improvement_suggestions) && d.improvement_suggestions.length > 0) {
        children.push(h('h3', { style: 'margin-top: 16px;' }, '💡 改进建议'))
        d.improvement_suggestions.forEach((s: any) => {
          children.push(h('div', {
            style: 'background: #fafafa; border-left: 3px solid #1677ff; padding: 8px 12px; margin-bottom: 8px; border-radius: 4px;'
          }, [
            h('div', { style: 'font-weight: 600;' }, `${s.area || ''} ${s.priority ? '(' + s.priority + '优先级)' : ''}`),
            s.suggestion ? h('p', { style: 'margin: 4px 0 0; color: #333; font-size: 13px;' }, s.suggestion) : null,
          ]))
        })
      }

      // 综合评价
      if (d.overall_assessment) {
        children.push(h('h3', { style: 'margin-top: 20px;' }, '📊 综合评价'))
        children.push(h('p', { style: 'line-height: 1.8; color: #333;' }, d.overall_assessment))
      }

      // DEBUG: 如果没有任何内容渲染，显示诊断信息
      if (children.length === 0) {
        children.push(h('div', { style: 'color: #ff4d4f; padding: 16px; background: #fff2f0; border-radius: 8px;' }, [
          h('h3', '[DEBUG] GitHub 分析数据为空'),
          h('p', `repo_info: ${JSON.stringify(d.repo_info)}`),
          h('p', `strengths: ${JSON.stringify(d.strengths)}`),
          h('p', `weaknesses: ${JSON.stringify(d.weaknesses)}`),
          h('p', `resume_recommendation: ${JSON.stringify(d.resume_recommendation)}`),
          h('p', `interview_risks: ${JSON.stringify(d.interview_risks)}`),
          h('p', `improvement_suggestions: ${JSON.stringify(d.improvement_suggestions)}`),
          h('p', `overall_assessment: ${JSON.stringify(d.overall_assessment)}`),
          h('p', { style: 'margin-top: 8px; color: #999;' }, `data keys: ${Object.keys(d).join(', ')}`),
        ]))
      }

      return h('div', children)
    }
  }
}

// 匹配结果视图
const MatchResultView = {
  props: { data: Object as () => MatchResult },
  setup(props: { data: MatchResult }) {
    return () => {
      const d = props.data
      console.log('[MatchResult] 完整数据:', JSON.parse(JSON.stringify(d)))
      const children: any[] = []

      // ===== 匹配度分数 =====
      const score = d.match_score || 0
      const scoreColor = score >= 80 ? '#52c41a' : score >= 60 ? '#faad14' : '#ff4d4f'
      const scoreLabel = score >= 80 ? '高度匹配' : score >= 60 ? '基本匹配' : '匹配度较低'

      children.push(h('div', { style: 'text-align: center; padding: 30px 0;' }, [
        // 环形分数
        h('div', { style: `display: inline-flex; align-items: center; justify-content: center; width: 140px; height: 140px; border-radius: 50%; border: 8px solid ${scoreColor}; margin-bottom: 12px;` }, [
          h('span', { style: `font-size: 42px; font-weight: 700; color: ${scoreColor}; line-height: 1;` }, `${score}%`),
        ]),
        h('div', { style: `font-size: 20px; font-weight: 600; color: ${scoreColor}; margin-bottom: 4px;` }, scoreLabel),
        d.overall_recommendation ? h('p', { style: 'color: #666; font-size: 14px; margin: 0;' }, d.overall_recommendation) : null,
      ]))

      // ===== 分项得分 =====
      if (d.score_breakdown && Object.keys(d.score_breakdown).length > 0) {
        const labels: Record<string, string> = {
          skill_match: '技能匹配', experience_match: '经验匹配',
          education_match: '学历匹配', ats_keyword_match: '关键词覆盖',
        }
        children.push(h('h3', { style: 'margin-top: 8px;' }, '📊 分项得分'))
        children.push(h('div', { style: 'display: flex; flex-wrap: wrap; gap: 12px; margin-bottom: 16px;' },
          Object.entries(d.score_breakdown).map(([key, val]: [string, any]) =>
            h('div', { key, style: 'flex: 1; min-width: 120px; text-align: center; padding: 12px; background: #fafafa; border-radius: 8px;' }, [
              h('div', { style: 'font-size: 24px; font-weight: 700; color: val >= 80 ? "#52c41a" : val >= 60 ? "#faad14" : "#ff4d4f";' }, `${val}%`),
              h('div', { style: 'font-size: 12px; color: #999; margin-top: 4px;' }, labels[key] || key),
              // progress bar
              h('div', { style: 'height: 4px; background: #eee; border-radius: 2px; margin-top: 6px;' }, [
                h('div', { style: `height: 100%; width: ${val}%; background: ${val >= 80 ? '#52c41a' : val >= 60 ? '#faad14' : '#ff4d4f'}; border-radius: 2px;` }),
              ]),
            ])
          )
        ))
      }

      // ===== 优势技能 =====
      const matchingSkills = d.matching_skills
      if (Array.isArray(matchingSkills) && matchingSkills.length > 0) {
        children.push(h('h3', { style: 'color: #52c41a; margin-top: 20px;' }, '✅ 已匹配技能'))
        children.push(h('div', { style: 'display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 8px;' },
          matchingSkills.map((s: any) =>
            h('div', {
              style: 'padding: 4px 12px; background: #f6ffed; border: 1px solid #b7eb8f; border-radius: 16px; font-size: 13px; color: #389e0d;'
            }, `${s.skill}${s.level ? ' (' + s.level + ')' : ''}${s.importance === 'critical' ? ' ⭐' : ''}`)
          )
        ))
      }

      // ===== 部分匹配技能 =====
      const partialSkills = d.partial_match_skills
      if (Array.isArray(partialSkills) && partialSkills.length > 0) {
        children.push(h('h3', { style: 'color: #faad14; margin-top: 20px;' }, '⚠️ 部分匹配 — 需要提升'))
        partialSkills.forEach((s: any) => {
          children.push(h('div', {
            style: 'background: #fffbe6; border-left: 3px solid #faad14; padding: 10px 14px; margin-bottom: 8px; border-radius: 4px;'
          }, [
            h('div', { style: 'font-weight: 600; margin-bottom: 4px;' }, `${s.skill}: ${s.current_level || '?'} → ${s.required_level || '?'}`),
            s.gap ? h('p', { style: 'color: #666; font-size: 13px; margin: 0;' }, `差距: ${s.gap}`) : null,
          ]))
        })
      }

      // ===== 缺失技能 + 学习建议 =====
      const missingSkills = d.missing_skills
      if (Array.isArray(missingSkills) && missingSkills.length > 0) {
        children.push(h('h3', { style: 'color: #ff4d4f; margin-top: 20px;' }, '🎯 缺失技能 — 学习建议'))
        missingSkills.forEach((s: any) => {
          children.push(h('div', {
            style: 'background: #fff2f0; border-left: 3px solid #ff4d4f; padding: 12px 14px; margin-bottom: 10px; border-radius: 6px;'
          }, [
            h('div', { style: 'font-weight: 600; font-size: 15px; margin-bottom: 6px; color: #cf1322;' },
              `${s.skill}${s.importance ? ' [' + s.importance + '优先级]' : ''}`
            ),
            s.suggestion ? h('p', { style: 'color: #333; font-size: 14px; margin: 0 0 6px;' }, `📝 ${s.suggestion}`) : null,
            s.learning_path ? h('p', { style: 'color: #666; font-size: 12px; margin: 0; background: #fff; padding: 8px; border-radius: 4px;' }, `📖 学习路径: ${s.learning_path}`) : null,
          ]))
        })
      }

      // ===== 优势 & 风险 =====
      if (Array.isArray(d.advantages) && d.advantages.length > 0) {
        children.push(h('h3', { style: 'color: #52c41a; margin-top: 20px;' }, '💪 应聘优势'))
        d.advantages.forEach((a: string) => {
          children.push(h('div', {
            style: 'padding: 8px 12px; margin-bottom: 4px; color: #389e0d; font-size: 14px;'
          }, `✓ ${a}`))
        })
      }
      if (Array.isArray(d.risks) && d.risks.length > 0) {
        children.push(h('h3', { style: 'color: #ff4d4f; margin-top: 16px;' }, '⚠️ 潜在风险'))
        d.risks.forEach((r: string) => {
          children.push(h('div', {
            style: 'padding: 8px 12px; margin-bottom: 4px; color: #cf1322; font-size: 14px;'
          }, `✗ ${r}`))
        })
      }

      // ===== 准备建议 =====
      if (Array.isArray(d.preparation_suggestions) && d.preparation_suggestions.length > 0) {
        children.push(h('h3', { style: 'margin-top: 20px;' }, '📋 面试准备建议'))
        d.preparation_suggestions.forEach((s: string) => {
          children.push(h('div', {
            style: 'background: #f0f5ff; border-left: 3px solid #1677ff; padding: 8px 14px; margin-bottom: 6px; border-radius: 4px; font-size: 14px;'
          }, s))
        })
      }

      // DEBUG
      if (children.length === 0) {
        children.push(h('div', { style: 'color: #ff4d4f; padding: 16px; background: #fff2f0; border-radius: 8px;' }, [
          h('h3', '[DEBUG] 匹配数据为空'),
          h('p', `data keys: ${Object.keys(d).join(', ')}`),
          h('p', `match_score: ${d.match_score}`),
        ]))
      }

      return h('div', children)
    }
  }
}

// 面试视图
const InterviewView = {
  props: { data: Object as () => InterviewResult },
  setup(props: { data: InterviewResult }) {
    return () => {
      const d = props.data
      const questions = d.questions || []

      const children: any[] = []

      // 概览信息
      if (d.total_questions) {
        children.push(
          h('div', {
            style: 'text-align: center; padding: 16px 20px; background: #f0f5ff; border-radius: 10px; margin-bottom: 20px;'
          }, [
            h('span', { style: 'font-size: 24px; font-weight: 700; color: #1677ff;' }, `${d.total_questions} 题`),
            h('span', { style: 'font-size: 14px; color: #666; margin-left: 12px;' }, d.estimated_duration ? `预估 ${d.estimated_duration}` : ''),
          ])
        )
      }

      // 自我介绍提示
      if (d.self_introduction_hint) {
        children.push(
          h('div', {
            style: 'background: #f0f5ff; border-left: 4px solid #1677ff; padding: 12px 16px; margin-bottom: 20px; border-radius: 6px;'
          }, [
            h('h4', { style: 'margin: 0 0 6px; color: #1677ff;' }, '🗣️ 自我介绍要点'),
            h('p', { style: 'margin: 0; color: #333; line-height: 1.8;' }, d.self_introduction_hint),
          ])
        )
      }

      // 题目列表
      questions.forEach((q: any, i: number) => {
        const typeColor = q.type === '技术问题' ? '#1677ff'
          : q.type === '项目深挖' ? '#52c41a'
          : q.type === '八股文' ? '#722ed1'
          : q.type === '行为面试' ? '#fa8c16'
          : q.type === '系统设计' ? '#eb2f96'
          : '#666'

        children.push(
          h('div', {
            key: i,
            style: 'margin-bottom: 16px; padding: 20px; background: #fff; border: 1px solid #e8e8e8; border-radius: 10px; box-shadow: 0 2px 8px rgba(0,0,0,0.06);'
          }, [
            // 题号 + 标签
            h('div', { style: 'display: flex; align-items: center; gap: 10px; margin-bottom: 12px;' }, [
              h('span', { style: 'font-size: 18px; font-weight: 700; color: #333;' }, `第 ${i + 1} 题`),
              h('span', {
                style: `padding: 2px 10px; border-radius: 12px; font-size: 12px; font-weight: 600; color: #fff; background: ${typeColor};`
              }, q.type || '题目'),
              q.category ? h('span', {
                style: 'padding: 2px 10px; border-radius: 12px; font-size: 12px; background: #f0f0f0; color: #666;'
              }, q.category) : null,
              q.difficulty ? h('span', {
                style: 'padding: 2px 10px; border-radius: 12px; font-size: 12px; font-weight: 500;'
                + (q.difficulty === '困难' ? 'color: #ff4d4f; background: #fff2f0;' : q.difficulty === '中等' ? 'color: #fa8c16; background: #fff7e6;' : 'color: #52c41a; background: #f6ffed;')
              }, `🔴 ${q.difficulty}`) : null,
            ].filter(Boolean)),

            // 问题内容
            h('div', {
              style: 'font-size: 16px; font-weight: 600; color: #1a1a1a; line-height: 1.8; margin-bottom: 14px; padding: 12px; background: #fafafa; border-radius: 8px;'
            }, q.question || '(暂无题目内容)'),

            // 期望回答要点
            q.expected_points?.length
              ? h('div', { style: 'margin-top: 12px;' }, [
                  h('p', { style: 'font-weight: 600; color: #52c41a; margin-bottom: 8px;' }, '✅ 期望回答要点：'),
                  ...q.expected_points.map((p: string, j: number) =>
                    h('div', {
                      key: j,
                      style: 'padding: 6px 12px; margin-bottom: 4px; font-size: 13px; color: #595959; background: #f6ffed; border-radius: 4px;'
                    }, `• ${p}`)
                  ),
                ])
              : null,

            // 追问
            q.follow_up
              ? h('div', {
                  style: 'margin-top: 12px; padding: 10px 14px; background: #fffbe6; border-left: 3px solid #faad14; border-radius: 4px;'
                }, [
                  h('span', { style: 'font-weight: 600; color: #faad14; font-size: 13px;' }, '🔍 追问：'),
                  h('span', { style: 'color: #333; font-size: 13px; margin-left: 6px;' }, q.follow_up),
                ])
              : null,
          ])
        )
      })

      // 最终评估（如果有）
      if (d.overall_score) {
        children.push(
          h('div', {
            style: 'margin-top: 24px; padding: 20px; background: linear-gradient(135deg, #f0f5ff 0%, #e6f0ff 100%); border-radius: 12px; border: 2px solid #1677ff;'
          }, [
            h('h3', { style: 'margin: 0 0 16px; color: #1677ff; text-align: center;' }, '📊 综合评估'),
            h('div', { style: 'text-align: center; margin-bottom: 16px;' }, [
              h('span', { style: 'font-size: 48px; font-weight: 800; color: #1677ff;' }, `${d.overall_score}`),
              h('span', { style: 'font-size: 16px; color: #666; margin-left: 4px;' }, '分'),
            ]),

            d.dimension_scores ? h('div', { style: 'margin-bottom: 16px;' },
              Object.entries(d.dimension_scores).map(([k, v]: [string, any]) =>
                h('div', { key: k, style: 'display: flex; justify-content: space-between; padding: 6px 0; border-bottom: 1px dashed #d9d9d9; font-size: 14px;' }, [
                  h('span', { style: 'color: #333;' }, k),
                  h('span', { style: 'font-weight: 600; color: #1677ff;' }, `${v} 分`),
                ])
              )
            ) : null,

            Array.isArray(d.strengths) && d.strengths.length > 0 ? h('div', { style: 'margin-bottom: 12px;' }, [
              h('p', { style: 'font-weight: 600; color: #52c41a; margin-bottom: 6px;' }, '💪 优势'),
              ...d.strengths.map((s: string, j: number) => h('p', { key: j, style: 'color: #333; font-size: 13px; margin: 2px 0;' }, `✓ ${s}`)),
            ]) : null,

            Array.isArray(d.weaknesses) && d.weaknesses.length > 0 ? h('div', { style: 'margin-bottom: 12px;' }, [
              h('p', { style: 'font-weight: 600; color: #ff4d4f; margin-bottom: 6px;' }, '⚠️ 不足'),
              ...d.weaknesses.map((s: string, j: number) => h('p', { key: j, style: 'color: #333; font-size: 13px; margin: 2px 0;' }, `✗ ${s}`)),
            ]) : null,

            d.final_advice ? h('p', { style: 'color: #333; font-style: italic; padding: 10px; background: #fff; border-radius: 6px; line-height: 1.8;' }, `💡 ${d.final_advice}`) : null,
          ])
        )
      }

      return h('div', children)
    }
  }
}

// ============ 生命周期 ============

onMounted(() => {
  const data = sessionStorage.getItem('careerResult')
  if (data) {
    try {
      resultData.value = JSON.parse(data)
      // 默认打开第一个有数据的 tab
      const tabs = availableTabs.value
      if (tabs.length > 0) {
        activeTab.value = tabs[0].key
      }
    } catch {
      resultData.value = null
    }
  }
})

function goBack() {
  router.push('/')
}
</script>

<style scoped>
.result-container {
  min-height: 100vh;
  background: linear-gradient(135deg, #f0f5ff 0%, #e6f0ff 100%);
  padding: 30px 20px;
}
.page-header {
  max-width: 1200px;
  margin: 0 auto 20px;
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.back-btn { border-radius: 8px; }
.header-title { font-size: 20px; font-weight: 600; color: #1677ff; }
.content-wrapper { max-width: 1200px; margin: 0 auto; }
.tabs-card { border-radius: 12px; }
</style>
