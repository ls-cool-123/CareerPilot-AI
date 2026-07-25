<template>
  <div class="history-container">
    <a-card class="history-card" :bordered="false">
      <div class="history-header">
        <h2>📋 分析历史</h2>
        <a-button @click="$router.push('/')">返回首页</a-button>
      </div>

      <a-divider />

      <!-- 空状态 -->
      <a-empty v-if="!loading && items.length === 0" description="暂无分析记录" />

      <!-- 列表 -->
      <a-spin :spinning="loading">
        <a-list
          :data-source="items"
          :pagination="{
            current: page,
            pageSize: pageSize,
            total: total,
            showSizeChanger: false,
            onChange: (p: number) => { page = p; fetchList() },
          }"
        >
          <template #renderItem="{ item }">
            <a-list-item
              class="history-item"
              @click="viewDetail(item.id)"
              style="cursor: pointer;"
            >
              <a-list-item-meta>
                <template #title>
                  <span>{{ item.title }}</span>
                  <a-tag v-if="item.has_match" color="blue" style="margin-left: 8px;">
                    匹配度 {{ item.match_score }}%
                  </a-tag>
                </template>
                <template #description>
                  {{ formatTime(item.created_at) }}
                </template>
              </a-list-item-meta>
              <template #actions>
                <a-popconfirm
                  title="确认删除这条记录？"
                  ok-text="删除"
                  cancel-text="取消"
                  @confirm.stop="handleDelete(item.id, $event)"
                >
                  <a-button type="link" danger @click.stop>
                    删除
                  </a-button>
                </a-popconfirm>
              </template>
            </a-list-item>
          </template>
        </a-list>
      </a-spin>
    </a-card>

    <!-- 详情弹窗 -->
    <a-modal
      v-model:open="detailVisible"
      :title="detailTitle"
      width="900px"
      :footer="null"
      :bodyStyle="{ maxHeight: '70vh', overflowY: 'auto' }"
    >
      <a-spin :spinning="detailLoading">
        <template v-if="detailInput">
          <a-tabs v-model:activeKey="detailTab">
            <!-- ===== 原始输入 ===== -->
            <a-tab-pane key="input" tab="📥 原始输入">
              <div v-if="detailInput.resume_text" class="detail-section">
                <h4>📄 简历内容</h4>
                <div class="content-block">{{ detailInput.resume_text }}</div>
              </div>
              <div v-if="detailInput.jd_text" class="detail-section">
                <h4>📋 岗位描述（JD）</h4>
                <div class="content-block">{{ detailInput.jd_text }}</div>
              </div>
              <div v-if="detailInput.github_url" class="detail-section">
                <h4>🔗 GitHub 仓库</h4>
                <a :href="detailInput.github_url" target="_blank">{{ detailInput.github_url }}</a>
              </div>
              <a-empty v-if="!detailInput.resume_text && !detailInput.jd_text && !detailInput.github_url" description="无输入记录" />
            </a-tab-pane>

            <!-- ===== 分析结果 ===== -->
            <a-tab-pane key="result" tab="📊 分析结果">
              <!-- 岗位匹配 -->
              <div v-if="detailData?.match_result" class="detail-section">
                <h4>🎯 岗位匹配</h4>
                <a-descriptions bordered size="small" :column="2" style="margin-bottom: 12px;">
                  <a-descriptions-item label="匹配度">
                    <a-progress :percent="detailData.match_result.match_score || 0" />
                  </a-descriptions-item>
                  <a-descriptions-item label="推荐等级">
                    {{ detailData.match_result.overall_recommendation || '-' }}
                  </a-descriptions-item>
                </a-descriptions>
                <div v-if="detailData.match_result.matching_skills?.length" class="subsection">
                  <strong>✅ 匹配技能：</strong>
                  <a-tag v-for="s in detailData.match_result.matching_skills" :key="s.name" color="green" style="margin: 2px;">{{ s.name }}</a-tag>
                </div>
                <div v-if="detailData.match_result.missing_skills?.length" class="subsection">
                  <strong>❌ 缺失技能：</strong>
                  <a-tag v-for="s in detailData.match_result.missing_skills" :key="s.name" color="red" style="margin: 2px;">{{ s.name }}</a-tag>
                </div>
                <div v-if="detailData.match_result.advantages?.length" class="subsection">
                  <strong>💪 优势：</strong>
                  <ul><li v-for="a in detailData.match_result.advantages" :key="a">{{ a }}</li></ul>
                </div>
                <div v-if="detailData.match_result.risks?.length" class="subsection">
                  <strong>⚠️ 风险：</strong>
                  <ul><li v-for="r in detailData.match_result.risks" :key="r">{{ r }}</li></ul>
                </div>
                <div v-if="detailData.match_result.preparation_suggestions?.length" class="subsection">
                  <strong>📝 准备建议：</strong>
                  <ul><li v-for="s in detailData.match_result.preparation_suggestions" :key="s">{{ s }}</li></ul>
                </div>
              </div>

              <!-- 简历分析 -->
              <div v-if="detailData?.resume_analysis" class="detail-section">
                <h4>📄 简历分析</h4>
                <div v-if="detailData.resume_analysis.skills?.length" class="subsection">
                  <strong>技能列表：</strong>
                  <a-tag v-for="s in detailData.resume_analysis.skills" :key="s" style="margin: 2px;">{{ s }}</a-tag>
                </div>
                <div v-if="detailData.resume_analysis.projects?.length" class="subsection">
                  <strong>项目经验：</strong>
                  <div v-for="p in detailData.resume_analysis.projects" :key="p.name" class="project-item">
                    <span class="project-name">{{ p.name }}</span>
                    <span v-if="p.tech_stack?.length">（{{ p.tech_stack.join('、') }}）</span>
                    <p v-if="p.description" style="color: #666; margin: 4px 0 0 0;">{{ p.description }}</p>
                  </div>
                </div>
                <div v-if="detailData.resume_analysis.overall_assessment" class="subsection">
                  <strong>综合评价：</strong>
                  <p style="white-space: pre-wrap; color: #666;">{{ detailData.resume_analysis.overall_assessment }}</p>
                </div>
              </div>

              <!-- JD 分析 -->
              <div v-if="detailData?.jd_analysis" class="detail-section">
                <h4>📋 JD 分析</h4>
                <div v-if="detailData.jd_analysis.position_title" class="subsection">
                  <strong>岗位：</strong>{{ detailData.jd_analysis.position_title }}
                  <span v-if="detailData.jd_analysis.company"> @ {{ detailData.jd_analysis.company }}</span>
                </div>
                <div v-if="detailData.jd_analysis.tech_stack?.length" class="subsection">
                  <strong>技术要求：</strong>
                  <div v-for="t in detailData.jd_analysis.tech_stack" :key="t.name" style="display: inline-block; margin: 2px;">
                    <a-tag :color="t.required ? 'blue' : 'default'">
                      {{ t.name }} {{ '⭐'.repeat(t.level || 1) }}
                      {{ t.required ? '(必须)' : '(加分)' }}
                    </a-tag>
                  </div>
                </div>
                <div v-if="detailData.jd_analysis.role_summary" class="subsection">
                  <strong>岗位总结：</strong>
                  <p style="white-space: pre-wrap; color: #666;">{{ detailData.jd_analysis.role_summary }}</p>
                </div>
              </div>

              <!-- GitHub 分析 -->
              <div v-if="detailData?.github_analysis" class="detail-section">
                <h4>🔗 GitHub 评估</h4>
                <div v-if="detailData.github_analysis.repo_info" class="subsection">
                  <strong>仓库信息：</strong>
                  <a-descriptions bordered size="small" :column="2" style="margin-top: 8px;">
                    <a-descriptions-item v-for="(v, k) in detailData.github_analysis.repo_info" :key="k" :label="String(k)">
                      {{ typeof v === 'object' ? JSON.stringify(v) : String(v) }}
                    </a-descriptions-item>
                  </a-descriptions>
                </div>
                <div v-if="detailData.github_analysis.strengths?.length" class="subsection">
                  <strong>💪 优点：</strong>
                  <div v-for="s in detailData.github_analysis.strengths" :key="s.point" class="github-point strength">
                    <div class="point-title">✅ {{ s.point }}</div>
                    <div class="point-detail" v-if="s.detail">{{ s.detail }}</div>
                  </div>
                </div>
                <div v-if="detailData.github_analysis.weaknesses?.length" class="subsection">
                  <strong>⚠️ 问题：</strong>
                  <div v-for="w in detailData.github_analysis.weaknesses" :key="w.point" class="github-point weakness">
                    <div class="point-title">❗ {{ w.point }}</div>
                    <div class="point-detail" v-if="w.detail">{{ w.detail }}</div>
                  </div>
                </div>
                <div v-if="detailData.github_analysis.resume_recommendation" class="subsection">
                  <strong>📝 简历适用性：</strong>
                  <a-tag :color="detailData.github_analysis.resume_recommendation.score >= 4 ? 'green' : detailData.github_analysis.resume_recommendation.score >= 3 ? 'orange' : 'red'">
                    {{ '⭐'.repeat(detailData.github_analysis.resume_recommendation.score || 0) }}
                  </a-tag>
                  <p style="color: #666; margin-top: 4px;">{{ detailData.github_analysis.resume_recommendation.reason }}</p>
                </div>
                <div v-if="detailData.github_analysis.interview_risks?.length" class="subsection">
                  <strong>🎤 面试风险：</strong>
                  <div v-for="r in detailData.github_analysis.interview_risks" :key="r.question" class="github-point risk">
                    <div class="point-title">❓ {{ r.question }}</div>
                    <div class="point-detail" v-if="r.context">{{ r.context }}</div>
                  </div>
                </div>
                <div v-if="detailData.github_analysis.improvement_suggestions?.length" class="subsection">
                  <strong>🔧 改进建议：</strong>
                  <div v-for="s in detailData.github_analysis.improvement_suggestions" :key="s.area" class="github-point">
                    <a-tag :color="s.priority === '高' ? 'red' : s.priority === '中' ? 'orange' : 'blue'" style="margin-bottom: 4px;">{{ s.priority }}优先级</a-tag>
                    <strong>{{ s.area }}</strong>
                    <p style="color: #666; margin: 4px 0 0 0;">{{ s.suggestion }}</p>
                  </div>
                </div>
                <div v-if="detailData.github_analysis.overall_assessment" class="subsection">
                  <strong>综合评价：</strong>
                  <p style="white-space: pre-wrap; color: #666;">{{ detailData.github_analysis.overall_assessment }}</p>
                </div>
              </div>

              <a-empty v-if="!hasAnyResult" description="无分析结果" />
            </a-tab-pane>
          </a-tabs>
        </template>
      </a-spin>
    </a-modal>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { message } from 'ant-design-vue'
