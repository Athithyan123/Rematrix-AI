import { env } from '../config/env.js';

const INR_CURRENCY_FORMATTER = new Intl.NumberFormat('en-IN', {
  style: 'currency',
  currency: 'INR',
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

function toFiniteNumber(value, fallback = 0) {
  const num = Number(value ?? fallback);
  return Number.isFinite(num) ? num : fallback;
}

/**
 * Convert a USD amount to INR using the configured exchange rate.
 */
export function convertUsdToInr(usdValue, exchangeRate = env.usdToInrRate) {
  const safeUsd = toFiniteNumber(usdValue, 0);
  const parsedRate = Number(exchangeRate);
  const safeRate = Number.isFinite(parsedRate) && parsedRate > 0 ? parsedRate : env.usdToInrRate;
  const raw = safeUsd * safeRate;
  const rounded = Math.round((Math.abs(raw) + Number.EPSILON) * 100) / 100;
  return raw < 0 && rounded > 0 ? -rounded : rounded;
}

/**
 * Format a numeric INR value using Indian numbering conventions (e.g. ₹1,50,000.00).
 */
export function formatINR(inrValue) {
  return INR_CURRENCY_FORMATTER.format(toFiniteNumber(inrValue, 0));
}

/**
 * Convert stored USD recovery values to INR and format using Indian Rupee conventions.
 * Pass `{ sourceCurrency: 'INR' }` if a value is already denominated in INR.
 */
export function formatCurrency(value, options = {}) {
  const { sourceCurrency = 'USD', exchangeRate = env.usdToInrRate } = options;
  const normalizedCurrency = String(sourceCurrency || 'USD').trim().toUpperCase();
  const inrAmount = normalizedCurrency === 'INR'
    ? toFiniteNumber(value, 0)
    : convertUsdToInr(value, exchangeRate);
  return formatINR(inrAmount);
}

/**
 * Format 0-1 or 0-100 score as a rounded percentage string.
 */
export function formatScore(value, isUnitInterval = false) {
  const num = Number(value ?? 0);
  if (!Number.isFinite(num)) return '0%';
  const pct = isUnitInterval ? num * 100 : num;
  return `${Math.round(pct)}%`;
}

/**
 * Format ISO timestamp into readable local date/time.
 */
export function formatDateTime(isoString) {
  if (!isoString) return '—';
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return '—';
  return new Intl.DateTimeFormat('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  }).format(date);
}

/**
 * Format byte count into human-readable file size.
 */
export function formatFileSize(bytes) {
  const size = Number(bytes ?? 0);
  if (size <= 0) return '0 B';
  const units = ['B', 'KB', 'MB', 'GB'];
  const idx = Math.min(Math.floor(Math.log(size) / Math.log(1024)), units.length - 1);
  return `${(size / 1024 ** idx).toFixed(1)} ${units[idx]}`;
}
