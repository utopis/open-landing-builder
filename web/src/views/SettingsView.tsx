import { useCallback, useEffect, useState } from 'react';
import {
  AlertCircle,
  CheckCircle2,
  ExternalLink,
  RefreshCw,
  RotateCcw,
  Save,
  Sliders,
} from 'lucide-react';
import { api } from '../api';
import type { SettingsPayload } from '../types';

interface Props {
  onConfigChanged: () => void;
}

export function SettingsView({ onConfigChanged }: Props) {
  const [settings, setSettings] = useState<SettingsPayload | null>(null);
  const [form, setForm] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');
  const [saving, setSaving] = useState(false);
  const [resetting, setResetting] = useState(false);
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');

  const syncForm = (res: SettingsPayload) => {
    const next: Record<string, string> = {};
    for (const [k, meta] of Object.entries(res.env)) {
      next[k] = meta.value;
    }
    setForm(next);
  };

  const load = useCallback(async () => {
    setLoading(true);
    setLoadError('');
    try {
      const res = await api.getSettings();
      setSettings(res);
      syncForm(res);
    } catch (err) {
      setLoadError(err instanceof Error ? err.message : 'Failed to load settings');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setNotice('');
    setError('');
    try {
      const updated = await api.saveSettings(form);
      setSettings(updated);
      syncForm(updated);
      setNotice('Saved configuration to local .env and reloaded runtime.');
      onConfigChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save configuration');
    } finally {
      setSaving(false);
    }
  };

  const handleResetDemo = async () => {
    if (!confirm('Reset the database back to the deterministic demo dataset?')) return;
    setResetting(true);
    setNotice('');
    setError('');
    try {
      await api.resetDemo();
      setNotice('Demo dataset reset cleanly (4 pages, 3 experiments, 6 replays, 2 snapshots).');
      onConfigChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to reset demo dataset');
    } finally {
      setResetting(false);
    }
  };

  if (loading && !settings) {
    return <div className="p-8 text-sm text-zinc-500">Loading integration settings…</div>;
  }

  if (loadError || !settings) {
    return (
      <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-start gap-3">
          <AlertCircle className="w-5 h-5 text-rose-500 shrink-0 mt-0.5" />
          <div>
            <div className="text-sm font-semibold text-rose-700 dark:text-rose-300">
              Could not load settings
            </div>
            <p className="text-xs text-rose-600 dark:text-rose-400 mt-0.5">
              {loadError || 'Unexpected server error.'}
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={load}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-semibold bg-rose-500 text-white hover:bg-rose-400 shrink-0"
        >
          <RefreshCw className="w-3.5 h-3.5" /> Retry
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Settings & Integrations</h1>
          <p className="text-sm text-zinc-600 dark:text-zinc-400 mt-0.5">
            Connect self-hosted upstream tools via local{' '}
            <code className="text-amber-600 dark:text-amber-500">.env</code>. Secrets are masked on read and never committed.
          </p>
        </div>
        <button
          type="button"
          disabled={resetting}
          onClick={handleResetDemo}
          className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-medium border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] hover:border-amber-500/50 disabled:opacity-50"
        >
          <RotateCcw className="w-3.5 h-3.5" /> {resetting ? 'Resetting…' : 'Reset Demo Data'}
        </button>
      </div>

      {notice && (
        <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-4 py-2.5 text-xs text-emerald-700 dark:text-emerald-300 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 shrink-0" /> {notice}
        </div>
      )}

      {error && (
        <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-700 dark:text-rose-300 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" /> {error}
        </div>
      )}

      {/* Integration Status Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {settings.integrations.map((item) => (
          <div
            key={item.id}
            className="rounded-xl border border-zinc-200 dark:border-zinc-800/80 bg-white dark:bg-[#111114] p-4 flex flex-col justify-between"
          >
            <div>
              <div className="flex items-center justify-between gap-2 mb-2">
                <span className="text-xs font-bold">{item.name}</span>
                <span
                  className={`text-[10px] font-semibold px-2 py-0.5 rounded-full shrink-0 ${
                    item.status === 'connected'
                      ? 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-400'
                      : item.status === 'local_fallback'
                      ? 'bg-amber-500/15 text-amber-700 dark:text-amber-400'
                      : 'bg-zinc-500/15 text-zinc-600 dark:text-zinc-400'
                  }`}
                >
                  {item.status === 'connected'
                    ? 'Connected'
                    : item.status === 'local_fallback'
                    ? 'Built-in Fallback'
                    : 'Optional'}
                </span>
              </div>
              <p className="text-[11px] text-zinc-600 dark:text-zinc-400 mb-2">{item.detail}</p>
              <p className="text-[11px] text-zinc-600 dark:text-zinc-400 leading-relaxed bg-zinc-50 dark:bg-[#0a0a0b] border border-zinc-200 dark:border-zinc-800/80 rounded-lg p-2.5">
                <strong className="text-zinc-800 dark:text-zinc-200">How to get keys:</strong> {item.guide}
              </p>
            </div>
            <div className="mt-3 pt-2.5 border-t border-zinc-200 dark:border-zinc-800/70 flex items-center justify-between text-[11px]">
              <span className="text-zinc-500">{item.category}</span>
              <a
                href={item.repo}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 text-amber-600 dark:text-amber-500 hover:text-amber-500 font-medium"
              >
                Upstream Docs <ExternalLink className="w-3 h-3" />
              </a>
            </div>
          </div>
        ))}
      </div>

      {/* Editable .env Form */}
      <form
        onSubmit={handleSave}
        className="rounded-xl border border-zinc-200 dark:border-zinc-800/80 bg-white dark:bg-[#111114] p-5 sm:p-6 space-y-5"
      >
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Sliders className="w-4 h-4 text-amber-500" />
            <h2 className="text-sm font-semibold">Environment Variables (.env)</h2>
          </div>
          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg text-xs font-semibold bg-amber-500 hover:bg-amber-400 text-zinc-950 disabled:opacity-50"
          >
            <Save className="w-3.5 h-3.5" /> {saving ? 'Saving…' : 'Save to .env'}
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {Object.entries(settings.env).map(([key, meta]) => (
            <div key={key}>
              <div className="flex items-center justify-between mb-1">
                <label
                  htmlFor={`env-${key}`}
                  className="font-mono text-[11px] font-semibold text-zinc-700 dark:text-zinc-300"
                >
                  {key}
                </label>
                {meta.is_secret && (
                  <span className="text-[10px] text-zinc-500">masked secret</span>
                )}
              </div>
              <input
                id={`env-${key}`}
                type="text"
                value={form[key] ?? ''}
                onChange={(e) => setForm((prev) => ({ ...prev, [key]: e.target.value }))}
                placeholder={meta.is_set ? 'Configured' : 'Not set (optional)'}
                className="w-full px-3 py-2 text-xs font-mono rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-[#0a0a0b] focus:outline-none focus:border-amber-500"
              />
            </div>
          ))}
        </div>
      </form>
    </div>
  );
}
