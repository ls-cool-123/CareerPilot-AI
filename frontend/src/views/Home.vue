<template>
  <div class="home-container">
    <!-- 背景装饰 -->
    <div class="bg-decoration">
      <div class="circle circle-1"></div>
      <div class="circle circle-2"></div>
      <div class="circle circle-3"></div>
    </div>

    <!-- 页面标题 -->
    <div class="page-header">
      <h1 class="page-title">CareerPilot AI</h1>
      <p class="page-subtitle">基于 LangGraph 的多智能体求职助手 —— 简历优化 · JD分析 · GitHub评估 · 岗位匹配 · 模拟面试</p>
    </div>

    <a-card class="main-card" :bordered="false">
      <!-- 功能卡片入口 -->
      <div class="feature-cards">
        <a-card
          v-for="card in featureCards"
          :key="card.key"
          hoverable
          class="feature-card"
          :class="{ active: activeTab === card.key }"
          @click="activeTab = card.key"
        >
          <div class="card-icon">{{ card.icon }}</div>
          <div class="card-title">{{ card.title }}</div>
          <div class="card-desc">{{ card.desc }}</div>
        </a-card>
      </div>

      <a-divider />

      <!-- 输入区域 -->
      <div class="input-section">
        <!-- 简历上传 -->
        <div v-show="activeTab === 'resume' || activeTab === 'match'" class="input-block">
          <div class="input-label">
            <span class="label-icon">📄</span> 上传简历（PDF）
          </div>
          <a-upload-dragger
            v-model:fileList="fileList"
            :before-upload="() => false"
            :max-count="1"
            accept=".pdf"
            @change="handleFileChange"
          >
            <p class="upload-icon">📁</p>
            <p class="upload-text">点击或拖拽 PDF 文件到此区域</p>
            <p class="upload-hint">支持 PDF 格式，最大 10MB</p>
          </a-upload-dragger>
        </div>

        <!-- JD 输入 -->
        <div v-show="activeTab === 'jd' || activeTab === 'match'" class="input-block">
          <div class="input-label">
            <span class="label-icon">📋</span> 岗位描述（JD）
          </div>
          <a-textarea
            v-model:value="jdText"
            placeholder="粘贴岗位描述（JD）...&#10;&#10;例如：&#10;岗位：Python 后端开发工程师&#10;要求：3年以上 Python 经验，熟悉 FastAPI/Flask，有 PostgreSQL 和 Redis 经验..."
            :rows="6"
            class="jd-textarea"
          />
        </div>

        <!-- GitHub URL -->
        <div v-show="activeTab === 'github'" class="input-block">
          <div class="input-label">
            <span class="label-icon">🔗</span> GitHub 仓库 URL
          </div>
          <a-input
            v-model:value="githubUrl"
            placeholder="https://github.com/username/repo"
            class="github-input"
            size="large"
          >
            <template #prefix>
              <span style="color: #999;">🌐</span>
            </template>
          </a-input>
        </div>

        <!-- 面试选项 -->
        <div v-show="activeTab === 'match'" class="input-block">
          <a-checkbox v-model:checked="needInterview">
            <span class="label-icon">💬</span> 生成模拟面试题
          </a-checkbox>
        </div>
      </div>

      <!-- 操作按钮 -->
      <div class="action-section">
        <a-space size="middle" direction="vertical" style="width: 100%;">
          <!-- 登录提示 -->
          <div v-if="!isLoggedIn" style="margin-bottom: 8px;">
            <a-alert
              message="💡 登录后可以保存分析历史记录"
              type="info"
              show-icon
              :closeable="false"
            >
              <template #action>
                <a-button size="small" type="primary" @click="$router.push('/login')">
                  去登录
                </a-button>
              </template>
            </a-alert>
          </div>
          <a-button
            type="primary"
            size="large"
            :loading="analyzing"
            :disabled="!canAnalyze"
            @click="startAnalysis"
            class="analyze-btn"
          >
            <template v-if="!analyzing">
              🚀 开始分析
            </template>
            <template v-else>
              分析中...
            </template>
          </a-button>
          <a-button
            v-if="!canAnalyze"
            size="large"
            disabled
          >
            请至少提供简历、JD 或 GitHub URL 中的一项
          </a-button>
        </a-space>
      </div>

      <!-- 流式输出区域 -->
      <div v-if="streamOutput.length > 0 || analyzing" class="stream-section">
        <a-divider>分析进度</a-divider>
        <div class="stream-output">
          <div
            v-for="(msg, i) in streamOutput"
            :key="i"
            class="stream-message"
            :class="'msg-' + msg.type"
          >
            <span v-if="msg.type === 'node_start'" class="node-tag start">
              🔄 {{ getNodeLabel(msg.node!) }} 开始...
            </span>
            <span v-else-if="msg.type === 'node_complete'" class="node-tag complete">
              ✅ {{ getNodeLabel(msg.node!) }} 完成
            </span>
            <span v-else-if="msg.type === 'token'" class="token-text">
              {{ msg.content }}
            </span>
            <span v-else-if="msg.type === 'error'" class="error-text">
              ❌ {{ msg.message }}
            </span>
          </div>
        </div>
      </div>
    </a-card>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import { message } from 'ant-design-vue'
