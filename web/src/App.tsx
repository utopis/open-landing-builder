import { useEffect, useState } from 'react';
import {
  AlertCircle,
  Camera,
  ExternalLink,
  Flame,
  FlaskConical,
  LayoutDashboard,
  Layers,
  Menu,
  Moon,
  Paintbrush,
  PlayCircle,
  Settings,
  Sun,
  X,
} from 'lucide-react';
import { api } from './api';
import type { HealthResponse } from './types';
import { DashboardView } from './views/DashboardView';
import { EditorView } from './views/EditorView';
import { ExperimentsView } from './views/ExperimentsView';
import { HeatmapView } from './views/HeatmapView';
import { PagesView } from './views/PagesView';
import { ReplaysView } from './views/ReplaysView';
import { SettingsView } from './views/SettingsView';
import { SnapshotsView } from './views/SnapshotsView';

const NAV_ITEMS = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard },
  { id: 'pages', label: 'Pages', icon: Layers },
  { id: 'editor', label: 'Visual Editor', icon: Paintbrush },
  { id: 'experiments', label: 'Split Tests', icon: FlaskConical },
  { id: 'replays', label: 'Session Replays', icon: PlayCircle },
  { id: 'heatmap', label: 'Heatmaps', icon: Flame },
  { id: 'snapshots', label: 'Snapshots', icon: Camera },
  { id: 'settings', label: 'Settings', icon: Settings },
] as const;

