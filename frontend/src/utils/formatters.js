/**
 * Formatting utilities for financial figures, dates, and sentiment.
 */

export function formatCurrency(value, currency = '₹') {
  if (value === null || value === undefined || isNaN(value)) {
    return '—';
  }
  const num = Number(value);
  const formatted = num.toLocaleString('en-IN', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
  return `${currency}${formatted}`;
}

export function formatVolume(value) {
  if (value === null || value === undefined || isNaN(value)) {
    return '—';
  }
  const num = Math.round(Number(value));
  return num.toLocaleString('en-IN');
}

export function formatNumber(value, decimals = 2) {
  if (value === null || value === undefined || isNaN(value)) {
    return '—';
  }
  return Number(value).toLocaleString('en-IN', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
}

export function formatPercent(value, decimals = 2) {
  if (value === null || value === undefined || isNaN(value)) {
    return '—';
  }
  const num = Number(value);
  const prefix = num > 0 ? '+' : '';
  return `${prefix}${num.toFixed(decimals)}%`;
}

export function formatDate(dateStr) {
  if (!dateStr) return '—';
  try {
    const d = new Date(dateStr);
    if (isNaN(d.getTime())) return dateStr;
    return d.toLocaleDateString('en-IN', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
    });
  } catch {
    return dateStr;
  }
}

export function formatDateTime(dateStr) {
  if (!dateStr) return '—';
  try {
    const d = new Date(dateStr);
    if (isNaN(d.getTime())) return dateStr;
    return d.toLocaleDateString('en-IN', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  } catch {
    return dateStr;
  }
}

export function getSentimentTone(score) {
  if (score === null || score === undefined || isNaN(score)) {
    return {
      label: 'Neutral',
      tone: 'neutral',
      badgeClass: 'bg-slate-100 text-slate-700 border-slate-200',
      textClass: 'text-slate-600',
    };
  }
  const s = Number(score);
  if (s > 0.55) {
    return {
      label: 'Positive',
      tone: 'positive',
      badgeClass: 'bg-emerald-50 text-emerald-800 border-emerald-200',
      textClass: 'text-emerald-700',
    };
  } else if (s < 0.45) {
    return {
      label: 'Negative',
      tone: 'negative',
      badgeClass: 'bg-rose-50 text-rose-800 border-rose-200',
      textClass: 'text-rose-700',
    };
  }
  return {
    label: 'Neutral',
    tone: 'neutral',
    badgeClass: 'bg-slate-100 text-slate-700 border-slate-200',
    textClass: 'text-slate-600',
  };
}
