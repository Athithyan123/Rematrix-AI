import apiClient from './apiClient';

export const authService = {
  async login(credentials) {
    const { data } = await apiClient.post('/auth/login', credentials);
    return data;
  },

  async register(payload) {
    const { data } = await apiClient.post('/auth/register', payload);
    return data;
  },

  async registerCustomer(payload) {
    const { data } = await apiClient.post('/auth/register/customer', payload);
    return data;
  },

  async registerAgent(formData) {
    const { data } = await apiClient.post('/auth/register/agent', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return data;
  },

  async registerRecycler(formData) {
    const { data } = await apiClient.post('/auth/register/recycler', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return data;
  },

  async logout(refreshToken = null) {
    const { data } = await apiClient.post('/auth/logout', {
      refresh_token: refreshToken,
    });
    return data;
  },

  async forgotPassword(email) {
    const { data } = await apiClient.post('/auth/forgot-password', { email });
    return data;
  },

  async resetPassword(payload) {
    const { data } = await apiClient.post('/auth/reset-password', payload);
    return data;
  },

  async verifyEmail(token) {
    const { data } = await apiClient.post('/auth/verify-email', { token });
    return data;
  },

  async resendVerification() {
    const { data } = await apiClient.post('/auth/resend-verification');
    return data;
  },

  async getMe() {
    const { data } = await apiClient.get('/auth/me');
    return data;
  },

  async getCurrentUser() {
    const { data } = await apiClient.get('/auth/me');
    return data;
  },

  async updateProfile(payload) {
    const { data } = await apiClient.patch('/auth/profile', payload);
    return data;
  },

  async changePassword(payload) {
    const { data } = await apiClient.post('/auth/change-password', payload);
    return data;
  },

  async refreshToken(refreshToken) {
    const { data } = await apiClient.post('/auth/refresh', { refresh_token: refreshToken });
    return data;
  },
};
