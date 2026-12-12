import apiClient from './apiClient';

export const recyclerService = {
  async listRecyclers(params = {}) {
    const { data } = await apiClient.get('/recyclers', { params });
    return data;
  },

  async getRecyclerById(recyclerId) {
    const { data } = await apiClient.get(`/recyclers/${recyclerId}`);
    return data;
  },

  async getMetadata() {
    const { data } = await apiClient.get('/recyclers/metadata');
    return data;
  },

  async matchRecyclers(payload) {
    const { data } = await apiClient.post('/recyclers/match', payload);
    return data;
  },

  async listDeliveries(params = {}) {
    const { data } = await apiClient.get('/recyclers/deliveries', { params });
    return data;
  },

  async createDeliveryRequest(payload) {
    const { data } = await apiClient.post('/recyclers/deliveries', payload);
    return data;
  },

  async updateDeliveryStatus(deliveryId, payload) {
    const { data } = await apiClient.patch(`/recyclers/deliveries/${deliveryId}/status`, payload);
    return data;
  },
};