import type { UploadChangeParam } from 'ant-design-vue'
import { analyzeSync } from '@/services/api'
import type { SSEEvent } from '@/types'

const router = useRouter()

// ============ 登录状态 ============

const isLoggedIn = ref(!!localStorage.getItem('token'))

// ============ 状态 ============

const activeTab = ref('resume')
const fileList = ref<any[]>([])
const resumeFile = ref<File | undefined>()
const jdText = ref('')
const githubUrl = ref('')
const needInterview = ref(false)
const analyzing = ref(false)
const streamOutput = ref<SSEEvent[]>([])

// ============ 功能卡片 ============

const featureCards = [
  { key: 'resume', icon: '📄', title: '简历分析', desc: '技能提取 · 项目经验 · 优化建议' },
  { key: 'jd', icon: '📋', title: 'JD 分析', desc: '技术栈拆解 · 技能权重 · 学习建议' },
  { key: 'github', icon: '🔗', title: 'GitHub 评估', desc: '项目分析 · 面试风险 · 改进建议' },
  { key: 'match', icon: '🎯', title: '岗位匹配', desc: '技能覆盖 · 匹配度 · 缺失技能' },
]

// ============ 计算属性 ============

const canAnalyze = computed(() => {
  return resumeFile.value || jdText.value.trim() || githubUrl.value.trim()
})

// ============ 事件处理 ============

function handleFileChange(info: UploadChangeParam) {
  const file = info.file.originFileObj || info.file
  if (file && file.name?.toLowerCase().endsWith('.pdf')) {
    resumeFile.value = file as unknown as File
  } else {
    message.warning('请选择 PDF 文件')
  }
}

const nodeLabels: Record<string, string> = {
  resume: '简历分析',
  jd_analysis: 'JD 分析',
  github: 'GitHub 分析',
  job_match: '岗位匹配',
  interview: '模拟面试',
  summarize: '汇总',
}

function getNodeLabel(node: string): string {
  return nodeLabels[node] || node
}

async function startAnalysis() {
  if (!canAnalyze.value) return

  analyzing.value = true
  streamOutput.value = [
    { type: 'node_start', node: '__start__', content: '开始分析...' }
  ]

  try {
    const result = await analyzeSync(
      resumeFile.value,
      jdText.value.trim() || undefined,
      githubUrl.value.trim() || undefined,
      needInterview.value
    )

    if (result.success && result.data) {
      streamOutput.value.push({
        type: 'node_complete', node: '__all__', content: '分析完成'
      })

      // 存到 sessionStorage，跳转结果页
      sessionStorage.setItem('careerResult', JSON.stringify(result.data))
      message.success('分析完成！')

      setTimeout(() => {
        router.push('/result')
      }, 500)
    } else {
      streamOutput.value.push({
        type: 'error', message: result.message || '分析失败'
      })
      message.error(result.message || '分析失败')
    }
  } catch (error: any) {
    streamOutput.value.push({
      type: 'error', message: error.message || '分析失败'
    })
    message.error(error.message || '分析失败')
  } finally {
    analyzing.value = false
  }
}
</script>

