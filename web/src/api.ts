import type {
  DashboardOverview,
  ExperimentReport,
  ExperimentSummary,
  HealthResponse,
  HeatmapData,
  LandingPage,
  PageTemplate,
  ReferenceSnapshot,
  ReplaySession,
  SettingsPayload,
} from './types';

function formatErrorDetail(detail: unknown, fallback: string): string {
  if (typeof detail === 'string' && detail.trim()) return detail;
  if (Array.isArray(detail) && detail.length > 0) {
    const msgs = detail
      .map((item) => {
        if (typeof item === 'string') return item;
        if (item && typeof item === 'object' && 'msg' in item) {
          const loc = Array.isArray((item as { loc?: unknown[] }).loc)
            ? (item as { loc: unknown[] }).loc.filter((p) => p !== 'body').join('.')
            : '';
          const msg = String((item as { msg: unknown }).msg);
          return loc ? `${loc}: ${msg}` : msg;
        }
        return '';
      })
      .filter(Boolean);
    if (msgs.length > 0) return msgs.join('; ');
  }
  return fallback;
}

async function req<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    headers: { 'Content-Type': 'application/json', ...(init?.headers || {}) },
    ...init,
  });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.detail !== undefined) {
        detail = formatErrorDetail(body.detail, detail);
      }
    } catch {
      // ignore non-JSON error bodies
    }
    throw new Error(detail);
  }
  return (await res.json()) as T;
}

export const api = {
  health: () => req<HealthResponse>('/api/health'),
  overview: () => req<DashboardOverview>('/api/dashboard/overview'),

  // Pages
  listPages: () => req<LandingPage[]>('/api/pages'),
  getPage: (id: string) => req<LandingPage>(`/api/pages/${encodeURIComponent(id)}`),
  templates: () => req<PageTemplate[]>('/api/pages/templates'),
  createPage: (payload: Record<string, unknown>) =>
    req<LandingPage>('/api/pages', { method: 'POST', body: JSON.stringify(payload) }),
  updatePage: (id: string, payload: Record<string, unknown>) =>
    req<LandingPage>(`/api/pages/${encodeURIComponent(id)}`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
  publishPage: (id: string) =>
    req<LandingPage>(`/api/pages/${encodeURIComponent(id)}/publish`, { method: 'POST' }),
  unpublishPage: (id: string) =>
    req<LandingPage>(`/api/pages/${encodeURIComponent(id)}/unpublish`, { method: 'POST' }),
  deletePage: (id: string) =>
    req<{ deleted: boolean }>(`/api/pages/${encodeURIComponent(id)}`, { method: 'DELETE' }),

  // Experiments
  listExperiments: () => req<ExperimentSummary[]>('/api/experiments'),
  experimentStats: (id: string) =>
    req<ExperimentReport>(`/api/experiments/${encodeURIComponent(id)}/stats`),
  createExperiment: (payload: Record<string, unknown>) =>
    req<ExperimentSummary>('/api/experiments', { method: 'POST', body: JSON.stringify(payload) }),
  updateExperiment: (id: string, payload: Record<string, unknown>) =>
    req<ExperimentSummary>(`/api/experiments/${encodeURIComponent(id)}`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
  deleteExperiment: (id: string) =>
    req<{ deleted: boolean }>(`/api/experiments/${encodeURIComponent(id)}`, { method: 'DELETE' }),
  flagsYaml: async () => {
    const res = await fetch('/api/experiments/flags.yaml');
    if (!res.ok) throw new Error(`Failed to load flags.goff.yaml (${res.status})`);
    return res.text();
  },
  syncShopify: () =>
    req<{
      status: string;
      reason?: string;
      orders_scanned: number;
      matched_experiment_rows?: number;
    }>('/api/experiments/sync-shopify', { method: 'POST' }),

  // Replays
  listReplays: (pageId?: string, variantId?: string) => {
    const p = new URLSearchParams();
    if (pageId && pageId !== 'all') p.set('page_id', pageId);
    if (variantId && variantId !== 'all') p.set('variant_id', variantId);
    const qs = p.toString() ? `?${p.toString()}` : '';
    return req<ReplaySession[]>(`/api/replays${qs}`);
  },
  getReplay: (sessionId: string) =>
    req<ReplaySession>(`/api/replays/${encodeURIComponent(sessionId)}`),
  deleteReplay: (sessionId: string) =>
    req<{ deleted: boolean }>(`/api/replays/${encodeURIComponent(sessionId)}`, {
      method: 'DELETE',
    }),

  // Heatmap
  getHeatmap: (pageId: string, variantId?: string) => {
    const p = new URLSearchParams({ page_id: pageId });
    if (variantId && variantId !== 'all') p.set('variant_id', variantId);
    return req<HeatmapData>(`/api/heatmap?${p.toString()}`);
  },

  // Snapshots
  listSnapshots: () => req<ReferenceSnapshot[]>('/api/snapshots'),
  createSnapshot: (payload: { url: string; title: string; notes: string }) =>
    req<ReferenceSnapshot>('/api/snapshots', { method: 'POST', body: JSON.stringify(payload) }),
  deleteSnapshot: (id: string) =>
    req<{ deleted: boolean }>(`/api/snapshots/${encodeURIComponent(id)}`, { method: 'DELETE' }),

  // UTM Builder & Settings
  buildUtm: (payload: Record<string, string>) =>
    req<{ url: string }>('/api/utm/build', { method: 'POST', body: JSON.stringify(payload) }),
  getSettings: () => req<SettingsPayload>('/api/settings'),
  saveSettings: (values: Record<string, string>) =>
    req<SettingsPayload>('/api/settings', { method: 'PUT', body: JSON.stringify({ values }) }),
  resetDemo: () =>
    req<{ status: string; pages: number }>('/api/settings/reset-demo', { method: 'POST' }),
};

export async function downloadCsv(url: string, fallbackFilename = 'export.csv'): Promise<void> {
  const res = await fetch(url);
  if (!res.ok) {
    let detail = `Export failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.detail) detail = formatErrorDetail(body.detail, detail);
    } catch {
      // ignore
    }
    throw new Error(detail);
  }
  const blob = await res.blob();
  const disp = res.headers.get('Content-Disposition') || '';
  const match = disp.match(/filename="?([^";]+)"?/i);
  const filename = match?.[1] || fallbackFilename;
  const href = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = href;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(href);
}
