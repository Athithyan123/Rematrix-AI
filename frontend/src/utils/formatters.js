/**
 * Format numeric USD value cleanly.
 */
export function formatCurrency(value) {
  const num = Number(value ?? 0);
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(Number.isFinite(num) ? num : 0);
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
