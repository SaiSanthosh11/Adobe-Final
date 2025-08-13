// API service for communicating with the backend
import axios, { AxiosInstance, AxiosResponse } from 'axios';
import {
  Document,
  RelatedSectionsResponse,
  InsightsResponse,
  PodcastContent,
  VoiceQuery,
  MindMapData,
  QueryHistory,
} from '../types';

class ApiService {
  private client: AxiosInstance;

  constructor() {
    this.client = axios.create({
      baseURL: process.env.REACT_APP_API_URL || 'http://localhost:8000',
      timeout: 30000, // 30 seconds for AI operations
      headers: {
        'Content-Type': 'application/json',
      },
    });

    // Request interceptor for auth (if needed)
    this.client.interceptors.request.use(
      (config) => {
        // Add auth token if available
        const token = localStorage.getItem('auth_token');
        if (token) {
          config.headers.Authorization = `Bearer ${token}`;
        }
        return config;
      },
      (error) => Promise.reject(error)
    );

    // Response interceptor for error handling
    this.client.interceptors.response.use(
      (response) => response,
      (error) => {
        console.error('API Error:', error.response?.data || error.message);
        return Promise.reject(error);
      }
    );
  }

  // Health check
  async healthCheck(): Promise<{ status: string }> {
    const response = await this.client.get('/health');
    return response.data;
  }

  // Document management
  async uploadDocument(file: File, onProgress?: (progress: number) => void): Promise<Document> {
    const formData = new FormData();
    formData.append('file', file);

    const response = await this.client.post('/api/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
      onUploadProgress: (progressEvent) => {
        if (onProgress && progressEvent.total) {
          const progress = Math.round((progressEvent.loaded * 100) / progressEvent.total);
          onProgress(progress);
        }
      },
    });

    return response.data;
  }

  async getDocuments(): Promise<Document[]> {
    const response = await this.client.get('/api/documents');
    return response.data;
  }

  async getDocument(documentId: string): Promise<Document> {
    const response = await this.client.get(`/api/documents/${documentId}`);
    return response.data;
  }

  async deleteDocument(documentId: string): Promise<void> {
    await this.client.delete(`/api/documents/${documentId}`);
  }

  // Core AI features
  async getRelatedSections(
    documentId: string,
    sectionId: string,
    maxResults: number = 5
  ): Promise<RelatedSectionsResponse> {
    const response = await this.client.post('/api/related-sections', {
      document_id: documentId,
      section_id: sectionId,
      max_results: maxResults,
    });
    return response.data;
  }

  async getInsights(
    documentId: string,
    sectionId: string,
    types?: string[]
  ): Promise<InsightsResponse> {
    const response = await this.client.post('/api/insights', {
      document_id: documentId,
      section_id: sectionId,
      insight_types: types,
    });
    return response.data;
  }

  async generatePodcast(
    documentId: string,
    sectionId?: string,
    includeRelated: boolean = true
  ): Promise<PodcastContent> {
    const response = await this.client.post('/api/podcast', {
      document_id: documentId,
      section_id: sectionId,
      include_related: includeRelated,
    });
    return response.data;
  }

  async processVoiceQuery(
    audioBlob: Blob,
    documentId?: string
  ): Promise<VoiceQuery> {
    const formData = new FormData();
    formData.append('audio', audioBlob, 'voice_query.wav');
    if (documentId) {
      formData.append('document_id', documentId);
    }

    const response = await this.client.post('/api/voice-query', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  }

  async getMindMap(documentId: string): Promise<MindMapData> {
    const response = await this.client.get(`/api/mindmap/${documentId}`);
    return response.data;
  }

  // History and analytics
  async getQueryHistory(sessionId?: string): Promise<QueryHistory[]> {
    const params = sessionId ? { session_id: sessionId } : {};
    const response = await this.client.get('/api/history', { params });
    return response.data;
  }

  async getReadingAnalytics(documentId: string): Promise<any> {
    const response = await this.client.get(`/api/analytics/${documentId}`);
    return response.data;
  }

  // Advanced features
  async compareDocuments(
    documentId1: string,
    documentId2: string
  ): Promise<any> {
    const response = await this.client.post('/api/compare', {
      document_id_1: documentId1,
      document_id_2: documentId2,
    });
    return response.data;
  }

  async exportSlides(
    documentId: string,
    sectionIds: string[]
  ): Promise<{ downloadUrl: string }> {
    const response = await this.client.post('/api/export/slides', {
      document_id: documentId,
      section_ids: sectionIds,
    });
    return response.data;
  }

  async extractTasks(
    documentId: string,
    sectionIds?: string[]
  ): Promise<any[]> {
    const response = await this.client.post('/api/extract/tasks', {
      document_id: documentId,
      section_ids: sectionIds,
    });
    return response.data;
  }

  // File download
  async downloadFile(url: string): Promise<Blob> {
    const response = await this.client.get(url, {
      responseType: 'blob',
    });
    return response.data;
  }
}

export const apiService = new ApiService();
export default apiService;
