import axios from 'axios';

const API_BASE = process.env.REACT_APP_API_URL || '/api';

const apiClient = axios.create({
  baseURL: API_BASE,
  timeout: 300000, // 5 minutes for large uploads
});

// Upload API
export const uploadAPI = {
  // Initialize upload session
  initUpload: async (filename, fileSize, totalChunks) => {
    const response = await apiClient.post('/upload/init', {
      filename,
      file_size: fileSize,
      total_chunks: totalChunks,
    });
    return response.data;
  },

  // Upload a single chunk
  uploadChunk: async (sessionId, chunkIndex, chunk) => {
    const formData = new FormData();
    formData.append('session_id', sessionId);
    formData.append('chunk_index', chunkIndex);
    formData.append('chunk', chunk);
    
    const response = await apiClient.post('/upload/chunk', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return response.data;
  },

  // Complete upload and assemble file
  completeUpload: async (sessionId) => {
    const response = await apiClient.post('/upload/complete', {
      session_id: sessionId,
    });
    return response.data;
  },

  // Start processing
  startProcessing: async (sessionId, kbName = null) => {
    const response = await apiClient.post('/upload/process', {
      session_id: sessionId,
      kb_name: kbName,
    });
    return response.data;
  },

  // Get upload status
  getUploadStatus: async (sessionId) => {
    const response = await apiClient.get(`/upload/status/${sessionId}`);
    return response.data;
  },
};

// Tasks API
export const tasksAPI = {
  // Get task status
  getTaskStatus: async (taskId) => {
    const response = await apiClient.get(`/tasks/${taskId}`);
    return response.data;
  },

  // Get task progress
  getTaskProgress: async (taskId) => {
    const response = await apiClient.get(`/tasks/${taskId}/progress`);
    return response.data;
  },

  // Cancel task
  cancelTask: async (taskId) => {
    const response = await apiClient.delete(`/tasks/${taskId}`);
    return response.data;
  },

  // List all tasks
  listTasks: async (limit = 20, offset = 0) => {
    const response = await apiClient.get('/tasks/', { params: { limit, offset } });
    return response.data;
  },
};

// Library API
export const libraryAPI = {
  // List all knowledge bases
  listKnowledgeBases: async () => {
    const response = await apiClient.get('/library/');
    return response.data;
  },

  // Get knowledge base details
  getKnowledgeBase: async (kbId) => {
    const response = await apiClient.get(`/library/${kbId}`);
    return response.data;
  },

  // Get summary
  getSummary: async (kbId) => {
    const response = await apiClient.get(`/library/${kbId}/summary`);
    return response.data;
  },

  // Get categories
  getCategories: async (kbId) => {
    const response = await apiClient.get(`/library/${kbId}/categories`);
    return response.data;
  },

  // Get document
  getDocument: async (kbId, docId) => {
    const response = await apiClient.get(`/library/${kbId}/documents/${docId}`);
    return response.data;
  },

  // Search
  search: async (kbId, query) => {
    const response = await apiClient.get(`/library/${kbId}/search`, { params: { q: query } });
    return response.data;
  },

  // Get search index
  getSearchIndex: async (kbId) => {
    const response = await apiClient.get(`/library/${kbId}/search-index`);
    return response.data;
  },

  // Get Feishu structure
  getFeishuStructure: async (kbId) => {
    const response = await apiClient.get(`/library/${kbId}/feishu-structure`);
    return response.data;
  },

  // Delete knowledge base
  deleteKnowledgeBase: async (kbId) => {
    const response = await apiClient.delete(`/library/${kbId}`);
    return response.data;
  },

  // Download knowledge base
  downloadKnowledgeBase: async (kbId) => {
    const response = await apiClient.get(`/library/${kbId}/download`, {
      responseType: 'blob',
    });
    return response;
  },
};

export default apiClient;
