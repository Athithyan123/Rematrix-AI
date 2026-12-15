import apiClient from './apiClient';

export const historyService = {
  async listAnalysisHistory(params = {}) {
    const { data } = await apiClient.get('/analysis-history', { params });
    return data;
  },

  async getAnalysisHistoryDetail(analysisId) {
    const { data } = await apiClient.get(`/analysis-history/${analysisId}`);
    return data;
  },

  async fetchAnalysisImageUrl(analysisId) {
    const { data } = await apiClient.get(`/analysis-history/${analysisId}/image`, {
      responseType: 'blob',
    });
    return URL.createObjectURL(data);
  },

  async downloadAnalysisReport(analysisId) {
    const { data } = await apiClient.get(`/analysis-history/${analysisId}/report.pdf`, {
      responseType: 'blob',
    });
    return data;
  },

  async listHistory(params = {}) {
    const { data } = await apiClient.get('/history', { params });
    return data;
  },
};
