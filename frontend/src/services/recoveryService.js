import apiClient from './apiClient';

export const recoveryService = {
  async estimateForComponent(componentId, payload = {}) {
    const { data } = await apiClient.post(`/recovery/estimate/${componentId}`, payload);
    return data;
  },

  async getByAnalysis(analysisId) {
    const { data } = await apiClient.get(`/recovery/${analysisId}`);
    return data;
  },

  async getRecoveryPlan(scanId) {
    const { data } = await apiClient.get(`/recovery/plans/${scanId}`);
    return data;
  },

  async generateRecoveryPlan(scanId, constraints = {}) {
    const { data } = await apiClient.post(`/recovery/plans/${scanId}/optimize`, constraints);
    return data;
  },

  async getAnalyticsOverview() {
    const { data } = await apiClient.get('/analytics/overview');
    return data;
  },

  async checkSystemHealth() {
    const { data } = await apiClient.get('/health');
    return data;
  },
};
