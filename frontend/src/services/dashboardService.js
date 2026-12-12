import apiClient from './apiClient';

export const dashboardService = {
  async getSummary() {
    const { data } = await apiClient.get('/dashboard/summary');
    return data;
  },

  async getRecentActivity() {
    const { data } = await apiClient.get('/dashboard/recent-activity');
    return data;
  },

  async getCustomerDashboard() {
    const { data } = await apiClient.get('/customer/dashboard');
    return data;
  },
};