import { getHistoryList, getHistoryDetail, deleteHistory } from '@/services/api'
import type { HistoryItem, HistoryDetailResponse } from '@/types'

const loading = ref(false)
const items = ref<HistoryItem[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = 20

const detailVisible = ref(false)
const detailLoading = ref(false)
const detailTitle = ref('')
const detailTab = ref('input')
const detailInput = ref<Record<string, any> | null>(null)
const detailData = ref<HistoryDetailResponse['result_data'] | null>(null)

const hasAnyResult = computed(() => {
  const d = detailData.value
  return d && (d.match_result || d.resume_analysis || d.jd_analysis || d.github_analysis)
})

onMounted(() => {
  fetchList()
})

async function fetchList() {
  loading.value = true
  try {
    const result = await getHistoryList(page.value, pageSize)
    items.value = result.items
    total.value = result.total
  } catch (error: any) {
    message.error(error.response?.data?.detail || '加载历史失败')
  } finally {
    loading.value = false
  }
}

async function viewDetail(id: number) {
  detailVisible.value = true
  detailLoading.value = true
  detailInput.value = null
  detailData.value = null
  detailTab.value = 'input'
  try {
    const result = await getHistoryDetail(id)
    detailTitle.value = result.title
    detailInput.value = result.input_info
    detailData.value = result.result_data
  } catch (error: any) {
    message.error('加载详情失败')
    detailVisible.value = false
  } finally {
    detailLoading.value = false
  }
}

async function handleDelete(id: number, event?: Event) {
  if (event) event.stopPropagation()
  try {
    await deleteHistory(id)
    message.success('已删除')
    fetchList()
  } catch (error: any) {
    message.error(error.response?.data?.detail || '删除失败')
  }
}

function formatTime(iso: string): string {
  if (!iso) return '-'
  try {
    return new Date(iso).toLocaleString('zh-CN')
  } catch {
    return iso
  }
}
</script>

<style scoped>
.history-container {
  min-height: 100vh;
  background: #f5f5f5;
  padding: 40px 20px;
}
.history-card {
  max-width: 900px;
  margin: 0 auto;
  border-radius: 12px;
}
.history-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.history-header h2 {
  margin: 0;
}
.history-item {
  padding: 12px 0;
  transition: background 0.2s;
}
.history-item:hover {
  background: #f0f5ff;
}

/* 详情弹窗 */
.detail-section {
  margin-bottom: 24px;
  padding-bottom: 16px;
  border-bottom: 1px solid #f0f0f0;
}
.detail-section:last-child {
  border-bottom: none;
}
.detail-section h4 {
  margin: 0 0 12px 0;
  font-size: 15px;
}
.content-block {
  background: #f8f9fa;
  border-radius: 8px;
  padding: 12px;
  max-height: 300px;
  overflow-y: auto;
  white-space: pre-wrap;
  font-size: 13px;
  color: #333;
  line-height: 1.6;
}
.subsection {
  margin-top: 10px;
}
.subsection ul {
  margin: 4px 0;
  padding-left: 20px;
}
.project-item {
  padding: 6px 0;
}
.project-name {
  font-weight: 600;
}

/* GitHub 分析 */
.github-point {
  padding: 10px 12px;
  margin: 8px 0;
  border-radius: 8px;
  background: #fafafa;
  border-left: 3px solid #ddd;
}
.github-point.strength {
  border-left-color: #52c41a;
}
.github-point.weakness {
  border-left-color: #faad14;
}
.github-point.risk {
  border-left-color: #ff4d4f;
}
.point-title {
  font-weight: 600;
  font-size: 13px;
  margin-bottom: 4px;
}
.point-detail {
  color: #666;
  font-size: 12px;
  line-height: 1.6;
}
</style>
