import axios from 'axios'

export const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000'
export const WS_BASE = API_BASE.replace(/^http/, 'ws')

export const api = axios.create({ baseURL: API_BASE })

// Attach admin token if present.
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('vs-token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

export interface AnalysisResult {
  result: 'AUTHENTIC' | 'DEEPFAKE' | 'UNCERTAIN'
  confidence: number
  model_version: string
  processing_time_ms: number
  metadata?: Record<string, unknown>
  perplexity?: number
  burstiness?: number
  linguistic_features?: Record<string, unknown>
  frame_count?: number
  sampled_frames?: number
}

export async function analyzeFile(
  modality: 'audio' | 'image' | 'video',
  file: File
): Promise<AnalysisResult> {
  const form = new FormData()
  form.append('file', file)
  const { data } = await api.post(`/api/v1/analyze/${modality}`, form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data
}

export async function analyzeText(text: string): Promise<AnalysisResult> {
  const { data } = await api.post('/api/v1/analyze/text', { text })
  return data
}

export interface AuditEntry {
  id: number; timestamp: string; modality: string; filename: string
  result: string; confidence: number; processing_time_ms: number
  file_size_bytes: number; model_version: string
}

export async function getAuditLogs(modality?: string, result?: string) {
  const { data } = await api.get('/api/v1/audit/logs', { params: { modality, result } })
  return data as { logs: AuditEntry[]; total_count: number }
}

export async function login(username: string, password: string) {
  const { data } = await api.post('/api/v1/auth/login', { username, password })
  localStorage.setItem('vs-token', data.access_token)
  return data
}

export function logout() { localStorage.removeItem('vs-token') }
export function isLoggedIn() { return !!localStorage.getItem('vs-token') }

export async function startTraining(modality: string) {
  const { data } = await api.post('/api/v1/admin/training/start', { modality })
  return data
}
export async function abortTraining(jobId: string) {
  const { data } = await api.post(`/api/v1/admin/training/abort/${jobId}`)
  return data
}
export async function rollback(modality: string, target_version?: string) {
  const { data } = await api.post('/api/v1/admin/rollback', { modality, target_version })
  return data
}
export async function getCheckpoints(modality?: string) {
  const { data } = await api.get('/api/v1/admin/checkpoints', { params: { modality } })
  return data
}
export async function getSystemStats() {
  const { data } = await api.get('/api/v1/admin/system/stats')
  return data
}
export async function getPublicStats() {
  const { data } = await api.get('/api/v1/stats/public')
  return data
}
