/**
 * Frontend environment helper wrapping Vite `import.meta.env` variables.
 */
const metaEnv = import.meta.env || {};

export const DEFAULT_USD_TO_INR_RATE = 85;

function parsePositiveNumber(rawValue, fallback) {
  const parsed = Number(rawValue);
  return Number.isFinite(parsed) && parsed > 0 ? parsed : fallback;
}

export const env = {
  appName: metaEnv.VITE_APP_NAME || 'ReMatriX AI',
  appVersion: metaEnv.VITE_APP_VERSION || '0.2.0',
  apiBaseUrl: metaEnv.VITE_API_BASE_URL || '/api',
  apiTimeoutMs: parsePositiveNumber(metaEnv.VITE_API_TIMEOUT_MS, 15000),
  usdToInrRate: parsePositiveNumber(metaEnv.VITE_USD_TO_INR_RATE, DEFAULT_USD_TO_INR_RATE),
};
