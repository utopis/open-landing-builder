import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  AlertCircle,
  AlertTriangle,
  Camera,
  Download,
  Eye,
  RefreshCw,
  Search,
  Trash2,
} from 'lucide-react';
import { api, downloadCsv } from '../api';
import type { ReferenceSnapshot } from '../types';

export function SnapshotsView() {
  const [snapshots, setSnapshots] = useState<ReferenceSnapshot[]>([]);
  const [selected, setSelected] = useState<ReferenceSnapshot | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');
  const [search, setSearch] = useState('');
  const [url, setUrl] = useState('');
  const [title, setTitle] = useState('');
  const [notes, setNotes] = useState('');
  const [capturing, setCapturing] = useState(false);
  const [error, setError] = useState('');

  const load = useCallback(async (preferredId?: string | null) => {
    setLoading(true);
    setLoadError('');
    try {
      const list = await api.listSnapshots();
      setSnapshots(list);
      setSelected((prev) => {
        if (preferredId !== undefined) {
          return list.find((s) => s.id === preferredId) || list[0] || null;
        }
        if (prev && list.some((s) => s.id === prev.id)) return prev;
        return list[0] || null;
      });
    } catch (err) {
      setLoadError(err instanceof Error ? err.message : 'Failed to load snapshots');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const filtered = useMemo(() => {
    if (!search.trim()) return snapshots;
    const q = search.toLowerCase();
    return snapshots.filter(
      (s) =>
        s.title.toLowerCase().includes(q) ||
        s.source_url.toLowerCase().includes(q) ||
        s.notes.toLowerCase().includes(q)
    );
  }, [snapshots, search]);

  const handleCapture = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setCapturing(true);
    try {
      const created = await api.createSnapshot({
        url: url.trim(),
        title: title.trim(),
        notes: notes.trim(),
      });
      setUrl('');
      setTitle('');
      setNotes('');
      await load(created.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Snapshot failed');
    } finally {
      setCapturing(false);
    }
  };

  const handleDelete = async (snap: ReferenceSnapshot) => {
    if (!confirm(`Delete snapshot "${snap.title}"?`)) return;
    setError('');
    try {
      await api.deleteSnapshot(snap.id);
      const nextPreferred = selected?.id === snap.id ? null : selected?.id;
      await load(nextPreferred);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to delete snapshot');
    }
  };

  const handleExport = async () => {
    setError('');
    try {
      await downloadCsv('/api/snapshots/export.csv', 'reference_snapshots.csv');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'CSV export failed');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Reference Snapshots (Monolith)</h1>
          <p className="text-sm text-zinc-600 dark:text-zinc-400 mt-0.5">
            Archive reference landing pages into single self-contained HTML files via{' '}
            <code className="text-amber-600 dark:text-amber-500">Y2Z/monolith</code> CLI (or built-in Python inliner).
          </p>
        </div>
        <button
          type="button"
          onClick={handleExport}
          className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-medium border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] hover:border-amber-500/50"
        >
          <Download className="w-3.5 h-3.5" /> Export CSV
        </button>
      </div>

      {/* Mandatory Compliance / Do Not Republish Banner */}
      <div className="rounded-xl border border-amber-500/40 bg-amber-500/10 p-4 flex items-start gap-3">
        <AlertTriangle className="w-5 h-5 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
        <div className="text-xs leading-relaxed">
          <strong className="text-amber-800 dark:text-amber-300">Structure Study Only — Do Not Republish:</strong>{' '}
          Never copy or republish another brand&apos;s copy, images, or pixel-for-pixel layout (copyright &amp; Meta ad policy risk). Use snapshots exclusively to study block cadence and rebuild 100% original pages inside Puck.
        </div>
      </div>

      {loadError && (
        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-xs text-rose-700 dark:text-rose-300 flex items-center justify-between gap-3">
          <span className="inline-flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            {loadError}
          </span>
          <button
            type="button"
            onClick={() => load()}
            className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-rose-500/20 font-semibold shrink-0"
          >
            <RefreshCw className="w-3 h-3" /> Retry
          </button>
        </div>
      )}

      {/* Capture Form */}
      <form
        onSubmit={handleCapture}
        className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] p-5 space-y-3"
      >
        <div className="text-xs font-semibold">Capture Reference URL Offline</div>
        <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
          <input
            required
            type="url"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="https://example.com/advertorial"
            className="md:col-span-2 px-3 py-2 text-xs rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-[#0a0a0b]"
          />
          <input
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Label / swipe title (optional)"
            className="px-3 py-2 text-xs rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-[#0a0a0b]"
          />
          <button
            type="submit"
            disabled={capturing}
            className="inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded-lg text-xs font-semibold bg-amber-500 hover:bg-amber-400 text-zinc-950 transition disabled:opacity-50"
          >
            <Camera className="w-3.5 h-3.5" />
            {capturing ? 'Snapshotting…' : 'Save Offline Snapshot'}
          </button>
        </div>
        <input
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
          placeholder="Structural notes (e.g. 'Good pacing between proof cards and 3-tier bundle box')"
          className="w-full px-3 py-2 text-xs rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-[#0a0a0b]"
        />
        {error && <div className="text-xs text-rose-600 dark:text-rose-400">{error}</div>}
      </form>

      <div className="grid grid-cols-1 xl:grid-cols-5 gap-5">
        {/* Archive List */}
        <div className="xl:col-span-2 rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] overflow-hidden flex flex-col">
          <div className="p-3 border-b border-zinc-200 dark:border-zinc-800">
            <div className="relative">
              <Search className="w-3.5 h-3.5 text-zinc-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search swipe archive…"
                className="w-full pl-8 pr-3 py-1.5 text-xs rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-[#0a0a0b]"
              />
            </div>
          </div>
          {loading ? (
            <div className="p-8 text-center text-xs text-zinc-500">Loading saved snapshots…</div>
          ) : filtered.length === 0 ? (
            <div className="p-8 text-center text-xs text-zinc-500">
              <Camera className="w-6 h-6 text-zinc-400 mx-auto mb-2" />
              {snapshots.length === 0 ? (
                <>
                  <div className="font-semibold text-zinc-700 dark:text-zinc-300">No saved snapshots yet</div>
                  <p className="mt-1">Paste any public reference URL above to save a single-file offline study copy.</p>
                </>
              ) : (
                <>
                  <div className="font-semibold text-zinc-700 dark:text-zinc-300">No snapshots match "{search}"</div>
                  <button
                    type="button"
                    onClick={() => setSearch('')}
                    className="mt-2 px-3 py-1 rounded-md border border-zinc-200 dark:border-zinc-800 text-xs"
                  >
                    Clear search
                  </button>
                </>
              )}
            </div>
          ) : (
            <div className="divide-y divide-zinc-200 dark:divide-zinc-800/70 max-h-[540px] overflow-y-auto">
              {filtered.map((snap) => (
                <div
                  key={snap.id}
                  onClick={() => setSelected(snap)}
                  className={`p-4 cursor-pointer transition ${
                    selected?.id === snap.id
                      ? 'bg-amber-500/10'
                      : 'hover:bg-zinc-50 dark:hover:bg-zinc-900/40'
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="font-semibold text-xs">{snap.title}</div>
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        handleDelete(snap);
                      }}
                      className="text-zinc-400 hover:text-rose-500 shrink-0"
                      title="Delete snapshot"
                      aria-label={`Delete ${snap.title}`}
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                  <div className="font-mono text-[10px] text-zinc-500 truncate mt-1">{snap.source_url}</div>
                  {snap.notes && (
                    <p className="text-[11px] text-zinc-600 dark:text-zinc-400 mt-1.5">{snap.notes}</p>
                  )}
                  <div className="flex items-center gap-2 mt-2 text-[10px] text-zinc-500">
                    <span className="px-1.5 py-0.5 rounded bg-zinc-100 dark:bg-zinc-800 font-mono">
                      {snap.method}
                    </span>
                    <span>{(snap.size_bytes / 1024).toFixed(1)} KB</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Sandboxed Offline Viewer */}
        <div className="xl:col-span-3 rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] overflow-hidden flex flex-col">
          <div className="px-4 py-3 border-b border-zinc-200 dark:border-zinc-800 flex items-center justify-between gap-2">
            <div className="flex items-center gap-2 text-xs font-semibold truncate">
              <Eye className="w-4 h-4 text-amber-500 shrink-0" />
              <span className="truncate">{selected ? selected.title : 'Select a snapshot'}</span>
            </div>
            <span className="text-[10px] font-mono text-zinc-500 shrink-0">sandboxed (scripts off)</span>
          </div>
          {selected ? (
            <iframe
              key={selected.id}
              title={selected.title}
              sandbox=""
              src={`/api/snapshots/${selected.id}/html`}
              className="w-full h-[460px] sm:h-[540px] bg-white"
            />
          ) : (
            <div className="h-[420px] sm:h-[540px] flex items-center justify-center text-xs text-zinc-500 p-6 text-center">
              Select or capture a snapshot to inspect its structure offline.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
