import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

/** Combine classes safely — shadcn convention. */
export function cn(...inputs) {
  return twMerge(clsx(inputs));
}

export const money = (n) => {
  const v = Number(n);
  if (!Number.isFinite(v)) return '—';
  return new Intl.NumberFormat('fr-FR', {
    style: 'currency',
    currency: 'EUR',
  }).format(v);
};

export function formatTime(iso) {
  if (!iso) return '—';
  try {
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return iso;
    return d.toLocaleString('fr-FR', {
      dateStyle: 'medium',
      timeStyle: 'short',
    });
  } catch {
    return iso;
  }
}

/** Clamp a value between 0 and 1 (for bar charts). */
export const clamp01 = (n) => Math.max(0, Math.min(1, Number(n) || 0));