export function App() {
  const [tab, setTab] = useState<string>('overview');
  const [editorPageId, setEditorPageId] = useState<string | undefined>(undefined);
  const [selectedExpId, setSelectedExpId] = useState<string | undefined>(undefined);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthError, setHealthError] = useState<string>('');
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [darkMode, setDarkMode] = useState<boolean>(() => {
    try {
      const saved = localStorage.getItem('flb_theme');
      return saved ? saved === 'dark' : true;
    } catch {
      return true;
    }
  });

  const refreshHealth = () => {
    setHealthError('');
    api
      .health()
      .then(setHealth)
      .catch((err) => {
        setHealthError(err instanceof Error ? err.message : 'Unable to reach backend API');
      });
  };

  useEffect(() => {
    refreshHealth();
  }, []);

  useEffect(() => {
    const html = document.documentElement;
    if (darkMode) {
      html.classList.add('dark');
      try {
        localStorage.setItem('flb_theme', 'dark');
      } catch {
        // ignore storage errors
      }
    } else {
      html.classList.remove('dark');
      try {
        localStorage.setItem('flb_theme', 'light');
      } catch {
        // ignore storage errors
      }
    }
  }, [darkMode]);

  useEffect(() => {
    if (!mobileMenuOpen) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setMobileMenuOpen(false);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [mobileMenuOpen]);

  const handleNavigate = (nextTab: string, targetId?: string) => {
    if (nextTab === 'editor' && targetId) setEditorPageId(targetId);
    if (nextTab === 'experiments' && targetId) setSelectedExpId(targetId);
    setTab(nextTab);
    setMobileMenuOpen(false);
  };

  const sidebarContent = (
    <>
      <div>
        {/* AI Commerce Brand Header */}
        <div className="px-4 py-4 border-b border-zinc-200 dark:border-white/[0.06]">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-3 min-w-0">
              <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-violet-500 to-indigo-600 shadow-lg shadow-violet-500/25 ring-1 ring-white/15 flex items-center justify-center text-white font-black text-xs shrink-0">
                AI
              </div>
              <div className="min-w-0">
                <div className="text-[10px] font-bold uppercase tracking-[0.18em] text-violet-600 dark:text-violet-400">
                  AI COMMERCE
                </div>
                <div className="text-sm font-semibold tracking-tight text-zinc-900 dark:text-zinc-50 leading-tight truncate">
                  Open Landing Builder
                </div>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setMobileMenuOpen(false)}
              className="lg:hidden p-1.5 rounded-lg text-zinc-500 hover:text-zinc-900 dark:hover:text-zinc-100 hover:bg-zinc-100 dark:hover:bg-white/[0.06]"
              aria-label="Close navigation menu"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
          <div className="mt-2.5">
            <span className="inline-flex items-center px-2 py-0.5 rounded-md text-[10px] font-semibold uppercase tracking-[0.1em] bg-violet-500/15 text-violet-700 dark:text-violet-300 ring-1 ring-violet-500/25">
              $0/MO OPEN SOURCE
            </span>
          </div>
        </div>

        {/* Nav Links */}
        <nav className="p-2.5 space-y-1" aria-label="Primary navigation">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = tab === item.id;
            return (
              <button
                type="button"
                key={item.id}
                onClick={() => handleNavigate(item.id)}
                className={`w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-xs font-medium transition-all ${
                  active
                    ? 'bg-gradient-to-r from-violet-500/20 to-indigo-500/10 text-violet-700 dark:text-violet-300 ring-1 ring-violet-500/30 shadow-sm font-semibold'
                    : 'text-zinc-600 dark:text-zinc-400 hover:bg-zinc-100 dark:hover:bg-white/[0.04] hover:text-zinc-900 dark:hover:text-zinc-100'
                }`}
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>
      </div>

      {/* Footer: Mode Status + AI Commerce Community Link */}
      <div className="p-3 border-t border-zinc-200 dark:border-white/[0.06] space-y-2.5">
        {health?.demo_data && (
          <button
            type="button"
            onClick={() => handleNavigate('settings')}
            className="w-full text-left px-3 py-2 rounded-lg bg-amber-500/10 border border-amber-500/30 hover:border-amber-500/60 transition"
          >
            <div className="text-[10px] font-bold uppercase tracking-wider text-amber-600 dark:text-amber-400">
              ● DEMO DATA
            </div>
            <div className="text-[11px] text-zinc-600 dark:text-zinc-400 mt-0.5 truncate">
              {health.brand_name} · Click to connect keys
            </div>
          </button>
        )}
        <a
          href="https://ai-commerce-community.up.railway.app"
          target="_blank"
          rel="noreferrer"
          className="flex items-center justify-between px-3 py-2 rounded-lg text-xs font-semibold bg-zinc-100 dark:bg-white/[0.04] border border-zinc-200 dark:border-white/[0.08] hover:text-violet-600 dark:hover:text-violet-300 transition"
        >
          <span>AI Commerce Community</span>
          <ExternalLink className="w-3.5 h-3.5 text-violet-500 shrink-0" />
        </a>
      </div>
    </>
  );

  return (
    <div className="min-h-screen flex bg-zinc-50 text-zinc-900 dark:bg-transparent dark:text-zinc-100">
      {/* Desktop Obsidian Sidebar */}
      <aside className="hidden lg:flex w-60 shrink-0 border-r border-zinc-200 dark:border-white/[0.06] bg-white dark:bg-[#090b12]/90 dark:backdrop-blur-xl flex-col justify-between sticky top-0 h-screen">
        {sidebarContent}
      </aside>

      {/* Mobile Drawer Sidebar */}
      {mobileMenuOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div
            className="fixed inset-0 bg-black/70 backdrop-blur-sm"
            onClick={() => setMobileMenuOpen(false)}
          />
          <aside className="relative z-10 w-64 max-w-[82vw] h-full border-r border-zinc-200 dark:border-white/[0.08] bg-white dark:bg-[#090b12] flex flex-col justify-between shadow-2xl">
            {sidebarContent}
          </aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 min-w-0 flex flex-col">
        <header className="h-14 border-b border-zinc-200 dark:border-white/[0.06] bg-white/85 dark:bg-[#06070c]/80 backdrop-blur-xl px-4 sm:px-6 flex items-center justify-between gap-2 sticky top-0 z-30">
          <div className="flex items-center gap-2.5 min-w-0 text-xs">
            <button
              type="button"
              onClick={() => setMobileMenuOpen(true)}
              className="lg:hidden p-2 -ml-1 rounded-lg border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] text-zinc-700 dark:text-zinc-200 hover:border-amber-500/50 transition"
              aria-label="Open navigation menu"
            >
              <Menu className="w-4 h-4" />
            </button>
            <span className="font-semibold text-zinc-800 dark:text-zinc-200 truncate">
              {health?.brand_name || 'Open Landing Builder'}
            </span>
            {health?.demo_data ? (
              <span className="shrink-0 px-2 py-0.5 rounded-full text-[10px] font-bold tracking-wider uppercase bg-amber-500/15 text-amber-700 dark:text-amber-400 border border-amber-500/30">
                DEMO DATA
              </span>
            ) : health ? (
              <span className="shrink-0 px-2 py-0.5 rounded-full text-[10px] font-bold tracking-wider uppercase bg-emerald-500/15 text-emerald-700 dark:text-emerald-400 border border-emerald-500/30">
                LIVE MODE
              </span>
            ) : null}
          </div>

          <div className="flex items-center gap-2 sm:gap-3 shrink-0">
            <span className="hidden md:inline text-[11px] text-zinc-500 font-mono">
              Page builder · Split tests · Heatmaps ($0/mo)
            </span>
            <button
              type="button"
              onClick={() => setDarkMode((d) => !d)}
              className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] text-zinc-700 dark:text-zinc-300 hover:border-amber-500/50 transition text-xs font-medium"
              title={darkMode ? 'Switch to Light Mode' : 'Switch to Obsidian Dark Mode'}
              aria-label={darkMode ? 'Switch to Light Mode' : 'Switch to Obsidian Dark Mode'}
            >
              {darkMode ? (
                <>
                  <Sun className="w-3.5 h-3.5 text-amber-400" />
                  <span className="hidden sm:inline">Light</span>
                </>
              ) : (
                <>
                  <Moon className="w-3.5 h-3.5 text-zinc-700" />
                  <span className="hidden sm:inline">Dark</span>
                </>
              )}
            </button>
          </div>
        </header>

        {healthError && (
          <div className="mx-4 sm:mx-6 mt-4 rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-700 dark:text-rose-300 flex items-center justify-between gap-3">
            <span className="inline-flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              Backend API unreachable: {healthError}
            </span>
            <button
              type="button"
              onClick={refreshHealth}
              className="px-2.5 py-1 rounded-md bg-rose-500/20 hover:bg-rose-500/30 font-semibold shrink-0"
            >
              Retry
            </button>
          </div>
        )}

        <main className="flex-1 p-4 sm:p-6 max-w-[1440px] w-full mx-auto">
          {tab === 'overview' && <DashboardView onNavigate={handleNavigate} />}
          {tab === 'pages' && (
            <PagesView
              onEditPage={(pid) => {
                setEditorPageId(pid);
                setTab('editor');
              }}
            />
          )}
          {tab === 'editor' && (
            <EditorView initialPageId={editorPageId} onNavigate={handleNavigate} />
          )}
          {tab === 'experiments' && <ExperimentsView initialExpId={selectedExpId} />}
          {tab === 'replays' && <ReplaysView />}
          {tab === 'heatmap' && <HeatmapView onNavigate={handleNavigate} />}
          {tab === 'snapshots' && <SnapshotsView />}
          {tab === 'settings' && <SettingsView onConfigChanged={refreshHealth} />}
        </main>
      </div>
    </div>
  );
}

export default App;