<style scoped>
.home-container {
  min-height: 100vh;
  background: linear-gradient(135deg, #1677ff 0%, #0958d9 100%);
  padding: 60px 20px;
  position: relative;
  overflow: hidden;
}

/* 背景装饰 */
.bg-decoration {
  position: absolute;
  top: 0; left: 0;
  width: 100%; height: 100%;
  pointer-events: none;
  overflow: hidden;
}
.circle {
  position: absolute;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.08);
  animation: float 20s infinite ease-in-out;
}
.circle-1 { width: 300px; height: 300px; top: -100px; left: -100px; }
.circle-2 { width: 200px; height: 200px; top: 50%; right: -50px; animation-delay: 5s; }
.circle-3 { width: 150px; height: 150px; bottom: -50px; left: 30%; animation-delay: 10s; }
@keyframes float {
  0%, 100% { transform: translateY(0) rotate(0deg); }
  50% { transform: translateY(-30px) rotate(180deg); }
}

/* 页面标题 */
.page-header {
  text-align: center;
  margin-bottom: 40px;
  position: relative;
  z-index: 1;
}
.page-title {
  font-size: 48px;
  font-weight: 800;
  color: #ffffff;
  margin-bottom: 12px;
  text-shadow: 2px 2px 4px rgba(0,0,0,0.2);
}
.page-subtitle {
  font-size: 16px;
  color: rgba(255,255,255,0.9);
  margin: 0;
}

/* 主卡片 */
.main-card {
  max-width: 1000px;
  margin: 0 auto;
  border-radius: 16px;
  position: relative;
  z-index: 1;
  box-shadow: 0 20px 60px rgba(0,0,0,0.3);
}

/* 功能卡片 */
.feature-cards {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}
.feature-card {
  flex: 1;
  min-width: 160px;
  text-align: center;
  cursor: pointer;
  border: 2px solid transparent;
  transition: all 0.3s;
}
.feature-card:hover,
.feature-card.active {
  border-color: #1677ff;
  background: #f0f5ff;
}
.card-icon { font-size: 32px; margin-bottom: 8px; }
.card-title { font-size: 15px; font-weight: 600; color: #333; margin-bottom: 4px; }
.card-desc { font-size: 12px; color: #999; line-height: 1.4; }

/* 输入区域 */
.input-section { margin: 20px 0; }
.input-block { margin-bottom: 20px; }
.input-label {
  font-size: 15px; font-weight: 600; color: #333;
  margin-bottom: 8px; display: flex; align-items: center; gap: 6px;
}
.label-icon { font-size: 20px; }

/* 文件上传 */
.upload-icon { font-size: 40px; margin: 8px 0; }
.upload-text { font-size: 14px; color: #666; margin: 4px 0; }
.upload-hint { font-size: 12px; color: #999; }

/* JD 和 GitHub 输入 */
.jd-textarea :deep(.ant-input) {
  border-radius: 8px; font-size: 14px;
}
.github-input :deep(.ant-input) {
  border-radius: 8px;
}

/* 操作按钮 */
.action-section {
  text-align: center;
  margin: 24px 0;
}
.analyze-btn {
  height: 48px; padding: 0 40px;
  border-radius: 24px; font-size: 16px; font-weight: 600;
  background: linear-gradient(135deg, #1677ff 0%, #0958d9 100%);
  border: none;
}

/* 流式输出 */
.stream-section { margin-top: 16px; }
.stream-output {
  max-height: 300px; overflow-y: auto;
  background: #f8f9fa; border-radius: 8px; padding: 16px;
  font-family: monospace; font-size: 13px;
}
.stream-message { margin-bottom: 4px; line-height: 1.6; }
.node-tag {
  display: inline-block;
  padding: 2px 8px; border-radius: 4px; font-size: 12px;
}
.node-tag.start { background: #fff7e6; color: #d46b08; }
.node-tag.complete { background: #f6ffed; color: #389e0d; }
.token-text { color: #333; }
.error-text { color: #ff4d4f; }
</style>
