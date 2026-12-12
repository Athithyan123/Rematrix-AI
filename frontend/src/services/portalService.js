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
