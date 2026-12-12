import { useCallback, useEffect, useMemo, useState } from 'react';
import { Puck, type Data } from '@puckeditor/core';
import '@puckeditor/core/puck.css';
import {
  AlertCircle,
  Check,
  ExternalLink,
  Globe,
  Paintbrush,
  Palette,
  Plus,
  RefreshCw,
  Save,
} from 'lucide-react';
import { api } from '../api';
import { createPuckConfig } from '../puck/config';
import type { LandingPage } from '../types';

interface Props {
  initialPageId?: string;
  onNavigate?: (tab: string) => void;
}

export function EditorView({ initialPageId, onNavigate }: Props) {
  const [pages, setPages] = useState<LandingPage[]>([]);
  const [selectedId, setSelectedId] = useState<string>(initialPageId || '');
  const [page, setPage] = useState<LandingPage | null>(null);
  const [activeVariant, setActiveVariant] = useState<string>('control');
  const [accentColor, setAccentColor] = useState<string>('#d97706');
  const [loadingList, setLoadingList] = useState(true);
  const [loadingPage, setLoadingPage] = useState(false);
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);
  const [savedNotice, setSavedNotice] = useState('');

  const loadPages = useCallback(async () => {
    setLoadingList(true);
    setError('');
    try {
      const list = await api.listPages();
      setPages(list);
      setSelectedId((prev) => {
        if (prev && list.some((p) => p.id === prev)) return prev;
        if (initialPageId && list.some((p) => p.id === initialPageId)) return initialPageId;
        return list[0]?.id || '';
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load pages');
    } finally {
      setLoadingList(false);
    }
  }, [initialPageId]);

  useEffect(() => {
    loadPages();
  }, [loadPages]);

  useEffect(() => {
    if (initialPageId) {
      setSelectedId(initialPageId);
    }
  }, [initialPageId]);

  useEffect(() => {
    if (!selectedId) {
      setPage(null);
      return;
    }
    let cancelled = false;
    setLoadingPage(true);
    setError('');
    api
      .getPage(selectedId)
      .then((p) => {
        if (cancelled) return;
        setPage(p);
        setAccentColor(p.theme?.accentColor || '#d97706');
        setActiveVariant('control');
      })
      .catch((err) => {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Failed to load page data');
      })
      .finally(() => {
        if (!cancelled) setLoadingPage(false);
      });
    return () => {
      cancelled = true;
    };
  }, [selectedId]);

  const config = useMemo(
    () =>
      createPuckConfig({
        accentColor,
        backgroundColor: page?.theme?.backgroundColor || '#faf8f5',
        textColor: page?.theme?.textColor || '#18181b',
      }),
    [accentColor, page?.theme?.backgroundColor, page?.theme?.textColor]
  );

  const variantKeys = useMemo(() => {
    if (!page) return ['control'];
    const keys = Object.keys(page.variants_data || {});
    return keys.length ? keys : ['control'];
  }, [page]);

  const currentData: Data = useMemo(() => {
    if (!page) return { content: [], root: { props: {} } };
    const raw =
      page.variants_data?.[activeVariant] || page.puck_data || { content: [], root: { props: {} } };
    return raw as unknown as Data;
  }, [page, activeVariant]);

  const flashNotice = (msg: string) => {
    setSavedNotice(msg);
    setTimeout(() => setSavedNotice(''), 2500);
  };

  const handleSave = async (data: Data) => {
    if (!page) return;
    setSaving(true);
    setError('');
    try {
      const nextVariants = {
        ...(page.variants_data || {}),
        [activeVariant]: data,
      };
      const updated = await api.updatePage(page.id, {
        puck_data: activeVariant === 'control' ? data : page.puck_data,
        variants_data: nextVariants,
        theme: { ...(page.theme || {}), accentColor },
      });
      setPage(updated);
      flashNotice(`Saved "${activeVariant}"`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save changes');
    } finally {
      setSaving(false);
    }
  };

  const handleSaveTheme = async (nextAccent: string) => {
    setAccentColor(nextAccent);
    if (!page) return;
    setError('');
    try {
      const updated = await api.updatePage(page.id, {
        theme: { ...(page.theme || {}), accentColor: nextAccent },
      });
      setPage(updated);
      flashNotice('Theme updated');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update theme');
    }
  };

  const handleAddVariant = async () => {
    if (!page) return;
    const raw = prompt('New variant ID (letters, numbers, hyphens, e.g. variant-b):', 'variant-b');
    if (!raw) return;
    const cleaned = raw.trim().toLowerCase().replace(/[^a-z0-9_-]+/g, '-');
    if (!cleaned) return;
    if (page.variants_data && cleaned in page.variants_data) {
      setActiveVariant(cleaned);
      return;
    }
    setError('');
    try {
      const cloned = JSON.parse(JSON.stringify(currentData));
      const updated = await api.updatePage(page.id, {
        variants_data: { ...(page.variants_data || { control: page.puck_data }), [cleaned]: cloned },
      });
      setPage(updated);
      setActiveVariant(cleaned);
      flashNotice(`Created variant "${cleaned}"`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to add variant');
    }
  };

  const handleTogglePublish = async () => {
    if (!page) return;
    setError('');
    try {
      const updated =
        page.status === 'published'
          ? await api.unpublishPage(page.id)
          : await api.publishPage(page.id);
      setPage(updated);
      flashNotice(updated.status === 'published' ? 'Page published' : 'Moved to draft');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update publish status');
    }
  };

  if (loadingList) {
    return <div className="p-8 text-sm text-zinc-500">Loading Puck visual editor…</div>;
  }

  if (pages.length === 0) {
    return (
      <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] p-10 text-center">
        <Paintbrush className="w-7 h-7 text-amber-500 mx-auto mb-2" />
        <h2 className="text-sm font-bold">No landing pages to edit</h2>
        <p className="text-xs text-zinc-500 mt-1">
          Create a landing page from a starter template first, then customize blocks in Puck.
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
    );
  }

  if (loadingPage || !page) {
    return (
      <div className="space-y-4">
        {error && (
          <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-xs text-rose-700 dark:text-rose-300 flex items-center justify-between">
            <span className="inline-flex items-center gap-2">
              <AlertCircle className="w-4 h-4" /> {error}
            </span>
            <button
              type="button"
              onClick={loadPages}
              className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-rose-500/20 font-semibold"
            >
              <RefreshCw className="w-3 h-3" /> Retry
            </button>
          </div>
        )}
        <div className="p-8 text-sm text-zinc-500">Loading page blocks…</div>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {error && (
        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-700 dark:text-rose-300 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" /> {error}
        </div>
      )}

      {/* Editor Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] px-4 py-2.5">
        <div className="flex flex-wrap items-center gap-3 min-w-0">
          <select
            value={page.id}
            onChange={(e) => setSelectedId(e.target.value)}
            aria-label="Select landing page"
            className="text-xs font-semibold px-3 py-1.5 rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-[#0a0a0b] max-w-[260px]"
          >
            {pages.map((p) => (
              <option key={p.id} value={p.id}>
                {p.title} (/p/{p.slug})
              </option>
            ))}
          </select>

          <div className="flex flex-wrap items-center gap-1.5 text-xs">
            <span className="text-zinc-500">Variant:</span>
            {variantKeys.map((vk) => (
              <button
                type="button"
                key={vk}
                onClick={() => setActiveVariant(vk)}
                className={`px-2.5 py-1 rounded-md font-mono text-[11px] transition ${
                  activeVariant === vk
                    ? 'bg-amber-500 text-zinc-950 font-bold'
                    : 'bg-zinc-100 dark:bg-zinc-800 text-zinc-600 dark:text-zinc-400 hover:text-zinc-900 dark:hover:text-zinc-100'
                }`}
              >
                {vk}
              </button>
            ))}
            <button
              type="button"
              onClick={handleAddVariant}
              title="Duplicate current variant"
              className="inline-flex items-center gap-0.5 px-2 py-1 rounded-md border border-dashed border-zinc-300 dark:border-zinc-700 text-[11px] text-zinc-500 hover:border-amber-500 hover:text-amber-500 transition"
            >
              <Plus className="w-3 h-3" /> Variant
            </button>
          </div>

          <label className="inline-flex items-center gap-1.5 text-xs text-zinc-600 dark:text-zinc-400">
            <Palette className="w-3.5 h-3.5 text-amber-500" />
            Accent:
            <input
              type="color"
              value={accentColor}
              onChange={(e) => handleSaveTheme(e.target.value)}
              className="w-6 h-6 rounded border-0 bg-transparent cursor-pointer"
            />
          </label>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {savedNotice && (
            <span className="inline-flex items-center gap-1 text-xs font-medium text-emerald-600 dark:text-emerald-400">
              <Check className="w-3.5 h-3.5" /> {savedNotice}
            </span>
          )}
          <button
            type="button"
            onClick={handleTogglePublish}
            className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition ${
              page.status === 'published'
                ? 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-400 border border-emerald-500/30'
                : 'bg-zinc-200 dark:bg-zinc-800 text-zinc-800 dark:text-zinc-200'
            }`}
          >
            <Globe className="w-3.5 h-3.5" />
            {page.status === 'published' ? 'Published' : 'Publish Page'}
          </button>
          <a
            href={`/p/${page.slug}?variant=${encodeURIComponent(activeVariant)}${page.status === 'published' ? '' : '&preview=1'}`}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold border border-zinc-200 dark:border-zinc-800 hover:border-amber-500/60"
          >
            <ExternalLink className="w-3.5 h-3.5" /> Open /p/{page.slug}
          </a>
        </div>
      </div>

      {/* Real @puckeditor/core Editor */}
      <div className="flb-puck-wrapper bg-white text-zinc-900">
        <Puck
          key={`${page.id}:${activeVariant}`}
          config={config}
          data={currentData}
          onPublish={handleSave}
          overrides={{
            headerActions: ({ children }) => (
              <div className="flex items-center gap-2">
                {children}
                {saving && (
                  <span className="inline-flex items-center gap-1 text-xs text-zinc-500">
                    <Save className="w-3.5 h-3.5 animate-pulse" /> Saving…
                  </span>
                )}
              </div>
            ),
          }}
        />
      </div>
    </div>
  );
}
