import apiClient from './apiClient';

export const customerService = {
  async getDashboard() {
    const { data } = await apiClient.get('/customer/dashboard');
    return data;
  },

  async listAnalyses() {
    const { data } = await apiClient.get('/customer/analyses');
    return data;
  },

  async getAnalysisDetail(scanId) {
    const { data } = await apiClient.get(`/customer/analyses/${scanId}`);
    return data;
  },

  async listComponents() {
    const { data } = await apiClient.get('/customer/components');
    return data;
  },

  async listCollections() {
    const { data } = await apiClient.get('/customer/collections');
    return data;
  },

  async createCollection(payload) {
    const { data } = await apiClient.post('/customer/collections', payload);
    return data;
  },

  async cancelCollection(requestId) {
    const { data } = await apiClient.patch(`/customer/collections/${requestId}/cancel`);
    return data;
  },

  async listVerifiedRecyclers() {
    const { data } = await apiClient.get('/customer/recyclers');
    return data;
  },

  async listNotifications() {
    const { data } = await apiClient.get('/customer/notifications');
    return data;
  },

  async markNotificationRead(notificationId) {
    const { data } = await apiClient.patch(`/customer/notifications/${notificationId}/read`);
    return data;
  },
};
