import axios from 'axios'
import { useAuthStore } from '../store/authStore'

const api = axios.create({
  baseURL: '/api',
  headers: {
    'Content-Type': 'application/json',
  },
})

// Request interceptor for auth token
api.interceptors.request.use((config) => {
  const token = useAuthStore.getState().token
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// Response interceptor for error handling
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      useAuthStore.getState().logout()
    }
    return Promise.reject(error)
  }
)

// Auth
export const authApi = {
  login: (email: string, password: string) =>
    api.post('/auth/login', new URLSearchParams({ username: email, password }), {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    }),
  register: (email: string, password: string, fullName: string) =>
    api.post('/auth/register', { email, password, full_name: fullName }),
  me: () => api.get('/auth/me'),
}

// Projects
export const projectsApi = {
  list: () => api.get('/projects'),
  get: (id: string) => api.get(`/projects/${id}`),
  create: (data: { name: string; description?: string; genre?: string }) =>
    api.post('/projects', data),
  update: (id: string, data: any) => api.patch(`/projects/${id}`, data),
  delete: (id: string) => api.delete(`/projects/${id}`),
  importScript: (id: string, file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post(`/projects/${id}/import-script`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  importStoryboard: (id: string, files: File[]) => {
    const formData = new FormData()
    files.forEach((file) => formData.append('files', file))
    return api.post(`/projects/${id}/import-storyboard`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
}

// Scenes
export const scenesApi = {
  list: (projectId: string) => api.get(`/scenes/project/${projectId}`),
  get: (id: string) => api.get(`/scenes/${id}`),
  create: (data: any) => api.post('/scenes', data),
  update: (id: string, data: any) => api.patch(`/scenes/${id}`, data),
  delete: (id: string) => api.delete(`/scenes/${id}`),
  planShots: (id: string) => api.post(`/scenes/${id}/plan-shots`),
}

// Shots
export const shotsApi = {
  list: (sceneId: string) => api.get(`/shots/scene/${sceneId}`),
  get: (id: string) => api.get(`/shots/${id}`),
  create: (data: any) => api.post('/shots', data),
  update: (id: string, data: any) => api.patch(`/shots/${id}`, data),
  delete: (id: string) => api.delete(`/shots/${id}`),
  generatePrompt: (id: string) => api.post(`/shots/${id}/generate-prompt`),
}

// Characters
export const charactersApi = {
  list: (projectId: string) => api.get(`/characters/project/${projectId}`),
  get: (id: string) => api.get(`/characters/${id}`),
  create: (data: any) => api.post('/characters', data),
  update: (id: string, data: any) => api.patch(`/characters/${id}`, data),
  delete: (id: string) => api.delete(`/characters/${id}`),
  uploadReference: (id: string, file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post(`/characters/${id}/reference-image`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  getPrompt: (id: string) => api.get(`/characters/${id}/prompt`),
}

// Generation
export const generationApi = {
  generateShot: (shotId: string, params?: any) =>
    api.post('/generation/shot', { shot_id: shotId, ...params }),
  generateBatch: (shotIds: string[], params?: any) =>
    api.post('/generation/batch', { shot_ids: shotIds, parameters: params }),
  getJob: (jobId: string) => api.get(`/generation/job/${jobId}`),
  listJobs: (status?: string) =>
    api.get('/generation/jobs', { params: { status } }),
  cancelJob: (jobId: string) => api.post(`/generation/job/${jobId}/cancel`),
  generateAudio: (shotId: string) => api.post(`/generation/shot/${shotId}/audio`),
}

// Export
export const exportApi = {
  exportProject: (projectId: string, format: string) =>
    api.post('/export/project', { project_id: projectId, format }),
  exportSequence: (sceneIds: string[], format: string) =>
    api.post('/export/sequence', { scene_ids: sceneIds, format }),
  getTimeline: (projectId: string) => api.get(`/export/timeline/${projectId}`),
  getAudioPlan: (projectId: string) => api.get(`/export/audio-plan/${projectId}`),
}

// Collaboration
export const collaborationApi = {
  createTeam: (name: string, description?: string) =>
    api.post('/collaboration/teams', { name, description }),
  listTeams: () => api.get('/collaboration/teams'),
  getTeam: (id: string) => api.get(`/collaboration/teams/${id}`),
  getTeamMembers: (teamId: string) =>
    api.get(`/collaboration/teams/${teamId}/members`),
  addTeamMember: (teamId: string, email: string, role: string) =>
    api.post(`/collaboration/teams/${teamId}/members`, { email, role }),
  removeTeamMember: (teamId: string, userId: string) =>
    api.delete(`/collaboration/teams/${teamId}/members/${userId}`),
  shareProject: (projectId: string, teamId: string) =>
    api.post(`/collaboration/projects/${projectId}/share`, null, {
      params: { team_id: teamId },
    }),
  unshareProject: (projectId: string) =>
    api.delete(`/collaboration/projects/${projectId}/share`),
}

export default api
