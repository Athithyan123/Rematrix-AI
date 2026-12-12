import apiClient from './apiClient';

export const valuationService = {
  async getMetadata() {
    const { data } = await apiClient.get('/valuation/metadata');
    return data;
  },

  async listReferences() {
    const { data } = await apiClient.get('/valuation/references');
    return data;
  },

  async estimateBatch(items, persist = true) {
    const { data } = await apiClient.post('/valuation/estimate', { items, persist });
    return data;
  },

  async getHistory() {
    const { data } = await apiClient.get('/valuation/history');
    return data;
  },

  async deleteEstimate(estimateId) {
    const { data } = await apiClient.delete(`/valuation/history/${estimateId}`);
    return data;
  },
};
