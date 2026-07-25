// CareerPilot AI TypeScript 类型定义

// ============ 请求类型 ============

export interface CareerRequest {
  resume_file?: File
  jd_text?: string
  github_url?: string
  need_interview?: boolean
}

// ============ 分析结果类型 ============

export interface ResumeAnalysis {
  skills: string[]
  skill_categories: Record<string, string[]>
  projects: ProjectItem[]
  work_experience: Record<string, any>
  education: Record<string, string>
  optimization_suggestions: Record<string, string>[]
  overall_assessment: string
}

export interface ProjectItem {
  name: string
  tech_stack: string[]
  description: string
}

export interface TechStackItem {
  name: string
  level: number
  required: boolean
  description: string
}

export interface JDAnalysis {
  position_title: string
  company: string
  tech_stack: TechStackItem[]
  skill_categories: Record<string, string[]>
  experience_required: Record<string, any>
  learning_suggestions: Record<string, string>[]
  role_summary: string
}

export interface GitHubAnalysis {
  repo_info: Record<string, any>
  strengths: Record<string, string>[]
  weaknesses: Record<string, string>[]
  resume_recommendation: Record<string, any>
  interview_risks: Record<string, string>[]
  improvement_suggestions: Record<string, string>[]
  overall_assessment: string
}

export interface MatchResult {
  match_score: number
  score_breakdown: Record<string, number>
  matching_skills: Record<string, string>[]
  missing_skills: Record<string, string>[]
  partial_match_skills: Record<string, string>[]
  advantages: string[]
  risks: string[]
  overall_recommendation: string
  preparation_suggestions: string[]
}

export interface InterviewResult {
  self_introduction_hint?: string
  questions: Record<string, any>[]
  total_questions: number
  estimated_duration: string
  overall_score?: number
  dimension_scores?: Record<string, number>
  strengths?: string[]
  weaknesses?: string[]
  final_advice?: string
}

// ============ 响应类型 ============

export interface CareerResponse {
  success: boolean
  message: string
  data?: CareerResultData
  error?: string
}

export interface CareerResultData {
  resume_analysis?: ResumeAnalysis
  jd_analysis?: JDAnalysis
  github_analysis?: GitHubAnalysis
  match_result?: MatchResult
  interview_result?: InterviewResult
}


// ============ SSE 事件类型 ============

export interface SSEEvent {
  type: 'token' | 'node_start' | 'node_complete' | 'complete' | 'error'
  node?: string
  content?: string
  message?: string
}

// ============ 认证类型 ============

export interface TokenResponse {
  access_token: string
  token_type: string
  username: string
}

export interface UserResponse {
  id: number
  username: string
  email: string
  created_at: string
}

// ============ 历史类型 ============

export interface HistoryItem {
  id: number
  title: string
  created_at: string
  has_match: boolean
  match_score: number | null
}

export interface HistoryListResponse {
  total: number
  items: HistoryItem[]
}

export interface HistoryDetailResponse {
  id: number
  title: string
  input_info: Record<string, any>
  result_data: CareerResultData
  created_at: string
}
