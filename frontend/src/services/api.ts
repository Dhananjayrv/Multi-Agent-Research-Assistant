import axios, { AxiosInstance } from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL || '/api/v1'

class ApiClient {
  private client: AxiosInstance

  constructor() {
    this.client = axios.create({
      baseURL: API_BASE_URL,
      headers: {
        'Content-Type': 'application/json',
      },
      timeout: 30000,
    })

    // Request interceptor for auth
    this.client.interceptors.request.use(
      (config) => {
        const token = localStorage.getItem('access_token')
        if (token && config.headers) {
          config.headers.Authorization = `Bearer ${token}`
        }
        return config
      },
      (error) => Promise.reject(error)
    )

    // Response interceptor for token refresh
    this.client.interceptors.response.use(
      (response) => response,
      async (error) => {
        const originalRequest = error.config
        if (error.response?.status === 401 && !originalRequest._retry) {
          originalRequest._retry = true
          try {
            const refreshToken = localStorage.getItem('refresh_token')
            if (refreshToken) {
              const response = await axios.post('/api/v1/auth/refresh', {
                refresh_token: refreshToken,
              })
              const { access_token } = response.data
              localStorage.setItem('access_token', access_token)
              if (originalRequest.headers) {
                originalRequest.headers.Authorization = `Bearer ${access_token}`
              }
              return this.client(originalRequest)
            }
          } catch {
            localStorage.removeItem('access_token')
            localStorage.removeItem('refresh_token')
            window.location.href = '/login'
          }
        }
        return Promise.reject(error)
      }
    )
  }

  async get<T>(url: string, params?: any) {
    const response = await this.client.get<{ data: T }>(url, { params })
    return response.data
  }

  async post<T>(url: string, data: any) {
    const response = await this.client.post<{ data: T }>(url, data)
    return response.data
  }

  async put<T>(url: string, data: any) {
    const response = await this.client.put<{ data: T }>(url, data)
    return response.data
  }

  async delete<T>(url: string) {
    const response = await this.client.delete<{ data: T }>(url)
    return response.data
  }

  // Research endpoints
  async createResearch(data: any) {
    return this.post('/research', data)
  }

  async getResearch(researchId: string) {
    return this.get(`/research/${encodeURIComponent(researchId)}`)
  }

  async cancelResearch(researchId: string) {
    return this.post(`/research/${encodeURIComponent(researchId)}/cancel`, {})
  }

  async resumeResearch(researchId: string) {
    return this.post(`/research/${encodeURIComponent(researchId)}/resume`, {})
  }

  async getResearchEvents(researchId: string, cursor = 0) {
    return this.get(`/research/${encodeURIComponent(researchId)}/events`, { cursor })
  }

  async getResearchPlan(researchId: string) {
    return this.get(`/research/${encodeURIComponent(researchId)}/plan`)
  }

  async getResearchSources(researchId: string) {
    return this.get(`/research/${encodeURIComponent(researchId)}/sources`)
  }

  async getResearchEvidence(researchId: string) {
    return this.get(`/research/${encodeURIComponent(researchId)}/evidence`)
  }

  async getResearchReport(researchId: string) {
    return this.get(`/research/${encodeURIComponent(researchId)}/report`)
  }

  async exportReport(researchId: string, format: string) {
    return this.get(`/research/${encodeURIComponent(researchId)}/export`, { format })
  }

  // Document endpoints
  async uploadDocument(file: File) {
    const formData = new FormData()
    formData.append('file', file)
    const response = await this.client.post<{ data: any }>('/documents/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    return response.data
  }

  async listDocuments(limit = 50, offset = 0) {
    return this.get('/documents', { limit, offset })
  }

  async deleteDocument(documentId: string) {
    return this.delete(`/documents/${encodeURIComponent(documentId)}`)
  }

  // Health
  async healthCheck() {
    return this.get('/health')
  }
}

export const api = new ApiClient()
export default api