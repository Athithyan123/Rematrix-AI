/**
 * Frontend environment helper wrapping Vite `import.meta.env` variables.
 */
export const env = {
  appName: import.meta.env.VITE_APP_NAME || 'ReMatriX AI',
  appVersion: import.meta.env.VITE_APP_VERSION || '0.2.0',
  apiBaseUrl: import.meta.env.VITE_API_BASE_URL || '/api',
  apiTimeoutMs: Number(import.meta.env.VITE_API_TIMEOUT_MS || 15000),
};
