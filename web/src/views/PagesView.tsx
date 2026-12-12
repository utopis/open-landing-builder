import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  AlertCircle,
  ArrowUpDown,
  Copy,
  Download,
  ExternalLink,
  Layers,
  Link2,
  Pencil,
  Plus,
  RefreshCw,
  Search,
  Trash2,
  X,
} from 'lucide-react';
import { api, downloadCsv } from '../api';
import type { LandingPage, PageTemplate } from '../types';

interface Props {
  onEditPage: (pageId: string) => void;
}

export function PagesView({ onEditPage }: Props) {
  const [pages, setPages] = useState<LandingPage[]>([]);
  const [templates, setTemplates] = useState<PageTemplate[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');
  const [actionError, setActionError] = useState('');
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState<'all' | 'published' | 'draft'>('all');
  const [sortBy, setSortBy] = useState<'updated_at' | 'title' | 'template_type'>('updated_at');
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('desc');
  const [showModal, setShowModal] = useState(false);

  // Create form state
  const [newTitle, setNewTitle] = useState('');
  const [newSlug, setNewSlug] = useState('');
  const [newTemplate, setNewTemplate] = useState('listicle');
  const [newShopifyUrl, setNewShopifyUrl] = useState(
    'https://aurelia-shine.myshopify.com/collections/waterproof-stacks'
  );
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState('');

  // CTA UTM Link Builder state
  const [utmBase, setUtmBase] = useState(
    'https://aurelia-shine.myshopify.com/collections/waterproof-stacks'
  );
  const [utmSource, setUtmSource] = useState('meta');
  const [utmMedium, setUtmMedium] = useState('paid_social');
  const [utmCampaign, setUtmCampaign] = useState('q4_listicle_waterproof');
  const [utmVariant, setUtmVariant] = useState('founder-hook');
  const [builtUrl, setBuiltUrl] = useState('');
  const [utmError, setUtmError] = useState('');
  const [copied, setCopied] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setLoadError('');
    try {
      const [p, t] = await Promise.all([api.listPages(), api.templates()]);
      setPages(p);
      setTemplates(t);
    } catch (err) {
      setLoadError(err instanceof Error ? err.message : 'Failed to load landing pages');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    if (!utmBase.trim()) {
      setBuiltUrl('');
      setUtmError('Enter a destination Shopify URL.');
      return;
    }
    let cancelled = false;
    api
      .buildUtm({
        base_url: utmBase,
        utm_source: utmSource,
        utm_medium: utmMedium,
        utm_campaign: utmCampaign,
        utm_content: utmVariant,
        variant_id: utmVariant,
      })
      .then((res) => {
        if (!cancelled) {
          setBuiltUrl(res.url);
          setUtmError('');
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setBuiltUrl('');
          setUtmError(err instanceof Error ? err.message : 'Invalid destination URL');
        }
      });
    return () => {
      cancelled = true;
    };
  }, [utmBase, utmSource, utmMedium, utmCampaign, utmVariant]);

  const filtered = useMemo(() => {
    return pages
      .filter((p) => {
        if (statusFilter !== 'all' && p.status !== statusFilter) return false;
        if (search.trim()) {
          const q = search.toLowerCase();
          return (
            p.title.toLowerCase().includes(q) ||
            p.slug.toLowerCase().includes(q) ||
            p.template_type.toLowerCase().includes(q)
          );
        }
        return true;
      })
      .sort((a, b) => {
        const av = String(a[sortBy] || '');
        const bv = String(b[sortBy] || '');
        return sortDir === 'asc' ? av.localeCompare(bv) : bv.localeCompare(av);
      });
  }, [pages, search, statusFilter, sortBy, sortDir]);

  const toggleSort = (col: 'updated_at' | 'title' | 'template_type') => {
    if (sortBy === col) setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'));
    else {
      setSortBy(col);
      setSortDir('asc');
    }
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    const slug = (
      newSlug.trim() ||
      newTitle
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, '-')
        .replace(/(^-|-$)/g, '')
    )
      .toLowerCase()
      .replace(/\s+/g, '-');

    if (slug.length < 2) {
      setError('Please enter a URL slug with at least 2 letters or numbers.');
      return;
    }

    setCreating(true);
    try {
      const created = await api.createPage({
        title: newTitle.trim(),
        slug,
        template_type: newTemplate,
        shopify_url: newShopifyUrl.trim(),
        utm_campaign: slug,
        status: 'draft',
      });
      setShowModal(false);
      setNewTitle('');
      setNewSlug('');
      await load();
      onEditPage(created.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create page');
    } finally {
      setCreating(false);
    }
  };

  const togglePublish = async (page: LandingPage) => {
    setActionError('');
    try {
      if (page.status === 'published') await api.unpublishPage(page.id);
      else await api.publishPage(page.id);
      await load();
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Failed to update publish status');
    }
  };

  const handleDelete = async (page: LandingPage) => {
    if (!confirm(`Delete landing page "${page.title}"? This also removes linked experiments.`)) return;
    setActionError('');
    try {
      await api.deletePage(page.id);
      await load();
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Failed to delete page');
    }
  };

  const handleExport = async () => {
    setActionError('');
    try {
      await downloadCsv('/api/pages/export.csv', 'landing_pages.csv');
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'CSV export failed');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Landing Pages & Advertorials</h1>
          <p className="text-sm text-zinc-600 dark:text-zinc-400 mt-0.5">
            Build from 4 DTC templates, publish to{' '}
            <code className="text-amber-600 dark:text-amber-500">/p/:slug</code>, and route buyers straight to Shopify checkout.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={handleExport}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-medium border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] hover:border-amber-500/50 transition"
          >
            <Download className="w-3.5 h-3.5" /> Export CSV
          </button>
          <button
            type="button"
            onClick={() => {
              setError('');
              setShowModal(true);
            }}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-semibold bg-amber-500 hover:bg-amber-400 text-zinc-950 transition"
          >
            <Plus className="w-3.5 h-3.5" /> Create Page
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
              onClick={load}
              className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-rose-500/20 hover:bg-rose-500/30 font-semibold shrink-0"
            >
              <RefreshCw className="w-3 h-3" /> Retry
            </button>
          )}
        </div>
      )}

      {/* Filters */}
      <div className="flex flex-wrap items-center gap-3">
        <div className="relative flex-1 min-w-[200px] max-w-sm">
          <Search className="w-4 h-4 text-zinc-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter by title, slug, template…"
            className="w-full pl-9 pr-3 py-2 text-xs rounded-lg border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] focus:outline-none focus:border-amber-500"
          />
        </div>
        <div className="flex items-center gap-1 p-1 rounded-lg border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114]">
          {(['all', 'published', 'draft'] as const).map((st) => (
            <button
              type="button"
              key={st}
              onClick={() => setStatusFilter(st)}
              className={`px-3 py-1 rounded-md text-xs font-medium capitalize transition ${
                statusFilter === st
                  ? 'bg-amber-500 text-zinc-950 font-semibold'
                  : 'text-zinc-500 hover:text-zinc-900 dark:hover:text-zinc-200'
              }`}
            >
              {st}
            </button>
          ))}
        </div>
      </div>

      {/* Table */}
      <div className="rounded-xl border border-zinc-200 dark:border-zinc-800/80 bg-white dark:bg-[#111114] overflow-hidden">
        {loading ? (
          <div className="p-8 text-center text-xs text-zinc-500">Loading landing pages…</div>
        ) : filtered.length === 0 ? (
          <div className="p-10 text-center text-xs text-zinc-500">
            <Layers className="w-6 h-6 text-zinc-400 mx-auto mb-2" />
            {pages.length === 0 ? (
              <>
                <div className="font-semibold text-zinc-700 dark:text-zinc-300">No landing pages yet</div>
                <p className="mt-1">Spin up your first advertorial, listicle, comparison, or quiz funnel.</p>
                <button
                  type="button"
                  onClick={() => setShowModal(true)}
                  className="mt-3 px-3.5 py-2 rounded-lg text-xs font-semibold bg-amber-500 hover:bg-amber-400 text-zinc-950"
                >
                  Create First Page
                </button>
              </>
            ) : (
              <>
                <div className="font-semibold text-zinc-700 dark:text-zinc-300">
                  No pages match your current filters
                </div>
                <button
                  type="button"
                  onClick={() => {
                    setSearch('');
                    setStatusFilter('all');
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
                  <th className="px-5 py-3 font-medium">
                    <button
                      type="button"
                      onClick={() => toggleSort('title')}
                      className="inline-flex items-center gap-1"
                    >
                      Page & Slug <ArrowUpDown className="w-3 h-3" />
                    </button>
                  </th>
                  <th className="px-4 py-3 font-medium">
                    <button
                      type="button"
                      onClick={() => toggleSort('template_type')}
                      className="inline-flex items-center gap-1"
                    >
                      Template <ArrowUpDown className="w-3 h-3" />
                    </button>
                  </th>
                  <th className="px-4 py-3 font-medium">Status</th>
                  <th className="px-4 py-3 font-medium">Split Test</th>
                  <th className="px-4 py-3 font-medium text-right">Blocks</th>
                  <th className="px-4 py-3 font-medium text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-200 dark:divide-zinc-800/70">
                {filtered.map((p) => (
                  <tr key={p.id} className="hover:bg-zinc-50 dark:hover:bg-zinc-900/40">
                    <td className="px-5 py-3.5">
                      <div className="font-semibold text-zinc-900 dark:text-zinc-100">{p.title}</div>
                      <div className="font-mono text-[11px] text-zinc-500 mt-0.5">/p/{p.slug}</div>
                    </td>
                    <td className="px-4 py-3.5">
                      <span className="capitalize px-2 py-0.5 rounded bg-zinc-100 dark:bg-zinc-800 text-zinc-700 dark:text-zinc-300 font-medium">
                        {p.template_type}
                      </span>
                    </td>
                    <td className="px-4 py-3.5 whitespace-nowrap">
                      <button
                        type="button"
                        onClick={() => togglePublish(p)}
                        title={p.status === 'published' ? 'Click to unpublish' : 'Click to publish'}
                        className={`px-2.5 py-0.5 rounded-full text-[11px] font-semibold transition ${
                          p.status === 'published'
                            ? 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-400 hover:bg-emerald-500/25'
                            : 'bg-zinc-500/15 text-zinc-600 dark:text-zinc-400 hover:bg-zinc-500/25'
                        }`}
                      >
                        {p.status === 'published' ? '● Published' : '○ Draft'}
                      </button>
                    </td>
                    <td className="px-4 py-3.5 whitespace-nowrap">
                      {p.active_experiment_name ? (
                        <span className="text-amber-600 dark:text-amber-400 font-medium">Active Test</span>
                      ) : (
                        <span className="text-zinc-500">—</span>
                      )}
                    </td>
                    <td className="px-4 py-3.5 text-right tabular-nums text-zinc-500 dark:text-zinc-400">
                      {p.block_count ?? p.puck_data?.content?.length ?? 0}
                    </td>
                    <td className="px-4 py-3.5 text-right whitespace-nowrap">
                      <div className="inline-flex items-center gap-1.5">
                        <button
                          type="button"
                          onClick={() => onEditPage(p.id)}
                          className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-md bg-amber-500/15 text-amber-700 dark:text-amber-400 hover:bg-amber-500 hover:text-zinc-950 font-semibold transition"
                        >
                          <Pencil className="w-3 h-3" /> Edit
                        </button>
                        <a
                          href={p.status === 'published' ? `/p/${p.slug}` : `/p/${p.slug}?variant=control&preview=1`}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-md border border-zinc-200 dark:border-zinc-800 hover:border-amber-500/50 transition"
                        >
                          <ExternalLink className="w-3 h-3" /> {p.status === 'published' ? 'Live' : 'Preview'}
                        </a>
                        <button
                          type="button"
                          onClick={() => handleDelete(p)}
                          className="p-1.5 rounded-md text-zinc-400 hover:text-rose-500 transition"
                          title="Delete page"
                          aria-label={`Delete ${p.title}`}
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* CTA UTM Link Builder */}
      <div className="rounded-xl border border-zinc-200 dark:border-zinc-800/80 bg-white dark:bg-[#111114] p-5">
        <div className="flex items-center gap-2 mb-3">
          <Link2 className="w-4 h-4 text-amber-500" />
          <h2 className="text-sm font-semibold">Shopify CTA UTM + Variant Link Builder</h2>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-5 gap-3 mb-3">
          <div className="md:col-span-2">
            <label className="block text-[11px] text-zinc-500 mb-1">Shopify Product / Cart URL</label>
            <input
              value={utmBase}
              onChange={(e) => setUtmBase(e.target.value)}
              className="w-full px-3 py-1.5 text-xs rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-[#0a0a0b]"
            />
          </div>
          <div>
            <label className="block text-[11px] text-zinc-500 mb-1">utm_source / medium</label>
            <div className="flex gap-1.5">
              <input
                value={utmSource}
                onChange={(e) => setUtmSource(e.target.value)}
                className="w-1/2 px-2 py-1.5 text-xs rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-[#0a0a0b]"
              />
              <input
                value={utmMedium}
                onChange={(e) => setUtmMedium(e.target.value)}
                className="w-1/2 px-2 py-1.5 text-xs rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-[#0a0a0b]"
              />
            </div>
          </div>
          <div>
            <label className="block text-[11px] text-zinc-500 mb-1">utm_campaign</label>
            <input
              value={utmCampaign}
              onChange={(e) => setUtmCampaign(e.target.value)}
              className="w-full px-3 py-1.5 text-xs rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-[#0a0a0b]"
            />
          </div>
          <div>
            <label className="block text-[11px] text-zinc-500 mb-1">Variant ID (utm_content)</label>
            <input
              value={utmVariant}
              onChange={(e) => setUtmVariant(e.target.value)}
              className="w-full px-3 py-1.5 text-xs rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-[#0a0a0b]"
            />
          </div>
        </div>
        {utmError ? (
          <div className="text-xs text-rose-600 dark:text-rose-400">{utmError}</div>
        ) : (
          <div className="flex items-center gap-2 bg-zinc-100 dark:bg-[#0a0a0b] border border-zinc-200 dark:border-zinc-800 rounded-lg px-3 py-2">
            <code className="text-[11px] text-amber-700 dark:text-amber-400 flex-1 truncate">{builtUrl}</code>
            <button
              type="button"
              disabled={!builtUrl}
              onClick={() => {
                if (!builtUrl) return;
                navigator.clipboard?.writeText(builtUrl).catch(() => {});
                setCopied(true);
                setTimeout(() => setCopied(false), 1800);
              }}
              className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-amber-500 hover:bg-amber-400 text-zinc-950 text-[11px] font-semibold shrink-0 disabled:opacity-50"
            >
              <Copy className="w-3 h-3" /> {copied ? 'Copied' : 'Copy'}
            </button>
          </div>
        )}
      </div>

      {/* Create Page Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 bg-black/70 flex items-center justify-center p-4">
          <div className="w-full max-w-lg max-h-[90vh] overflow-y-auto rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] text-zinc-900 dark:text-zinc-100 p-6 shadow-2xl">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-base font-bold">New Landing Page from Template</h2>
              <button
                type="button"
                onClick={() => setShowModal(false)}
                className="text-zinc-500 hover:text-zinc-900 dark:hover:text-white"
                aria-label="Close modal"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <form onSubmit={handleCreate} className="space-y-4">
              <div>
                <label className="block text-xs text-zinc-600 dark:text-zinc-400 mb-1">Page Title</label>
                <input
                  required
                  value={newTitle}
                  onChange={(e) => setNewTitle(e.target.value)}
                  placeholder="e.g. 7 Reasons Waterproof Gold Beats Vermeil"
                  className="w-full px-3 py-2 text-xs rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-[#0a0a0b]"
                />
              </div>
              <div>
                <label className="block text-xs text-zinc-600 dark:text-zinc-400 mb-1">URL Slug (/p/:slug)</label>
                <input
                  value={newSlug}
                  onChange={(e) => setNewSlug(e.target.value)}
                  placeholder="auto-generated-from-title"
                  className="w-full px-3 py-2 text-xs font-mono rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-[#0a0a0b]"
                />
              </div>
              <div>
                <label className="block text-xs text-zinc-600 dark:text-zinc-400 mb-1.5">Starter Template</label>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                  {templates.map((t) => (
                    <button
                      type="button"
                      key={t.id}
                      onClick={() => setNewTemplate(t.id)}
                      className={`text-left p-3 rounded-xl border transition ${
                        newTemplate === t.id
                          ? 'border-amber-500 bg-amber-500/10'
                          : 'border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-[#0a0a0b] hover:border-zinc-400 dark:hover:border-zinc-700'
                      }`}
                    >
                      <div className="text-xs font-semibold">{t.name}</div>
                      <div className="text-[11px] text-zinc-500 dark:text-zinc-400 mt-0.5 line-clamp-2">
                        {t.description}
                      </div>
                    </button>
                  ))}
                </div>
              </div>
              <div>
                <label className="block text-xs text-zinc-600 dark:text-zinc-400 mb-1">
                  Shopify Product / Cart URL
                </label>
                <input
                  value={newShopifyUrl}
                  onChange={(e) => setNewShopifyUrl(e.target.value)}
                  className="w-full px-3 py-2 text-xs rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-[#0a0a0b]"
                />
              </div>
              {error && <div className="text-xs text-rose-600 dark:text-rose-400">{error}</div>}
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="px-3.5 py-2 text-xs rounded-lg border border-zinc-200 dark:border-zinc-800 text-zinc-600 dark:text-zinc-300"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={creating}
                  className="px-4 py-2 text-xs font-semibold rounded-lg bg-amber-500 hover:bg-amber-400 text-zinc-950 disabled:opacity-50"
                >
                  {creating ? 'Creating…' : 'Create & Open in Puck'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
