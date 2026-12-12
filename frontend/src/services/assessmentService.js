import apiClient from './apiClient';

export const assessmentService = {
  async getMetadata() {
    const { data } = await apiClient.get('/assessments/metadata');
    return data;
  },

  async predict(formData) {
    const { data } = await apiClient.post('/assessments/predict', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return data;
  },

  async assessComponent(componentId, payload = {}) {
    const { data } = await apiClient.post(`/assessment/${componentId}`, payload);
    return data;
  },

  async getComponentAssessment(componentId) {
    const { data } = await apiClient.get(`/assessment/${componentId}`);
    return data;
  },

  async predictReusability(componentId, payload = {}) {
    const { data } = await apiClient.post(`/reusability/${componentId}`, payload);
    return data;
  },

  async getReusability(componentId) {
    const { data } = await apiClient.get(`/reusability/${componentId}`);
    return data;
  },

  async getHistory() {
    const { data } = await apiClient.get('/assessments/history');
    return data;
  },

  async getById(assessmentId) {
    const { data } = await apiClient.get(`/assessments/${assessmentId}`);
    return data;
  },

  async fetchImageUrl(assessmentId) {
    const { data } = await apiClient.get(`/assessments/${assessmentId}/image`, {
      responseType: 'blob',
    });
    return URL.createObjectURL(data);
  },

  async deleteAssessment(assessmentId) {
    const { data } = await apiClient.delete(`/assessments/${assessmentId}`);
    return data;
  },
};
