import apiClient from './apiClient';

export const recommendationService = {
  async getMetadata() {
    const { data } = await apiClient.get('/recommendations/metadata');
    return data;
  },

  async predict(payload) {
    const { data } = await apiClient.post('/recommendations/predict', payload);
    return data;
  },

  async recommendForAnalysis(analysisId, payload = {}) {
    const { data } = await apiClient.post(`/recommendations/${analysisId}`, payload);
    return data;
  },

  async getForAnalysis(analysisId) {
    const { data } = await apiClient.get(`/recommendations/${analysisId}`);
    return data;
  },

  async getHistory() {
    const { data } = await apiClient.get('/recommendations/history');
    return data;
  },

  async getById(recommendationId) {
    const { data } = await apiClient.get(`/recommendations/item/${recommendationId}`);
    return data;
  },

  async deleteRecommendation(recommendationId) {
    const { data } = await apiClient.delete(`/recommendations/${recommendationId}`);
    return data;
  },
};
