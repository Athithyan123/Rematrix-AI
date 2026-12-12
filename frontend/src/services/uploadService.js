import apiClient from './apiClient';

export const uploadService = {
  async uploadImage(file, metadata = {}, onUploadProgress) {
    const formData = new FormData();
    formData.append('file', file);
    if (metadata.boardName) formData.append('board_name', metadata.boardName);
    if (metadata.boardType) formData.append('board_type', metadata.boardType);

    const { data } = await apiClient.post('/uploads', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (progressEvent) => {
        if (onUploadProgress && progressEvent.total) {
          const pct = Math.round((progressEvent.loaded * 100) / progressEvent.total);
          onUploadProgress(pct);
        }
      },
    });
    return data;
  },

  async listUploads(params = {}) {
    const { data } = await apiClient.get('/uploads', { params });
    return data;
  },

  async getUploadById(imageId) {
    const { data } = await apiClient.get(`/uploads/${imageId}`);
    return data;
  },

  async runAnalysis(imageId) {
    const { data } = await apiClient.post(`/analysis/${imageId}`);
    return data;
  },

  async getAnalysis(analysisId) {
    const { data } = await apiClient.get(`/analysis/${analysisId}`);
    return data;
  },
};
