import apiClient from './apiClient';

export const componentService = {
  async listComponents(params = {}) {
    const { data } = await apiClient.get('/components', { params });
    return data;
  },

  async listByAnalysis(analysisId) {
    const { data } = await apiClient.get(`/components/${analysisId}`);
    return data;
  },

  async getComponentById(componentId) {
    const { data } = await apiClient.get(`/components/detail/${componentId}`);
    return data;
  },

  async getAssessmentExplanation(assessmentId, method = 'shap') {
    const { data } = await apiClient.get(`/assessments/${assessmentId}/explain`, {
      params: { method },
    });
    return data;
  },
};
