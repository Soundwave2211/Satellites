export function formatNumber(value: unknown, fallback = '—') {
  if (typeof value !== 'number' || Number.isNaN(value)) return fallback;
  return value.toLocaleString(undefined, { maximumFractionDigits: 2 });
}

export function severityClass(value?: string) {
  const key = (value || '').toLowerCase();
  if (key === 'critical') return 'critical';
  if (key === 'high') return 'high';
  if (key === 'medium') return 'medium';
  if (key === 'low' || key === 'nominal') return 'low';
  return 'unknown';
}
