import apiClient from './apiClient';

export const historyService = {
  async listHistory(params = {}) {
    const { data } = await apiClient.get('/history', { params });
    return data;
  },

  async getAnalysisHistoryDetail(analysisId) {
    const { data } = await apiClient.get(`/history/${analysisId}`);
    return data;
  },
};
