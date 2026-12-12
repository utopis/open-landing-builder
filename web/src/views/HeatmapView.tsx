import { useCallback, useEffect, useRef, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  AlertCircle,
  Download,
  ExternalLink,
  Flame,
  MousePointerClick,
  Percent,
  RefreshCw,
  Target,
} from 'lucide-react';
import { api, downloadCsv } from '../api';
import type { HeatmapData, LandingPage } from '../types';

interface Props {
  onNavigate?: (tab: string) => void;
}

export function HeatmapView({ onNavigate }: Props) {
  const [pages, setPages] = useState<LandingPage[]>([]);
  const [pageId, setPageId] = useState('');
  const [variantId, setVariantId] = useState('all');
  const [data, setData] = useState<HeatmapData | null>(null);
  const [loadingPages, setLoadingPages] = useState(true);
  const [loadingMap, setLoadingMap] = useState(false);
  const [error, setError] = useState('');
  const [radius, setRadius] = useState(26);
  const [opacity, setOpacity] = useState(0.75);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  const loadPages = useCallback(async () => {
    setLoadingPages(true);
    setError('');
    try {
      const list = await api.listPages();
      setPages(list);
      setPageId((prev) => (prev && list.some((p) => p.id === prev) ? prev : list[0]?.id || ''));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load pages');
    } finally {
      setLoadingPages(false);
    }
  }, []);

  useEffect(() => {
    loadPages();
  }, [loadPages]);

  const loadHeatmap = useCallback(async () => {
    if (!pageId) {
      setData(null);
      return;
    }
    setLoadingMap(true);
    setError('');
    try {
      const hm = await api.getHeatmap(pageId, variantId);
      setData(hm);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load heatmap data');
    } finally {
      setLoadingMap(false);
    }
  }, [pageId, variantId]);

  useEffect(() => {
    loadHeatmap();
  }, [loadHeatmap]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || !data) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const w = canvas.width;
    const h = canvas.height;
    ctx.clearRect(0, 0, w, h);

    // Draw thermal density circles
    for (const pt of data.points) {
      const x = (pt.x_pct / 100) * w;
      const y = (pt.y_pct / 100) * h;
      const r = pt.is_cta ? radius * 1.18 : radius * 0.85;
      const grad = ctx.createRadialGradient(x, y, 2, x, y, r);
      if (pt.is_cta) {
        grad.addColorStop(0, 'rgba(239, 68, 68, 0.34)');
        grad.addColorStop(0.45, 'rgba(245, 158, 11, 0.22)');
        grad.addColorStop(0.8, 'rgba(34, 197, 94, 0.08)');
        grad.addColorStop(1, 'rgba(59, 130, 246, 0)');
      } else {
        grad.addColorStop(0, 'rgba(250, 204, 21, 0.26)');
        grad.addColorStop(0.55, 'rgba(56, 189, 248, 0.14)');
        grad.addColorStop(1, 'rgba(59, 130, 246, 0)');
      }
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(x, y, r, 0, Math.PI * 2);
      ctx.fill();
    }
  }, [data, radius]);

  const handleExport = async () => {
    if (!pageId) return;
    setError('');
    try {
      await downloadCsv(
        `/api/heatmap/export.csv?page_id=${encodeURIComponent(pageId)}&variant_id=${encodeURIComponent(variantId)}`,
        `heatmap_${pageId}.csv`
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Heatmap CSV export failed');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Click Heatmaps & Scroll Depth</h1>
          <p className="text-sm text-zinc-600 dark:text-zinc-400 mt-0.5">
            Aggregated click coordinates per page and variant overlaid directly on a scaled render of the live page.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <select
            value={pageId}
            onChange={(e) => {
              setPageId(e.target.value);
              setVariantId('all');
            }}
            aria-label="Select page for heatmap"
            disabled={pages.length === 0}
            className="text-xs font-medium px-3 py-2 rounded-lg border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] max-w-[240px]"
          >
            {pages.length === 0 && <option value="">No pages</option>}
            {pages.map((p) => (
              <option key={p.id} value={p.id}>
                {p.title}
              </option>
            ))}
          </select>

          <select
            value={variantId}
            onChange={(e) => setVariantId(e.target.value)}
            aria-label="Filter heatmap by variant"
            disabled={!pageId}
            className="text-xs font-mono px-3 py-2 rounded-lg border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114]"
          >
            <option value="all">All Variants</option>
            {(data?.variants || ['control']).map((v) => (
              <option key={v} value={v}>
                {v}
              </option>
            ))}
          </select>

          {pageId && (
            <button
              type="button"
              onClick={handleExport}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-medium border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] hover:border-amber-500/50"
            >
              <Download className="w-3.5 h-3.5" /> Export CSV
            </button>
          )}
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-xs text-rose-700 dark:text-rose-300 flex items-center justify-between gap-3">
          <span className="inline-flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            {error}
          </span>
          <button
            type="button"
            onClick={pageId ? loadHeatmap : loadPages}
            className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-rose-500/20 font-semibold shrink-0"
          >
            <RefreshCw className="w-3 h-3" /> Retry
          </button>
        </div>
      )}

      {loadingPages ? (
        <div className="p-8 text-center text-xs text-zinc-500">Loading landing pages…</div>
      ) : pages.length === 0 ? (
        <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] p-10 text-center">
          <Flame className="w-7 h-7 text-amber-500 mx-auto mb-2" />
          <h2 className="text-sm font-bold">No landing pages available</h2>
          <p className="text-xs text-zinc-500 mt-1">
            Create and publish a landing page to start collecting click heatmaps and scroll-depth retention.
          </p>
          {onNavigate && (
            <button
              type="button"
              onClick={() => onNavigate('pages')}
              className="mt-4 px-4 py-2 rounded-lg text-xs font-semibold bg-amber-500 hover:bg-amber-400 text-zinc-950"
            >
              Go to Pages
            </button>
          )}
        </div>
      ) : loadingMap && !data ? (
        <div className="p-8 text-center text-xs text-zinc-500">Loading heatmap density…</div>
      ) : (
        data && (
          <>
            {/* KPI Strip */}
            <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
              <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] p-4">
                <div className="flex items-center justify-between text-xs text-zinc-500 mb-2">
                  Total Tracked Clicks <MousePointerClick className="w-4 h-4 text-amber-500" />
                </div>
                <div className="text-2xl font-bold">{data.summary.total_clicks.toLocaleString()}</div>
              </div>
              <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] p-4">
                <div className="flex items-center justify-between text-xs text-zinc-500 mb-2">
                  CTA Click Share <Target className="w-4 h-4 text-amber-500" />
                </div>
                <div className="text-2xl font-bold">{data.summary.cta_share_pct}%</div>
                <div className="text-[11px] text-zinc-500">{data.summary.cta_clicks} CTA clicks</div>
              </div>
              <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] p-4">
                <div className="flex items-center justify-between text-xs text-zinc-500 mb-2">
                  Avg Scroll Depth <Percent className="w-4 h-4 text-amber-500" />
                </div>
                <div className="text-2xl font-bold">{data.summary.avg_scroll_engagement_pct}%</div>
              </div>
              <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] p-4">
                <div className="flex items-center justify-between text-xs text-zinc-500 mb-2">
                  Hottest Element <Flame className="w-4 h-4 text-amber-500" />
                </div>
                <div className="text-sm font-semibold truncate mt-1">{data.summary.top_element}</div>
              </div>
            </div>

            {data.points.length === 0 && (
              <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 px-4 py-3 text-xs text-amber-800 dark:text-amber-300 flex flex-wrap items-center justify-between gap-2">
                <span>
                  No click coordinates recorded for this page/variant yet. Open the live page and click around to populate the heatmap.
                </span>
                <a
                  href={`/p/${data.page_slug}?variant=${encodeURIComponent(
                    variantId === 'all' ? 'control' : variantId
                  )}`}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 font-semibold underline"
                >
                  Open /p/{data.page_slug} <ExternalLink className="w-3 h-3" />
                </a>
              </div>
            )}

            <div className="grid grid-cols-1 xl:grid-cols-3 gap-5">
              {/* Visual Overlay */}
              <div className="xl:col-span-2 rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] p-4 sm:p-5">
                <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
                  <div>
                    <h2 className="text-sm font-semibold">Click Density Overlay — /p/{data.page_slug}</h2>
                    <p className="text-xs text-zinc-500">
                      Red/amber zones indicate high CTA click density; cool blue/yellow indicates exploration clicks.
                    </p>
                  </div>
                  <div className="flex flex-wrap items-center gap-4 text-xs text-zinc-600 dark:text-zinc-400">
                    <label className="flex items-center gap-1.5">
                      Radius
                      <input
                        type="range"
                        min={14}
                        max={44}
                        value={radius}
                        onChange={(e) => setRadius(Number(e.target.value))}
                        className="w-20 accent-amber-500"
                      />
                    </label>
                    <label className="flex items-center gap-1.5">
                      Opacity
                      <input
                        type="range"
                        min={0.25}
                        max={1}
                        step={0.05}
                        value={opacity}
                        onChange={(e) => setOpacity(Number(e.target.value))}
                        className="w-20 accent-amber-500"
                      />
                    </label>
                  </div>
                </div>

                <div className="relative w-full h-[460px] sm:h-[640px] rounded-xl overflow-hidden border border-zinc-200 dark:border-zinc-800 bg-[#faf8f5]">
                  <iframe
                    title="Landing page heatmap preview"
                    src={`/p/${data.page_slug}?heatmap_preview=1&variant=${encodeURIComponent(
                      variantId === 'all' ? 'control' : variantId
                    )}`}
                    className="w-full h-full pointer-events-none select-none"
                  />
                  <canvas
                    ref={canvasRef}
                    width={900}
                    height={640}
                    style={{ opacity }}
                    className="absolute inset-0 w-full h-full pointer-events-none"
                  />
                </div>
              </div>

              {/* Scroll Funnel + Top Clicked Elements */}
              <div className="space-y-5">
                <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] p-5">
                  <h2 className="text-sm font-semibold mb-1">Scroll Depth Retention</h2>
                  <p className="text-xs text-zinc-500 mb-3">
                    Share of sessions reaching each page depth milestone
                  </p>
                  <div className="h-44">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={data.scroll_funnel} margin={{ top: 4, right: 8, left: -20, bottom: 0 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="rgba(113,113,122,0.18)" />
                        <XAxis dataKey="milestone" tick={{ fontSize: 11, fill: '#71717a' }} />
                        <YAxis tick={{ fontSize: 11, fill: '#71717a' }} unit="%" />
                        <Tooltip
                          contentStyle={{
                            backgroundColor: '#111114',
                            borderColor: '#27272a',
                            borderRadius: '8px',
                            fontSize: '12px',
                            color: '#f4f4f5',
                          }}
                        />
                        <Bar dataKey="pct_of_visitors" name="% Visitors" fill="#f59e0b" radius={[6, 6, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] overflow-hidden">
                  <div className="px-4 py-3 border-b border-zinc-200 dark:border-zinc-800">
                    <h2 className="text-sm font-semibold">Top Clicked Elements</h2>
                  </div>
                  {data.top_elements.length === 0 ? (
                    <div className="p-6 text-center text-xs text-zinc-500">
                      No clicked elements recorded yet for this view.
                    </div>
                  ) : (
                    <div className="max-h-80 overflow-y-auto divide-y divide-zinc-200 dark:divide-zinc-800/70 text-xs">
                      {data.top_elements.map((el, i) => (
                        <div key={i} className="px-4 py-2.5 flex items-center justify-between gap-2">
                          <div className="min-w-0">
                            <div className="font-medium truncate">{el.element_text}</div>
                            <div className="font-mono text-[10px] text-zinc-500 truncate">{el.selector}</div>
                          </div>
                          <div className="text-right shrink-0 tabular-nums">
                            <div className="font-bold">{el.clicks}</div>
                            <div className="text-[10px] text-amber-600 dark:text-amber-500">{el.share_pct}%</div>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </div>
          </>
        )
      )}
    </div>
  );
}
