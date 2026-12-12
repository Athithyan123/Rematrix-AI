import axios from 'axios';
import { env } from '@/config/env';
import { STORAGE_KEYS } from '@/utils/constants';

let activeRequestCount = 0;
let refreshPromise = null;

function emitLoadingState() {
  if (typeof window !== 'undefined') {
    window.dispatchEvent(
      new CustomEvent('rematrix:loading', {
        detail: { isLoading: activeRequestCount > 0, count: activeRequestCount },
      })
    );
  }
}

function emitNotification(type, message) {
  if (typeof window !== 'undefined' && message) {
    window.dispatchEvent(
      new CustomEvent('rematrix:notification', {
        detail: { type, message },
      })
    );
  }
}

function clearStoredSession() {
  localStorage.removeItem(STORAGE_KEYS.ACCESS_TOKEN);
  localStorage.removeItem(STORAGE_KEYS.REFRESH_TOKEN);
  localStorage.removeItem(STORAGE_KEYS.USER);
  if (typeof window !== 'undefined') {
    window.dispatchEvent(new CustomEvent('rematrix:unauthorized'));
  }
}

/**
 * Shared Axios client configured with base URL, JWT Bearer injection,
 * automatic access-token refresh on expiration, loading events, and error normalization.
 */
const apiClient = axios.create({
  baseURL: env.apiBaseUrl,
  timeout: env.apiTimeoutMs,
  headers: {
    'Content-Type': 'application/json',
  },
});

apiClient.interceptors.request.use(
  (config) => {
    activeRequestCount += 1;
    emitLoadingState();

    const token = localStorage.getItem(STORAGE_KEYS.ACCESS_TOKEN);
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    activeRequestCount = Math.max(0, activeRequestCount - 1);
    emitLoadingState();
    return Promise.reject(error);
  }
);

apiClient.interceptors.response.use(
  (response) => {
    activeRequestCount = Math.max(0, activeRequestCount - 1);
    emitLoadingState();

    const method = (response.config?.method || 'get').toLowerCase();
    if (['post', 'patch', 'put', 'delete'].includes(method) && response.data?.message) {
      emitNotification('success', response.data.message);
    }
    return response;
  },
  async (error) => {
    activeRequestCount = Math.max(0, activeRequestCount - 1);
    emitLoadingState();

    const originalRequest = error.config || {};
    const url = String(originalRequest.url || '');
    const isAuthAttempt =
      url.includes('/auth/login') ||
      url.includes('/auth/refresh') ||
      url.includes('/auth/register');

    if (error.response?.status === 401 && !originalRequest._retry && !isAuthAttempt) {
      const storedRefresh = localStorage.getItem(STORAGE_KEYS.REFRESH_TOKEN);
      if (storedRefresh) {
        originalRequest._retry = true;
        try {
          if (!refreshPromise) {
            refreshPromise = axios
              .post(`${env.apiBaseUrl}/auth/refresh`, { refresh_token: storedRefresh })
              .then((res) => res.data)
              .finally(() => {
                refreshPromise = null;
              });
          }
          const refreshed = await refreshPromise;
          if (refreshed?.access_token) {
            localStorage.setItem(STORAGE_KEYS.ACCESS_TOKEN, refreshed.access_token);
            if (refreshed.refresh_token) {
              localStorage.setItem(STORAGE_KEYS.REFRESH_TOKEN, refreshed.refresh_token);
            }
            if (refreshed.user) {
              localStorage.setItem(STORAGE_KEYS.USER, JSON.stringify(refreshed.user));
            }
            originalRequest.headers = originalRequest.headers || {};
            originalRequest.headers.Authorization = `Bearer ${refreshed.access_token}`;
            return apiClient(originalRequest);
          }
        } catch {
          clearStoredSession();
        }
      } else {
        clearStoredSession();
      }
    } else if (error.response?.status === 401 && !isAuthAttempt) {
      clearStoredSession();
    }

    let message = 'Unexpected network error';
    if (!error.response) {
      message =
        error.code === 'ECONNABORTED'
          ? 'Request timed out while waiting for the server.'
          : 'Network failure: Unable to reach the ReMatriX AI API server.';
      emitNotification('error', message);
    } else {
      const detail = error.response?.data?.detail || error.response?.data?.message;
      message = typeof detail === 'string' ? detail : JSON.stringify(detail || error.message);
    }

    const normalized = new Error(message);
    normalized.response = error.response;
    normalized.status = error.response?.status;
    return Promise.reject(normalized);
  }
);

export default apiClient;
