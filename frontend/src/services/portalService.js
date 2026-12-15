import apiClient from './apiClient';

export const portalService = {
  async getCustomerOverview() {
    const { data } = await apiClient.get('/portal/customer/overview');
    return data;
  },

  async getAgentDashboard() {
    const { data } = await apiClient.get('/portal/agent/dashboard');
    return data;
  },

  async getRecyclerDashboard() {
    const { data } = await apiClient.get('/portal/recycler/dashboard');
    return data;
  },

  async getAdminOverview() {
    const { data } = await apiClient.get('/portal/admin/overview');
    return data;
  },

  async getAdminAnalytics() {
    const { data } = await apiClient.get('/portal/admin/analytics');
    return data;
  },

  async getAdminUsers(params = {}) {
    const { data } = await apiClient.get('/portal/admin/users', { params });
    return data;
  },

  async updateAdminUserStatus(userId, isActive) {
    const { data } = await apiClient.patch(`/portal/admin/users/${userId}/status`, {
      is_active: isActive,
    });
    return data;
  },

  async getAdminAgentActivity() {
    const { data } = await apiClient.get('/portal/admin/agent-activity');
    return data;
  },

  async getAdminCollections(params = {}) {
    const { data } = await apiClient.get('/portal/admin/collections', { params });
    return data;
  },

  async updateAdminCollection(requestId, payload) {
    const { data } = await apiClient.patch(`/portal/admin/collections/${requestId}`, payload);
    return data;
  },

  async getAdminCategories(params = {}) {
    const { data } = await apiClient.get('/portal/admin/categories', { params });
    return data;
  },

  async createAdminCategory(payload) {
    const { data } = await apiClient.post('/portal/admin/categories', payload);
    return data;
  },

  async updateAdminCategory(categoryId, payload) {
    const { data } = await apiClient.patch(`/portal/admin/categories/${categoryId}`, payload);
    return data;
  },

  async getAdminAiStatistics() {
    const { data } = await apiClient.get('/portal/admin/ai-statistics');
    return data;
  },

  async getAdminSystemSettings() {
    const { data } = await apiClient.get('/portal/admin/system-settings');
    return data;
  },

  async downloadAdminReport() {
    const { data } = await apiClient.get('/portal/admin/reports/overview.pdf', {
      responseType: 'blob',
    });
    return data;
  },

  async getPendingVerifications() {
    const { data } = await apiClient.get('/portal/admin/pending-verifications');
    return data;
  },

  async reviewUserVerification(userId, decision) {
    const { data } = await apiClient.patch(`/portal/admin/users/${userId}/verify`, decision);
    return data;
  },

  async getAdminRecyclers(params = {}) {
    const { data } = await apiClient.get('/portal/admin/recyclers', { params });
    return data;
  },

  async updateAdminRecycler(recyclerId, payload) {
    const { data } = await apiClient.patch(`/portal/admin/recyclers/${recyclerId}`, payload);
    return data;
  },

  async seedDemoRecyclers() {
    const { data } = await apiClient.post('/portal/admin/recyclers/demo-seed');
    return data;
  },

  async getAdminDeliveries(params = {}) {
    const { data } = await apiClient.get('/portal/admin/deliveries', { params });
    return data;
  },

  async updateAdminDelivery(deliveryId, payload) {
    const { data } = await apiClient.patch(`/portal/admin/deliveries/${deliveryId}`, payload);
    return data;
  },
};
