import axios from 'axios'
import type { CareerResponse, TokenResponse, UserResponse, HistoryListResponse, HistoryDetailResponse } from '@/types'

// 开发环境通过 Vite proxy，生产环境需要配置完整 URL
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || ''

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 300000, // 5 分钟超时（Agent 调用可能较慢）
})

// ============ 请求拦截器：自动携带 JWT Token ============
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// ============ 同步分析 ============

export async function analyzeSync(
  resumeFile?: File,
  jdText?: string,
  githubUrl?: string,
  needInterview?: boolean
): Promise<CareerResponse> {
  const form = new FormData()
  if (resumeFile) form.append('resume_file', resumeFile)
  if (jdText) form.append('jd_text', jdText)
  if (githubUrl) form.append('github_url', githubUrl)
  if (needInterview) form.append('need_interview', 'true')

  const response = await apiClient.post<CareerResponse>('/api/career/analyze/sync', form)
  return response.data
}

// ============ 流式分析 ============

export function analyzeStream(
  resumeFile?: File,
  jdText?: string,
  githubUrl?: string,
  needInterview?: boolean
): { url: string; body: FormData } {
  const form = new FormData()
  if (resumeFile) form.append('resume_file', resumeFile)
  if (jdText) form.append('jd_text', jdText)
  if (githubUrl) form.append('github_url', githubUrl)
  if (needInterview) form.append('need_interview', 'true')

  return {
    url: `${API_BASE_URL}/api/career/analyze`,
    body: form,
  }
}

// ============ 健康检查 ============

export async function healthCheck(): Promise<any> {
  const response = await apiClient.get('/health')
  return response.data
}

// ============ 用户认证 ============

export async function register(username: string, email: string, password: string): Promise<TokenResponse> {
  const response = await apiClient.post<TokenResponse>('/api/auth/register', { username, email, password })
  return response.data
}

export async function login(username: string, password: string): Promise<TokenResponse> {
  const response = await apiClient.post<TokenResponse>('/api/auth/login', { username, password })
  return response.data
}

export async function getMe(): Promise<UserResponse> {
  const response = await apiClient.get<UserResponse>('/api/auth/me')
  return response.data
}

// ============ 分析历史 ============

export async function getHistoryList(page = 1, pageSize = 20): Promise<HistoryListResponse> {
  const response = await apiClient.get<HistoryListResponse>('/api/history', {
    params: { page, page_size: pageSize },
  })
  return response.data
}

export async function getHistoryDetail(id: number): Promise<HistoryDetailResponse> {
  const response = await apiClient.get<HistoryDetailResponse>(`/api/history/${id}`)
  return response.data
}

export async function deleteHistory(id: number): Promise<void> {
  await apiClient.delete(`/api/history/${id}`)
}

export default apiClient
