import { useCallback, useEffect, useState } from 'react';
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  AlertCircle,
  AlertTriangle,
  ArrowUpRight,
  CheckCircle2,
  DollarSign,
  FlaskConical,
  Layers,
  MousePointerClick,
  PlayCircle,
  RefreshCw,
  TrendingUp,
  Users,
  XCircle,
} from 'lucide-react';
import { api } from '../api';
import type { DashboardOverview } from '../types';

interface Props {
  onNavigate: (tab: string, targetId?: string) => void;
}

export function DashboardView({ onNavigate }: Props) {
  const [data, setData] = useState<DashboardOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = useCallback(() => {
    setLoading(true);
    setError('');
    api
      .overview()
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed to load dashboard overview'))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  if (loading && !data) {
    return (
      <div className="space-y-6 animate-pulse">
        <div className="h-8 w-56 rounded-lg bg-zinc-200 dark:bg-zinc-800/80" />
        <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
          {[0, 1, 2, 3].map((i) => (
            <div
              key={i}
              className="h-28 rounded-xl border border-zinc-200 dark:border-zinc-800/80 bg-white dark:bg-[#111114]"
            />
          ))}
        </div>
        <div className="h-72 rounded-xl border border-zinc-200 dark:border-zinc-800/80 bg-white dark:bg-[#111114]" />
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-start gap-3">
          <AlertCircle className="w-5 h-5 text-rose-500 shrink-0 mt-0.5" />
          <div>
            <div className="text-sm font-semibold text-rose-700 dark:text-rose-300">
              Could not load Command Overview
            </div>
            <p className="text-xs text-rose-600 dark:text-rose-400 mt-0.5">
              {error || 'Unexpected empty response from server.'}
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={load}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-semibold bg-rose-500 text-white hover:bg-rose-400 transition shrink-0"
        >
          <RefreshCw className="w-3.5 h-3.5" /> Retry
        </button>
      </div>
    );
  }

  const { kpis, experiments, daily_series } = data;

  const cards = [
    {
      label: '30d Landing Visitors',
      value: kpis.total_visitors.toLocaleString(),
      sub: `${kpis.ctr_pct}% CTA click-through`,
      icon: Users,
    },
    {
      label: 'Blended Conversion Rate',
      value: `${kpis.conversion_rate_pct}%`,
      sub: `${kpis.total_orders.toLocaleString()} attributed orders`,
      icon: TrendingUp,
    },
    {
      label: 'Revenue Per Visitor (RPV)',
      value: `$${kpis.rpv.toFixed(2)}`,
      sub: `$${Math.round(kpis.total_revenue).toLocaleString()} total attributed`,
      icon: DollarSign,
    },
    {
      label: 'Active Split Tests',
      value: `${kpis.running_experiments}`,
      sub: `${kpis.published_pages}/${kpis.total_pages} pages live · ${kpis.recorded_sessions} replays`,
      icon: FlaskConical,
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Command Overview</h1>
          <p className="text-sm text-zinc-600 dark:text-zinc-400 mt-0.5">
            Separate-subdomain advertorials, Bayesian split-test winners, and visitor telemetry — zero Shopify theme risk.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => onNavigate('pages')}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-semibold bg-amber-500 hover:bg-amber-400 text-zinc-950 transition"
          >
            <Layers className="w-3.5 h-3.5" />
            New Landing Page
          </button>
          <button
            type="button"
            onClick={() => onNavigate('experiments')}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-semibold border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] hover:border-amber-500/50 transition"
          >
            <FlaskConical className="w-3.5 h-3.5 text-amber-500" />
            Inspect Split Tests
          </button>
        </div>
      </div>

      {/* KPI Strip */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        {cards.map((c) => {
          const Icon = c.icon;
          return (
            <div
              key={c.label}
              className="rounded-xl border border-zinc-200 dark:border-zinc-800/80 bg-white dark:bg-[#111114] p-5"
            >
              <div className="flex items-center justify-between mb-3">
                <span className="text-xs font-medium text-zinc-500 dark:text-zinc-400">
                  {c.label}
                </span>
                <Icon className="w-4 h-4 text-amber-500" />
              </div>
              <div className="text-2xl font-bold tracking-tight">{c.value}</div>
              <div className="text-xs text-zinc-500 dark:text-zinc-400 mt-1">{c.sub}</div>
            </div>
          );
        })}
      </div>

      {/* Main Chart + Quick Actions */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-5">
        <div className="xl:col-span-2 rounded-xl border border-zinc-200 dark:border-zinc-800/80 bg-white dark:bg-[#111114] p-5">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
            <div>
              <h2 className="text-sm font-semibold">30-Day Funnel Revenue & Traffic</h2>
              <p className="text-xs text-zinc-500 dark:text-zinc-400">
                Daily landing page visitors vs. attributed Shopify revenue across active tests
              </p>
            </div>
            <span className="text-xs font-mono text-amber-700 dark:text-amber-400 bg-amber-500/10 px-2.5 py-1 rounded-md">
              Avg RPV ${kpis.rpv.toFixed(2)}
            </span>
          </div>
          {daily_series.length === 0 ? (
            <div className="h-64 flex flex-col items-center justify-center text-center text-xs text-zinc-500 border border-dashed border-zinc-200 dark:border-zinc-800 rounded-lg p-6">
              <TrendingUp className="w-6 h-6 text-zinc-400 mb-2" />
              <div className="font-medium text-zinc-700 dark:text-zinc-300">No daily experiment traffic yet</div>
              <p className="mt-1 max-w-xs">
                Publish a landing page and launch a split test to track visitors, clicks, and attributed revenue here.
              </p>
            </div>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={daily_series} margin={{ top: 8, right: 8, left: -12, bottom: 0 }}>
                  <defs>
                    <linearGradient id="revGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#f59e0b" stopOpacity={0.35} />
                      <stop offset="95%" stopColor="#f59e0b" stopOpacity={0} />
                    </linearGradient>
                    <linearGradient id="visGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#6366f1" stopOpacity={0.22} />
                      <stop offset="95%" stopColor="#6366f1" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(113,113,122,0.18)" />
                  <XAxis
                    dataKey="day"
                    tick={{ fontSize: 11, fill: '#71717a' }}
                    tickFormatter={(v: string) => v.slice(5)}
                  />
                  <YAxis tick={{ fontSize: 11, fill: '#71717a' }} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#111114',
                      borderColor: '#27272a',
                      borderRadius: '10px',
                      fontSize: '12px',
                      color: '#f4f4f5',
                    }}
                  />
                  <Area
                    type="monotone"
                    dataKey="revenue"
                    name="Revenue ($)"
                    stroke="#f59e0b"
                    strokeWidth={2}
                    fill="url(#revGrad)"
                  />
                  <Area
                    type="monotone"
                    dataKey="visitors"
                    name="Visitors"
                    stroke="#818cf8"
                    strokeWidth={1.7}
                    fill="url(#visGrad)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="rounded-xl border border-zinc-200 dark:border-zinc-800/80 bg-white dark:bg-[#111114] p-5 flex flex-col justify-between">
          <div>
            <h2 className="text-sm font-semibold mb-1">Operator Toolkit</h2>
            <p className="text-xs text-zinc-500 dark:text-zinc-400 mb-4">
              Jump straight into building, watching sessions, or inspecting click maps.
            </p>
            <div className="space-y-2.5">
              <button
                type="button"
                onClick={() => onNavigate('editor')}
                className="w-full text-left p-3 rounded-lg border border-zinc-200 dark:border-zinc-800 hover:border-amber-500/60 transition flex items-center justify-between"
              >
                <div>
                  <div className="text-xs font-semibold">Open Puck Visual Editor</div>
                  <div className="text-[11px] text-zinc-500">12 DTC blocks · 4 starter templates</div>
                </div>
                <ArrowUpRight className="w-4 h-4 text-amber-500 shrink-0" />
              </button>
              <button
                type="button"
                onClick={() => onNavigate('replays')}
                className="w-full text-left p-3 rounded-lg border border-zinc-200 dark:border-zinc-800 hover:border-amber-500/60 transition flex items-center justify-between"
              >
                <div className="flex items-center gap-2.5">
                  <PlayCircle className="w-4 h-4 text-amber-500 shrink-0" />
                  <div>
                    <div className="text-xs font-semibold">Watch rrweb Session Replays</div>
                    <div className="text-[11px] text-zinc-500">
                      {kpis.recorded_sessions} masked sessions recorded
                    </div>
                  </div>
                </div>
                <ArrowUpRight className="w-4 h-4 text-zinc-400 shrink-0" />
              </button>
              <button
                type="button"
                onClick={() => onNavigate('heatmap')}
                className="w-full text-left p-3 rounded-lg border border-zinc-200 dark:border-zinc-800 hover:border-amber-500/60 transition flex items-center justify-between"
              >
                <div className="flex items-center gap-2.5">
                  <MousePointerClick className="w-4 h-4 text-amber-500 shrink-0" />
                  <div>
                    <div className="text-xs font-semibold">Inspect Click Heatmaps</div>
                    <div className="text-[11px] text-zinc-500">Scroll depth + CTA hotspots by variant</div>
                  </div>
                </div>
                <ArrowUpRight className="w-4 h-4 text-zinc-400 shrink-0" />
              </button>
            </div>
          </div>
          <div className="mt-4 pt-3 border-t border-zinc-200 dark:border-zinc-800 text-[11px] text-zinc-500">
            All CTA links append <code className="text-amber-600 dark:text-amber-500">utm_content=variant</code> automatically.
          </div>
        </div>
      </div>

      {/* Active Experiments Leaderboard */}
      <div className="rounded-xl border border-zinc-200 dark:border-zinc-800/80 bg-white dark:bg-[#111114] overflow-hidden">
        <div className="px-5 py-4 border-b border-zinc-200 dark:border-zinc-800 flex items-center justify-between gap-2">
          <div>
            <h2 className="text-sm font-semibold">Running Split Tests — Bayesian Status</h2>
            <p className="text-xs text-zinc-500 dark:text-zinc-400">
              Click any experiment to inspect Beta posterior curves and call a winner.
            </p>
          </div>
          <button
            type="button"
            onClick={() => onNavigate('experiments')}
            className="text-xs font-semibold text-amber-600 dark:text-amber-500 hover:text-amber-500 shrink-0"
          >
            View all →
          </button>
        </div>
        {experiments.length === 0 ? (
          <div className="p-10 text-center text-xs text-zinc-500">
            <FlaskConical className="w-6 h-6 text-zinc-400 mx-auto mb-2" />
            <div className="font-semibold text-zinc-700 dark:text-zinc-300">No split tests yet</div>
            <p className="mt-1">Launch your first 50/50 split test to compare hooks and offers.</p>
            <button
              type="button"
              onClick={() => onNavigate('experiments')}
              className="mt-3 px-3.5 py-2 rounded-lg text-xs font-semibold bg-amber-500 hover:bg-amber-400 text-zinc-950 transition"
            >
              Create Split Test
            </button>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-zinc-50 dark:bg-[#16161a] text-zinc-500 dark:text-zinc-400 border-b border-zinc-200 dark:border-zinc-800">
                <tr>
                  <th className="px-5 py-3 font-medium">Experiment</th>
                  <th className="px-4 py-3 font-medium">Page</th>
                  <th className="px-4 py-3 font-medium text-right">Visitors</th>
                  <th className="px-4 py-3 font-medium text-right">CVR Lift</th>
                  <th className="px-4 py-3 font-medium text-right">P(Beat Control)</th>
                  <th className="px-4 py-3 font-medium">Recommendation</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-200 dark:divide-zinc-800/70">
                {experiments.map((e) => (
                  <tr
                    key={e.id}
                    onClick={() => onNavigate('experiments', e.id)}
                    className="hover:bg-zinc-50 dark:hover:bg-zinc-900/50 cursor-pointer transition"
                  >
                    <td className="px-5 py-3.5 font-medium max-w-xs truncate">{e.name}</td>
                    <td className="px-4 py-3.5 font-mono text-zinc-500 whitespace-nowrap">/p/{e.page_slug}</td>
                    <td className="px-4 py-3.5 text-right tabular-nums">
                      {e.total_visitors.toLocaleString()}
                    </td>
                    <td
                      className={`px-4 py-3.5 text-right font-semibold tabular-nums ${
                        e.relative_lift_pct > 0
                          ? 'text-emerald-600 dark:text-emerald-400'
                          : e.relative_lift_pct < 0
                          ? 'text-rose-600 dark:text-rose-400'
                          : 'text-zinc-500 dark:text-zinc-400'
                      }`}
                    >
                      {e.relative_lift_pct > 0 ? '+' : ''}
                      {e.relative_lift_pct.toFixed(1)}%
                    </td>
                    <td className="px-4 py-3.5 text-right font-semibold tabular-nums">
                      {e.prob_to_beat_control_pct.toFixed(1)}%
                    </td>
                    <td className="px-4 py-3.5 whitespace-nowrap">
                      {e.recommendation === 'call_winner' && (
                        <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-semibold bg-emerald-500/15 text-emerald-700 dark:text-emerald-400">
                          <CheckCircle2 className="w-3 h-3" /> Call Winner
                        </span>
                      )}
                      {e.recommendation === 'keep_running' && (
                        <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-semibold bg-amber-500/15 text-amber-700 dark:text-amber-400">
                          <AlertTriangle className="w-3 h-3" /> Keep Running
                        </span>
                      )}
                      {e.recommendation === 'keep_control' && (
                        <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-semibold bg-rose-500/15 text-rose-700 dark:text-rose-400">
                          <XCircle className="w-3 h-3" /> Keep Control
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
