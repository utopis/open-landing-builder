import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Area,
  AreaChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  AlertCircle,
  AlertTriangle,
  ArrowUpDown,
  CheckCircle2,
  Code2,
  Copy,
  Download,
  FlaskConical,
  Pause,
  Play,
  Plus,
  RefreshCw,
  Trash2,
  Trophy,
  X,
  XCircle,
} from 'lucide-react';
import { api, downloadCsv } from '../api';
import type { ExperimentReport, ExperimentSummary, LandingPage, VariantStats } from '../types';

interface Props {
  initialExpId?: string;
}

const LINE_COLORS = ['#a1a1aa', '#f59e0b', '#38bdf8', '#a855f7'];

export function ExperimentsView({ initialExpId }: Props) {
  const [experiments, setExperiments] = useState<ExperimentSummary[]>([]);
  const [pages, setPages] = useState<LandingPage[]>([]);
  const [selectedId, setSelectedId] = useState<string>(initialExpId || '');
  const [report, setReport] = useState<ExperimentReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadingReport, setLoadingReport] = useState(false);
  const [loadError, setLoadError] = useState('');
  const [actionError, setActionError] = useState('');
  const [sortCol, setSortCol] = useState<keyof VariantStats>('prob_to_beat_control_pct');
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('desc');
  const [showYaml, setShowYaml] = useState(false);
  const [yamlText, setYamlText] = useState('');
  const [yamlCopied, setYamlCopied] = useState(false);
  const [syncMsg, setSyncMsg] = useState('');
  const [showCreate, setShowCreate] = useState(false);

  // Create form
  const [expName, setExpName] = useState('');
  const [expPageId, setExpPageId] = useState('');
  const [expFlagKey, setExpFlagKey] = useState('');
  const [expVariantId, setExpVariantId] = useState('variant-b');
  const [expHypothesis, setExpHypothesis] = useState('');
  const [creating, setCreating] = useState(false);
  const [createError, setCreateError] = useState('');

  const loadList = useCallback(async () => {
    setLoading(true);
    setLoadError('');
    try {
      const [exps, pgs] = await Promise.all([api.listExperiments(), api.listPages()]);
      setExperiments(exps);
      setPages(pgs);
      setExpPageId((prev) => (prev && pgs.some((p) => p.id === prev) ? prev : pgs[0]?.id || ''));
      setSelectedId((prev) => {
        if (prev && exps.some((e) => e.id === prev)) return prev;
        if (initialExpId && exps.some((e) => e.id === initialExpId)) return initialExpId;
        return exps[0]?.id || '';
      });
    } catch (err) {
      setLoadError(err instanceof Error ? err.message : 'Failed to load split tests');
    } finally {
      setLoading(false);
    }
  }, [initialExpId]);

  useEffect(() => {
    loadList();
  }, [loadList]);

  useEffect(() => {
    if (initialExpId) setSelectedId(initialExpId);
  }, [initialExpId]);

  const loadReport = useCallback(async (id: string) => {
    if (!id) {
      setReport(null);
      return;
    }
    setLoadingReport(true);
    setActionError('');
    try {
      const rep = await api.experimentStats(id);
      setReport(rep);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Failed to load experiment metrics');
    } finally {
      setLoadingReport(false);
    }
  }, []);

  useEffect(() => {
    loadReport(selectedId);
  }, [selectedId, loadReport]);

  const sortedVariants = useMemo(() => {
    if (!report) return [];
    return [...report.variants].sort((a, b) => {
      const av = Number(a[sortCol] ?? 0);
      const bv = Number(b[sortCol] ?? 0);
      return sortDir === 'asc' ? av - bv : bv - av;
    });
  }, [report, sortCol, sortDir]);

  const toggleSort = (col: keyof VariantStats) => {
    if (sortCol === col) setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'));
    else {
      setSortCol(col);
      setSortDir('desc');
    }
  };

  const openYaml = async () => {
    setActionError('');
    try {
      const txt = await api.flagsYaml();
      setYamlText(txt);
      setShowYaml(true);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Could not load flags.goff.yaml');
    }
  };

  const handleShopifySync = async () => {
    setActionError('');
    setSyncMsg('Syncing…');
    try {
      const res = await api.syncShopify();
      if (res.status === 'skipped') {
        setSyncMsg(
          res.reason || 'Configure SHOPIFY_STORE & SHOPIFY_ADMIN_TOKEN in Settings to pull live orders.'
        );
      } else {
        setSyncMsg(
          `Scanned ${res.orders_scanned} orders; updated ${res.matched_experiment_rows ?? 0} daily rows.`
        );
        if (selectedId) await loadReport(selectedId);
      }
      setTimeout(() => setSyncMsg(''), 6000);
    } catch (err) {
      setSyncMsg('');
      setActionError(err instanceof Error ? err.message : 'Shopify order sync failed');
    }
  };

  const handleExport = async () => {
    setActionError('');
    try {
      await downloadCsv('/api/experiments/export.csv', 'experiments_bayesian_results.csv');
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'CSV export failed');
    }
  };

  const handleToggleStatus = async (exp: ExperimentSummary) => {
    setActionError('');
    const nextStatus = exp.status === 'running' ? 'paused' : 'running';
    try {
      await api.updateExperiment(exp.id, { status: nextStatus });
      await loadList();
      await loadReport(exp.id);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Failed to update experiment status');
    }
  };

  const handleShipWinner = async (exp: ExperimentSummary, winnerVariantId: string) => {
    if (
      !confirm(
        `Ship "${winnerVariantId}" to 100% traffic and mark "${exp.name}" as completed?`
      )
    )
      return;
    setActionError('');
    try {
      const nextVariants = exp.variants.map((v) => ({
        variant_id: v.variant_id,
        name: v.name,
        weight: v.variant_id === winnerVariantId ? 100 : 0,
        is_control: v.is_control,
        description: v.description || '',
      }));
      await api.updateExperiment(exp.id, { status: 'completed', variants: nextVariants });
      await loadList();
      await loadReport(exp.id);
      setSyncMsg(`Completed experiment and routed 100% traffic to "${winnerVariantId}".`);
      setTimeout(() => setSyncMsg(''), 5000);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Failed to ship winner');
    }
  };

  const handleDeleteExperiment = async (exp: ExperimentSummary) => {
    if (!confirm(`Delete split test "${exp.name}" and its historical daily metrics?`)) return;
    setActionError('');
    try {
      await api.deleteExperiment(exp.id);
      setSelectedId('');
      setReport(null);
      await loadList();
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Failed to delete experiment');
    }
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setCreateError('');
    if (!expPageId) {
      setCreateError('Create a landing page first before starting a split test.');
      return;
    }
    const key = (
      expFlagKey.trim() ||
      `lp-${expName
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, '-')
        .replace(/(^-|-$)/g, '')
        .slice(0, 28)}`
    )
      .toLowerCase()
      .replace(/\s+/g, '-');
    const challengerId = expVariantId.trim() || 'variant-b';
    if (challengerId.toLowerCase() === 'control') {
      setCreateError('Challenger variant ID must be different from "control".');
      return;
    }

    setCreating(true);
    try {
      const created = await api.createExperiment({
        name: expName.trim(),
        page_id: expPageId,
        flag_key: key,
        hypothesis: expHypothesis.trim(),
        status: 'running',
        min_visitors: 1000,
        min_days: 14,
        variants: [
          { variant_id: 'control', name: 'Control', weight: 50, is_control: true },
          { variant_id: challengerId, name: 'Challenger Variant', weight: 50, is_control: false },
        ],
      });
      setShowCreate(false);
      setExpName('');
      setExpFlagKey('');
      setExpHypothesis('');
      await loadList();
      setSelectedId(created.id);
    } catch (err) {
      setCreateError(err instanceof Error ? err.message : 'Failed to create experiment');
    } finally {
      setCreating(false);
    }
  };

  const rec = report?.recommendation;
  const activeExp = report?.experiment;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Bayesian Split Tests</h1>
          <p className="text-sm text-zinc-600 dark:text-zinc-400 mt-0.5">
            Beta-Binomial Monte Carlo evaluation (25k draws) with expected loss, 95% credible intervals, and guardrails.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={openYaml}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-medium border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] hover:border-amber-500/50"
          >
            <Code2 className="w-3.5 h-3.5 text-amber-500" /> flags.goff.yaml
          </button>
          <button
            type="button"
            onClick={handleShopifySync}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-medium border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] hover:border-amber-500/50"
          >
            <RefreshCw className="w-3.5 h-3.5" /> Sync Shopify UTMs
          </button>
          <button
            type="button"
            onClick={handleExport}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-medium border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] hover:border-amber-500/50"
          >
            <Download className="w-3.5 h-3.5" /> Export CSV
          </button>
          <button
            type="button"
            onClick={() => {
              setCreateError('');
              setShowCreate(true);
            }}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-semibold bg-amber-500 hover:bg-amber-400 text-zinc-950"
          >
            <Plus className="w-3.5 h-3.5" /> New Experiment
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

      {syncMsg && (
        <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 px-4 py-2.5 text-xs text-amber-800 dark:text-amber-300">
          {syncMsg}
        </div>
      )}

      {loading ? (
        <div className="p-8 text-center text-xs text-zinc-500">Loading split tests…</div>
      ) : experiments.length === 0 ? (
        <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] p-10 text-center">
          <FlaskConical className="w-7 h-7 text-amber-500 mx-auto mb-2" />
          <h2 className="text-sm font-bold">No split tests configured</h2>
          <p className="text-xs text-zinc-500 mt-1">
            Launch a 50/50 split test on any published landing page to measure Bayesian conversion lift.
          </p>
          <button
            type="button"
            onClick={() => setShowCreate(true)}
            className="mt-4 px-4 py-2 rounded-lg text-xs font-semibold bg-amber-500 hover:bg-amber-400 text-zinc-950"
          >
            New Experiment
          </button>
        </div>
      ) : (
        <>
          {/* Experiment Selector Tabs */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            {experiments.map((exp) => {
              const active = exp.id === selectedId;
              const act = exp.recommendation?.action;
              return (
                <button
                  type="button"
                  key={exp.id}
                  onClick={() => setSelectedId(exp.id)}
                  className={`text-left rounded-xl p-4 border transition ${
                    active
                      ? 'border-amber-500 bg-amber-500/5 dark:bg-[#15151a]'
                      : 'border-zinc-200 dark:border-zinc-800/80 bg-white dark:bg-[#111114] hover:border-zinc-400 dark:hover:border-zinc-700'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2 mb-1.5">
                    <span className="font-mono text-[10px] text-zinc-500 truncate">/p/{exp.page_slug}</span>
                    <div className="flex items-center gap-1 shrink-0">
                      {exp.status !== 'running' && (
                        <span className="text-[10px] font-bold uppercase px-2 py-0.5 rounded-full bg-zinc-500/15 text-zinc-600 dark:text-zinc-400">
                          {exp.status}
                        </span>
                      )}
                      {act === 'call_winner' && (
                        <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-emerald-500/15 text-emerald-700 dark:text-emerald-400">
                          WINNER
                        </span>
                      )}
                      {act === 'keep_running' && (
                        <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-amber-500/15 text-amber-700 dark:text-amber-400">
                          INCONCLUSIVE
                        </span>
                      )}
                      {act === 'keep_control' && (
                        <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-rose-500/15 text-rose-700 dark:text-rose-400">
                          LOSER
                        </span>
                      )}
                    </div>
                  </div>
                  <div className="text-xs font-semibold line-clamp-2">{exp.name}</div>
                  <div className="text-[11px] text-zinc-500 mt-1.5 truncate">
                    {exp.days_running}d running · Flag:{' '}
                    <code className="text-zinc-600 dark:text-zinc-400">{exp.flag_key}</code>
                  </div>
                </button>
              );
            })}
          </div>

          {loadingReport && !report && (
            <div className="p-6 text-center text-xs text-zinc-500">Computing Bayesian posteriors…</div>
          )}

          {report && rec && activeExp && (
            <>
              {/* Call the Winner Guardrail Banner */}
              <div
                className={`rounded-xl border p-5 ${
                  rec.action === 'call_winner'
                    ? 'border-emerald-500/40 bg-emerald-500/10'
                    : rec.action === 'keep_control'
                    ? 'border-rose-500/40 bg-rose-500/10'
                    : 'border-amber-500/40 bg-amber-500/10'
                }`}
              >
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div className="max-w-2xl">
                    <div className="flex items-center gap-2 font-bold text-sm">
                      {rec.action === 'call_winner' && (
                        <CheckCircle2 className="w-4 h-4 text-emerald-600 dark:text-emerald-400 shrink-0" />
                      )}
                      {rec.action === 'keep_running' && (
                        <AlertTriangle className="w-4 h-4 text-amber-600 dark:text-amber-400 shrink-0" />
                      )}
                      {rec.action === 'keep_control' && (
                        <XCircle className="w-4 h-4 text-rose-600 dark:text-rose-400 shrink-0" />
                      )}
                      <span>{rec.headline}</span>
                    </div>
                    <p className="text-xs opacity-90 mt-1 leading-relaxed">{rec.reason}</p>
                    <div className="flex flex-wrap items-center gap-2 mt-3">
                      {rec.winner_variant_id && activeExp.status !== 'completed' && (
                        <button
                          type="button"
                          onClick={() => handleShipWinner(activeExp, rec.winner_variant_id!)}
                          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-emerald-600 hover:bg-emerald-500 text-white transition"
                        >
                          <Trophy className="w-3.5 h-3.5" /> Ship Winner ({rec.winner_variant_id})
                        </button>
                      )}
                      <button
                        type="button"
                        onClick={() => handleToggleStatus(activeExp)}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium border border-zinc-300 dark:border-zinc-700 bg-white/80 dark:bg-[#111114]/80 hover:border-amber-500/60 transition"
                      >
                        {activeExp.status === 'running' ? (
                          <>
                            <Pause className="w-3.5 h-3.5" /> Pause Test
                          </>
                        ) : (
                          <>
                            <Play className="w-3.5 h-3.5" /> Resume Test
                          </>
                        )}
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDeleteExperiment(activeExp)}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium border border-rose-500/30 text-rose-600 dark:text-rose-400 hover:bg-rose-500/10 transition"
                      >
                        <Trash2 className="w-3.5 h-3.5" /> Delete
                      </button>
                    </div>
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-[11px] w-full lg:w-auto">
                    {rec.guardrails.map((g) => (
                      <div
                        key={g.id}
                        className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-white/70 dark:bg-black/25 border border-zinc-200 dark:border-white/10"
                      >
                        <span
                          className={
                            g.passed
                              ? 'text-emerald-600 dark:text-emerald-400 font-bold'
                              : 'text-amber-600 dark:text-amber-400'
                          }
                        >
                          {g.passed ? '✓' : '○'}
                        </span>
                        <span className="truncate">
                          {g.label}: <strong>{g.actual}</strong>
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              {/* Per-Variant Stats Table */}
              <div className="rounded-xl border border-zinc-200 dark:border-zinc-800/80 bg-white dark:bg-[#111114] overflow-hidden">
                <div className="px-5 py-3.5 border-b border-zinc-200 dark:border-zinc-800 flex items-center justify-between gap-2">
                  <h2 className="text-sm font-semibold">Per-Variant Bayesian Performance</h2>
                  <span className="text-xs text-zinc-500">{report.days_running} days of data</span>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-zinc-50 dark:bg-[#16161a] text-zinc-500 dark:text-zinc-400 border-b border-zinc-200 dark:border-zinc-800">
                      <tr>
                        <th className="px-5 py-3 font-medium">Variant</th>
                        <th className="px-3 py-3 font-medium text-right">Split</th>
                        <th className="px-3 py-3 font-medium text-right">
                          <button
                            type="button"
                            onClick={() => toggleSort('visitors')}
                            className="inline-flex items-center gap-1"
                          >
                            Visitors <ArrowUpDown className="w-3 h-3" />
                          </button>
                        </th>
                        <th className="px-3 py-3 font-medium text-right">CTR</th>
                        <th className="px-3 py-3 font-medium text-right">Orders</th>
                        <th className="px-3 py-3 font-medium text-right">
                          <button
                            type="button"
                            onClick={() => toggleSort('conversion_rate_pct')}
                            className="inline-flex items-center gap-1"
                          >
                            CVR (95% CI) <ArrowUpDown className="w-3 h-3" />
                          </button>
                        </th>
                        <th className="px-3 py-3 font-medium text-right">
                          <button
                            type="button"
                            onClick={() => toggleSort('rpv')}
                            className="inline-flex items-center gap-1"
                          >
                            RPV <ArrowUpDown className="w-3 h-3" />
                          </button>
                        </th>
                        <th className="px-3 py-3 font-medium text-right">Lift</th>
                        <th className="px-3 py-3 font-medium text-right">P(Beat Ctrl)</th>
                        <th className="px-4 py-3 font-medium text-right">Exp. Loss</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-zinc-200 dark:divide-zinc-800/70 tabular-nums">
                      {sortedVariants.map((v) => (
                        <tr key={v.variant_id}>
                          <td className="px-5 py-3.5">
                            <div className="font-semibold flex items-center gap-2">
                              {v.name}
                              {v.is_control && (
                                <span className="text-[10px] px-1.5 py-0.5 rounded bg-zinc-200 dark:bg-zinc-800 text-zinc-600 dark:text-zinc-400">
                                  CTRL
                                </span>
                              )}
                            </div>
                            <div className="font-mono text-[11px] text-zinc-500">{v.variant_id}</div>
                          </td>
                          <td className="px-3 py-3.5 text-right">{v.weight}%</td>
                          <td className="px-3 py-3.5 text-right">{v.visitors.toLocaleString()}</td>
                          <td className="px-3 py-3.5 text-right">{v.ctr_pct.toFixed(1)}%</td>
                          <td className="px-3 py-3.5 text-right">{v.orders.toLocaleString()}</td>
                          <td className="px-3 py-3.5 text-right">
                            <div className="font-semibold">{v.conversion_rate_pct.toFixed(2)}%</div>
                            <div className="text-[10px] text-zinc-500">
                              [{v.ci_95_low_pct.toFixed(2)}%, {v.ci_95_high_pct.toFixed(2)}%]
                            </div>
                          </td>
                          <td className="px-3 py-3.5 text-right font-semibold text-amber-600 dark:text-amber-500">
                            ${v.rpv.toFixed(2)}
                          </td>
                          <td
                            className={`px-3 py-3.5 text-right font-semibold ${
                              v.relative_lift_pct > 0
                                ? 'text-emerald-600 dark:text-emerald-400'
                                : v.relative_lift_pct < 0
                                ? 'text-rose-600 dark:text-rose-400'
                                : 'text-zinc-500 dark:text-zinc-400'
                            }`}
                          >
                            {v.is_control
                              ? 'Baseline'
                              : `${v.relative_lift_pct > 0 ? '+' : ''}${v.relative_lift_pct.toFixed(1)}%`}
                          </td>
                          <td className="px-3 py-3.5 text-right font-bold">
                            {v.is_control ? '—' : `${v.prob_to_beat_control_pct.toFixed(1)}%`}
                          </td>
                          <td className="px-4 py-3.5 text-right text-zinc-500 dark:text-zinc-400">
                            {v.expected_loss_pct.toFixed(3)}%
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Charts: Posterior Distribution & Daily Trend */}
              <div className="grid grid-cols-1 xl:grid-cols-2 gap-5">
                <div className="rounded-xl border border-zinc-200 dark:border-zinc-800/80 bg-white dark:bg-[#111114] p-5">
                  <h3 className="text-sm font-semibold mb-0.5">Beta Posterior Conversion Rate Distribution</h3>
                  <p className="text-xs text-zinc-500 mb-4">
                    Probability density of true conversion rate (%) for each variant
                  </p>
                  <div className="h-64">
                    <ResponsiveContainer width="100%" height="100%">
                      <AreaChart data={report.posterior_curve} margin={{ top: 8, right: 8, left: -16, bottom: 0 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="rgba(113,113,122,0.18)" />
                        <XAxis
                          dataKey="rate_pct"
                          tick={{ fontSize: 11, fill: '#71717a' }}
                          tickFormatter={(v: number) => `${v.toFixed(1)}%`}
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
                          labelFormatter={(v) => `CVR: ${v}%`}
                        />
                        <Legend wrapperStyle={{ fontSize: '11px' }} />
                        {report.variants.map((v, idx) => (
                          <Area
                            key={v.variant_id}
                            type="monotone"
                            dataKey={v.variant_id}
                            name={v.name}
                            stroke={LINE_COLORS[idx % LINE_COLORS.length]}
                            fill={LINE_COLORS[idx % LINE_COLORS.length]}
                            fillOpacity={0.22}
                            strokeWidth={2}
                          />
                        ))}
                      </AreaChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                <div className="rounded-xl border border-zinc-200 dark:border-zinc-800/80 bg-white dark:bg-[#111114] p-5">
                  <h3 className="text-sm font-semibold mb-0.5">Daily Conversion Rate Trend (%)</h3>
                  <p className="text-xs text-zinc-500 mb-4">
                    Check for novelty decay or weekday/weekend stability over time
                  </p>
                  {report.daily_trend.length === 0 ? (
                    <div className="h-64 flex flex-col items-center justify-center text-center text-xs text-zinc-500 border border-dashed border-zinc-200 dark:border-zinc-800 rounded-lg p-6">
                      <div className="font-medium text-zinc-700 dark:text-zinc-300">
                        Waiting for first daily sessions
                      </div>
                      <p className="mt-1 max-w-xs">
                        Visit <code className="text-amber-500">/p/{activeExp.page_slug}</code> or sync Shopify UTM orders to populate daily CVR trends.
                      </p>
                    </div>
                  ) : (
                    <div className="h-64">
                      <ResponsiveContainer width="100%" height="100%">
                        <LineChart data={report.daily_trend} margin={{ top: 8, right: 8, left: -16, bottom: 0 }}>
                          <CartesianGrid strokeDasharray="3 3" stroke="rgba(113,113,122,0.18)" />
                          <XAxis
                            dataKey="day"
                            tick={{ fontSize: 11, fill: '#71717a' }}
                            tickFormatter={(v: string) => v.slice(5)}
                          />
                          <YAxis tick={{ fontSize: 11, fill: '#71717a' }} unit="%" />
                          <Tooltip
                            contentStyle={{
                              backgroundColor: '#111114',
                              borderColor: '#27272a',
                              borderRadius: '10px',
                              fontSize: '12px',
                              color: '#f4f4f5',
                            }}
                          />
                          <Legend wrapperStyle={{ fontSize: '11px' }} />
                          {report.variants.map((v, idx) => (
                            <Line
                              key={v.variant_id}
                              type="monotone"
                              dataKey={`${v.variant_id}_cvr`}
                              name={`${v.variant_id} CVR%`}
                              stroke={LINE_COLORS[idx % LINE_COLORS.length]}
                              strokeWidth={2}
                              dot={false}
                            />
                          ))}
                        </LineChart>
                      </ResponsiveContainer>
                    </div>
                  )}
                </div>
              </div>
            </>
          )}
        </>
      )}

      {/* flags.goff.yaml Modal */}
      {showYaml && (
        <div className="fixed inset-0 z-50 bg-black/70 flex items-center justify-center p-4">
          <div className="w-full max-w-2xl rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] text-zinc-900 dark:text-zinc-100 p-6 shadow-2xl">
            <div className="flex items-center justify-between gap-2 mb-3">
              <div>
                <h2 className="text-sm font-bold">GO Feature Flag Configuration (flags.goff.yaml)</h2>
                <p className="text-xs text-zinc-500 dark:text-zinc-400">
                  Evaluated in-app with sticky cookies, or mount into a GO Feature Flag Relay Proxy (OFREP).
                </p>
              </div>
              <div className="flex items-center gap-2 shrink-0">
                <button
                  type="button"
                  onClick={() => {
                    navigator.clipboard?.writeText(yamlText).catch(() => {});
                    setYamlCopied(true);
                    setTimeout(() => setYamlCopied(false), 1800);
                  }}
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md bg-amber-500 text-zinc-950 text-xs font-semibold"
                >
                  <Copy className="w-3 h-3" /> {yamlCopied ? 'Copied' : 'Copy'}
                </button>
                <button
                  type="button"
                  onClick={() => setShowYaml(false)}
                  className="text-zinc-500 hover:text-zinc-900 dark:hover:text-white"
                  aria-label="Close modal"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
            </div>
            <pre className="p-4 rounded-xl bg-zinc-950 border border-zinc-800 text-xs font-mono text-amber-300 overflow-auto max-h-96">
              {yamlText}
            </pre>
          </div>
        </div>
      )}

      {/* Create Experiment Modal */}
      {showCreate && (
        <div className="fixed inset-0 z-50 bg-black/70 flex items-center justify-center p-4">
          <div className="w-full max-w-md max-h-[90vh] overflow-y-auto rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] text-zinc-900 dark:text-zinc-100 p-6 shadow-2xl">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-sm font-bold">Create Split Test Experiment</h2>
              <button
                type="button"
                onClick={() => setShowCreate(false)}
                className="text-zinc-500 hover:text-zinc-900 dark:hover:text-white"
                aria-label="Close modal"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <form onSubmit={handleCreate} className="space-y-3">
              <div>
                <label className="block text-xs text-zinc-600 dark:text-zinc-400 mb-1">Experiment Name</label>
                <input
                  required
                  minLength={2}
                  value={expName}
                  onChange={(e) => setExpName(e.target.value)}
                  placeholder="e.g. Quiz Hero vs Direct Offer"
                  className="w-full px-3 py-2 text-xs rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-[#0a0a0b]"
                />
              </div>
              <div>
                <label className="block text-xs text-zinc-600 dark:text-zinc-400 mb-1">Target Landing Page</label>
                <select
                  value={expPageId}
                  onChange={(e) => setExpPageId(e.target.value)}
                  className="w-full px-3 py-2 text-xs rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-[#0a0a0b]"
                >
                  {pages.length === 0 && <option value="">No pages available</option>}
                  {pages.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.title} (/p/{p.slug})
                    </option>
                  ))}
                </select>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs text-zinc-600 dark:text-zinc-400 mb-1">Flag Key</label>
                  <input
                    value={expFlagKey}
                    onChange={(e) => setExpFlagKey(e.target.value)}
                    placeholder="lp-quiz-offer-test"
                    className="w-full px-3 py-2 text-xs font-mono rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-[#0a0a0b]"
                  />
                </div>
                <div>
                  <label className="block text-xs text-zinc-600 dark:text-zinc-400 mb-1">
                    Challenger Variant ID
                  </label>
                  <input
                    required
                    value={expVariantId}
                    onChange={(e) => setExpVariantId(e.target.value)}
                    className="w-full px-3 py-2 text-xs font-mono rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-[#0a0a0b]"
                  />
                </div>
              </div>
              <div>
                <label className="block text-xs text-zinc-600 dark:text-zinc-400 mb-1">Hypothesis</label>
                <textarea
                  rows={2}
                  value={expHypothesis}
                  onChange={(e) => setExpHypothesis(e.target.value)}
                  className="w-full px-3 py-2 text-xs rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-[#0a0a0b]"
                />
              </div>
              {createError && <div className="text-xs text-rose-600 dark:text-rose-400">{createError}</div>}
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowCreate(false)}
                  className="px-3 py-1.5 text-xs rounded-lg border border-zinc-200 dark:border-zinc-800 text-zinc-600 dark:text-zinc-300"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={creating || pages.length === 0}
                  className="px-4 py-1.5 text-xs font-semibold rounded-lg bg-amber-500 hover:bg-amber-400 text-zinc-950 disabled:opacity-50"
                >
                  {creating ? 'Launching…' : 'Launch 50/50 Split'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
