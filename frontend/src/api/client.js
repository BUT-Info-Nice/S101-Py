/**
 * client.js — wrapper fetch pour l'API REST E.Carrechan.
 *
 * Chemins relatifs (/api/...) — en dev/prod le proxy Vite (dev) ou le
 * reverse-proxy (prod) achemine vers le backend Django.
 *
 * Base configurable via VITE_API_BASE_URL (cf. tools/generate-env.sh).
 */

const API_BASE = (import.meta.env.VITE_API_BASE_URL || "/api").replace(
  /\/+$/,
  "",
);

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  if (!response.ok) {
    const text = await response.text().catch(() => "");
    throw new Error(
      `HTTP ${response.status} — ${text.slice(0, 200) || response.statusText}`,
    );
  }
  return response.json();
}

/** Construit une query string propre (ignore les paramètres vides/null). */
export function qs(params) {
  const entries = Object.entries(params).filter(
    ([, v]) => v !== undefined && v !== null && v !== "",
  );
  if (entries.length === 0) return "";
  return "?" + new URLSearchParams(entries).toString();
}

export const api = {
  health: () => request("/health/"),

  factures: ({ day, client, search, limit, offset } = {}) =>
    request(`/factures/${qs({ day, client, search, limit, offset })}`),

  facture: (id) => request(`/factures/${id}/`),

  rapports: ({ type, limit = 50 } = {}) =>
    request(`/rapports/${qs({ type, limit })}`),

  syncStatus: () => request("/sync/status/"),

  syncTrigger: (file) =>
    request("/sync/trigger/", {
      method: "POST",
      body: JSON.stringify({ file }),
    }),
};

/** Extrait une liste d'éléments d'un résultat API (tolère plusieurs formes). */
export function asResults(payload) {
  if (!payload) return [];
  if (Array.isArray(payload)) return payload;
  if (Array.isArray(payload.results)) return payload.results;
  if (Array.isArray(payload.data)) return payload.data;
  return [];
}
