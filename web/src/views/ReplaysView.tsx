import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import rrwebPlayer from 'rrweb-player';
import 'rrweb-player/dist/style.css';
import {
  AlertCircle,
  ArrowUpDown,
  Download,
  Monitor,
  Play,
  PlayCircle,
  RefreshCw,
  ShieldCheck,
  Smartphone,
  Trash2,
} from 'lucide-react';
import { api, downloadCsv } from '../api';
import type { LandingPage, ReplaySession } from '../types';

export function ReplaysView() {
  const [sessions, setSessions] = useState<ReplaySession[]>([]);
  const [pages, setPages] = useState<LandingPage[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');
  const [actionError, setActionError] = useState('');
  const [playerError, setPlayerError] = useState('');
  const [pageFilter, setPageFilter] = useState('all');
  const [ctaOnly, setCtaOnly] = useState(false);
  const [sortBy, setSortBy] = useState<'created_at' | 'duration_ms' | 'max_scroll_pct'>('created_at');
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('desc');
  const [activeSession, setActiveSession] = useState<ReplaySession | null>(null);
  const [loadingEvents, setLoadingEvents] = useState(false);

  const playerHostRef = useRef<HTMLDivElement | null>(null);
  const playerInstanceRef = useRef<{ $destroy?: () => void } | null>(null);

  const loadSession = useCallback(async (sessionId: string) => {
    setLoadingEvents(true);
    setActionError('');
    setPlayerError('');
    try {
      const full = await api.getReplay(sessionId);
      setActiveSession(full);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Failed to load session events');
    } finally {
      setLoadingEvents(false);
    }
  }, []);

  const loadList = useCallback(async () => {
    setLoading(true);
    setLoadError('');
    try {
      const [replays, pgs] = await Promise.all([api.listReplays(), api.listPages()]);
      setSessions(replays);
      setPages(pgs);
      if (replays.length > 0) {
        loadSession(replays[0].session_id);
      } else {
        setActiveSession(null);
      }
    } catch (err) {
      setLoadError(err instanceof Error ? err.message : 'Failed to load session replays');
    } finally {
      setLoading(false);
    }
  }, [loadSession]);

  useEffect(() => {
    loadList();
  }, [loadList]);

  useEffect(() => {
    const host = playerHostRef.current;
    if (!host) return;

    if (playerInstanceRef.current?.$destroy) {
      try {
        playerInstanceRef.current.$destroy();
      } catch {
        // ignore cleanup error
      }
      playerInstanceRef.current = null;
    }
    host.innerHTML = '';
    setPlayerError('');

    if (!activeSession?.events || activeSession.events.length < 2) {
      return;
    }

    try {
      const available = Math.max(260, host.clientWidth - 16);
      const width = Math.min(760, available);
      const instance = new rrwebPlayer({
        target: host,
        props: {
          // eslint-disable-next-line @typescript-eslint/no-explicit-any
          events: activeSession.events as any,
          width,
          height: Math.round(width * 0.62),
          autoPlay: true,
          showController: true,
          skipInactive: true,
          speedOption: [1, 2, 4],
        },
      });
      playerInstanceRef.current = instance as unknown as { $destroy?: () => void };
    } catch (err) {
      setPlayerError(err instanceof Error ? err.message : 'Unable to render session replay');
    }

    return () => {
      if (playerInstanceRef.current?.$destroy) {
        try {
          playerInstanceRef.current.$destroy();
        } catch {
          // ignore cleanup error
        }
        playerInstanceRef.current = null;
      }
      if (host) host.innerHTML = '';
    };
  }, [activeSession]);

  const filtered = useMemo(() => {
    return sessions
      .filter((s) => {
        if (pageFilter !== 'all' && s.page_id !== pageFilter) return false;
        if (ctaOnly && !s.clicked_cta) return false;
        return true;
      })
      .sort((a, b) => {
        const av = sortBy === 'created_at' ? a.created_at : Number(a[sortBy] || 0);
        const bv = sortBy === 'created_at' ? b.created_at : Number(b[sortBy] || 0);
        if (typeof av === 'string' && typeof bv === 'string') {
          return sortDir === 'asc' ? av.localeCompare(bv) : bv.localeCompare(av);
        }
        return sortDir === 'asc' ? Number(av) - Number(bv) : Number(bv) - Number(av);
      });
  }, [sessions, pageFilter, ctaOnly, sortBy, sortDir]);

  const toggleSort = (col: 'created_at' | 'duration_ms' | 'max_scroll_pct') => {
    if (sortBy === col) setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'));
    else {
      setSortBy(col);
      setSortDir('desc');
    }
  };

  const handleDelete = async (session: ReplaySession) => {
    if (!confirm(`Delete session recording "${session.session_id}"?`)) return;
    setActionError('');
    try {
      await api.deleteReplay(session.session_id);
      const next = sessions.filter((s) => s.session_id !== session.session_id);
      setSessions(next);
      if (activeSession?.session_id === session.session_id) {
        if (next.length > 0) {
          loadSession(next[0].session_id);
        } else {
          setActiveSession(null);
        }
      }
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Failed to delete session recording');
    }
  };

  const handleExport = async () => {
    setActionError('');
    try {
      await downloadCsv('/api/replays/export.csv', 'session_replays.csv');
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'CSV export failed');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">rrweb Session Replays</h1>
          <p className="text-sm text-zinc-600 dark:text-zinc-400 mt-0.5">
            Watch real DOM playbacks recorded on{' '}
            <code className="text-amber-600 dark:text-amber-500">/p/:slug</code> with all form inputs automatically masked.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <span className="inline-flex items-center gap-1.5 text-[11px] font-medium px-2.5 py-1.5 rounded-lg bg-emerald-500/10 text-emerald-700 dark:text-emerald-400 border border-emerald-500/20">
            <ShieldCheck className="w-3.5 h-3.5" /> maskAllInputs: true
          </span>
          <button
            type="button"
            onClick={handleExport}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-medium border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] hover:border-amber-500/50"
          >
            <Download className="w-3.5 h-3.5" /> Export CSV
          </button>
        </div>
      </div>

      {(loadError || actionError) && (
        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-xs text-rose-700 dark:text-rose-300 flex items-center justify-between gap-3">
          <span className="inline-flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            {loadError || actionError}
          </span>
          {loadError && (
            <button
              type="button"
              onClick={loadList}
              className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-rose-500/20 font-semibold shrink-0"
            >
              <RefreshCw className="w-3 h-3" /> Retry
            </button>
          )}
        </div>
      )}

      {/* Player Panel */}
      <div className="rounded-xl border border-zinc-200 dark:border-zinc-800/80 bg-white dark:bg-[#111114] p-4 sm:p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <div className="min-w-0">
            <div className="text-sm font-semibold truncate">
              {activeSession
                ? `${activeSession.page_title} · ${activeSession.session_id}`
                : 'Select a session below'}
            </div>
            {activeSession && (
              <div className="text-xs text-zinc-500 mt-0.5 flex flex-wrap items-center gap-3">
                <span>
                  Variant: <code className="text-amber-600 dark:text-amber-500">{activeSession.variant_id}</code>
                </span>
                <span>
                  Viewport: {activeSession.viewport_w}×{activeSession.viewport_h}
                </span>
                <span>Max Scroll: {Math.round(activeSession.max_scroll_pct)}%</span>
                <span>CTA Clicked: {activeSession.clicked_cta ? 'Yes ✓' : 'No'}</span>
              </div>
            )}
          </div>
          {loadingEvents && <span className="text-xs text-amber-500">Loading recording…</span>}
        </div>
        <div className="relative w-full min-h-[300px] sm:min-h-[380px] rounded-xl bg-zinc-100 dark:bg-[#0a0a0b] border border-zinc-200 dark:border-zinc-800/70 p-2 overflow-hidden flex justify-center items-center">
          <div ref={playerHostRef} className="w-full flex justify-center items-center" />
          {!loadingEvents && (!activeSession || (activeSession.events && activeSession.events.length < 2)) && (
            <div className="absolute inset-0 flex flex-col items-center justify-center text-center p-6 text-xs text-zinc-500 pointer-events-none">
              <PlayCircle className="w-7 h-7 text-zinc-400 mb-2" />
              <div className="font-semibold text-zinc-700 dark:text-zinc-300">
                {activeSession ? 'Recording has fewer than 2 events' : 'No session selected'}
              </div>
              <p className="mt-1 max-w-xs">
                Visit any published <code className="text-amber-500">/p/:slug</code> page to automatically record masked rrweb sessions.
              </p>
            </div>
          )}
          {playerError && (
            <div className="absolute inset-0 flex items-center justify-center p-6 text-xs text-rose-500 bg-black/50">
              {playerError}
            </div>
          )}
        </div>
      </div>

      {/* Filters + Sessions Table */}
      <div className="rounded-xl border border-zinc-200 dark:border-zinc-800/80 bg-white dark:bg-[#111114] overflow-hidden">
        <div className="px-4 sm:px-5 py-3.5 border-b border-zinc-200 dark:border-zinc-800 flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-3">
            <select
              value={pageFilter}
              onChange={(e) => setPageFilter(e.target.value)}
              aria-label="Filter replays by page"
              className="text-xs px-3 py-1.5 rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-[#0a0a0b] max-w-[240px]"
            >
              <option value="all">All Landing Pages</option>
              {pages.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.title}
                </option>
              ))}
            </select>
            <label className="inline-flex items-center gap-2 text-xs text-zinc-600 dark:text-zinc-400 cursor-pointer">
              <input
                type="checkbox"
                checked={ctaOnly}
                onChange={(e) => setCtaOnly(e.target.checked)}
                className="rounded accent-amber-500"
              />
              CTA clicks only
            </label>
          </div>
          <span className="text-xs text-zinc-500">{filtered.length} recorded sessions</span>
        </div>

        {loading ? (
          <div className="p-8 text-center text-xs text-zinc-500">Loading session replays…</div>
        ) : filtered.length === 0 ? (
          <div className="p-10 text-center text-xs text-zinc-500">
            <PlayCircle className="w-6 h-6 text-zinc-400 mx-auto mb-2" />
            {sessions.length === 0 ? (
              <>
                <div className="font-semibold text-zinc-700 dark:text-zinc-300">No session recordings yet</div>
                <p className="mt-1">
                  Open a published landing page at <code className="text-amber-500">/p/:slug</code> to capture your first masked replay.
                </p>
              </>
            ) : (
              <>
                <div className="font-semibold text-zinc-700 dark:text-zinc-300">
                  No sessions match your current filter
                </div>
                <button
                  type="button"
                  onClick={() => {
                    setPageFilter('all');
                    setCtaOnly(false);
                  }}
                  className="mt-3 px-3 py-1.5 rounded-lg text-xs font-medium border border-zinc-200 dark:border-zinc-800 hover:border-amber-500/50"
                >
                  Clear filters
                </button>
              </>
            )}
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-zinc-50 dark:bg-[#16161a] text-zinc-500 dark:text-zinc-400 border-b border-zinc-200 dark:border-zinc-800">
                <tr>
                  <th className="px-5 py-3 font-medium">Session</th>
                  <th className="px-4 py-3 font-medium">Page & Variant</th>
                  <th className="px-4 py-3 font-medium">Device</th>
                  <th className="px-4 py-3 font-medium text-right">
                    <button
                      type="button"
                      onClick={() => toggleSort('duration_ms')}
                      className="inline-flex items-center gap-1"
                    >
                      Duration <ArrowUpDown className="w-3 h-3" />
                    </button>
                  </th>
                  <th className="px-4 py-3 font-medium text-right">
                    <button
                      type="button"
                      onClick={() => toggleSort('max_scroll_pct')}
                      className="inline-flex items-center gap-1"
                    >
                      Scroll <ArrowUpDown className="w-3 h-3" />
                    </button>
                  </th>
                  <th className="px-4 py-3 font-medium">CTA Click</th>
                  <th className="px-4 py-3 font-medium text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-200 dark:divide-zinc-800/70">
                {filtered.map((s) => {
                  const isSelected = activeSession?.session_id === s.session_id;
                  return (
                    <tr
                      key={s.session_id}
                      className={isSelected ? 'bg-amber-500/10' : 'hover:bg-zinc-50 dark:hover:bg-zinc-900/40'}
                    >
                      <td className="px-5 py-3 font-mono text-[11px] whitespace-nowrap">{s.session_id}</td>
                      <td className="px-4 py-3">
                        <div className="font-medium truncate max-w-xs">{s.page_title}</div>
                        <span className="font-mono text-[10px] text-amber-600 dark:text-amber-500">
                          {s.variant_id}
                        </span>
                      </td>
                      <td className="px-4 py-3 whitespace-nowrap">
                        <span className="inline-flex items-center gap-1 text-zinc-500 dark:text-zinc-400 capitalize">
                          {s.device === 'mobile' ? (
                            <Smartphone className="w-3.5 h-3.5" />
                          ) : (
                            <Monitor className="w-3.5 h-3.5" />
                          )}
                          {s.device}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-right tabular-nums whitespace-nowrap">
                        {(s.duration_ms / 1000).toFixed(1)}s
                      </td>
                      <td className="px-4 py-3 text-right tabular-nums">
                        {Math.round(s.max_scroll_pct)}%
                      </td>
                      <td className="px-4 py-3 whitespace-nowrap">
                        {s.clicked_cta ? (
                          <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-500/15 text-emerald-700 dark:text-emerald-400">
                            Clicked CTA
                          </span>
                        ) : (
                          <span className="text-zinc-500">Bounced</span>
                        )}
                      </td>
                      <td className="px-4 py-3 text-right whitespace-nowrap">
                        <div className="inline-flex items-center gap-1.5">
                          <button
                            type="button"
                            onClick={() => loadSession(s.session_id)}
                            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md bg-amber-500 hover:bg-amber-400 text-zinc-950 font-semibold transition"
                          >
                            <Play className="w-3 h-3" /> Play
                          </button>
                          <button
                            type="button"
                            onClick={() => handleDelete(s)}
                            className="p-1.5 rounded-md text-zinc-400 hover:text-rose-500 transition"
                            title="Delete recording"
                            aria-label={`Delete session ${s.session_id}`}
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
