import apiClient from './apiClient';

export const scanService = {
  async getCategories() {
    const { data } = await apiClient.get('/scans/categories');
    return data;
  },

  async getAiStatus() {
    const { data } = await apiClient.get('/scans/ai-status');
    return data;
  },

  async listScans(params = {}) {
    const { data } = await apiClient.get('/scans', { params });
    return data;
  },

  async getScanById(scanId) {
    const { data } = await apiClient.get(`/scans/${scanId}`);
    return data;
  },

  async uploadScan(file, metadata = {}, onUploadProgress) {
    const formData = new FormData();
    formData.append('file', file);
    if (metadata.boardName) formData.append('board_name', metadata.boardName);
    if (metadata.boardType) formData.append('board_type', metadata.boardType);

    const { data } = await apiClient.post('/scans/upload', formData, {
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

  async uploadScanBatch(files, boardType, onUploadProgress) {
    const formData = new FormData();
    files.forEach((file) => formData.append('files', file));
    if (boardType) formData.append('board_type', boardType);

    const { data } = await apiClient.post('/scans/upload-batch', formData, {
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

  async fetchScanImageUrl(scanId) {
    const { data } = await apiClient.get(`/scans/${scanId}/image`, {
      responseType: 'blob',
    });
    return URL.createObjectURL(data);
  },

  async fetchAnnotatedImageUrl(scanId) {
    const { data } = await apiClient.get(`/scans/${scanId}/annotated-image`, {
      responseType: 'blob',
    });
    return URL.createObjectURL(data);
  },

  async deleteScan(scanId) {
    const { data } = await apiClient.delete(`/scans/${scanId}`);
    return data;
  },

  async analyzeScan(scanId) {
    const { data } = await apiClient.post(`/scans/${scanId}/analyze`);
    return data;
  },
};
