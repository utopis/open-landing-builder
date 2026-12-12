import { record } from 'rrweb';

interface FlbConfig {
  pageId: string;
  slug: string;
  variantId: string;
  experimentId?: string;
  sampleRate?: number;
  previewMode?: boolean;
}

declare global {
  interface Window {
    __FLB_CONFIG?: FlbConfig;
  }
}

(function initRrwebRecorder() {
  const cfg = window.__FLB_CONFIG;
  if (!cfg || cfg.previewMode) return;

  // Respect explicit EU/UK decline if consent banner was declined
  if (localStorage.getItem('flb_consent') === '0') return;

  const sampleRate = typeof cfg.sampleRate === 'number' ? cfg.sampleRate : 1.0;
  if (sampleRate <= 0) return;

  let sampled = sessionStorage.getItem('flb_rr_sampled');
  if (sampled === null) {
    sampled = Math.random() <= sampleRate ? '1' : '0';
    sessionStorage.setItem('flb_rr_sampled', sampled);
  }
  if (sampled !== '1') return;

  const sessionId =
    sessionStorage.getItem('flb_sid') ||
    `sess_${Math.random().toString(36).slice(2, 12)}`;
  sessionStorage.setItem('flb_sid', sessionId);

  let buffer: unknown[] = [];
  let maxScrollPct = 0;
  let clickedCta = false;

  const updateScroll = () => {
    const docH = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
    const pct = Math.min(100, Math.round((window.scrollY / docH) * 100));
    if (pct > maxScrollPct) maxScrollPct = pct;
  };
  window.addEventListener('scroll', updateScroll, { passive: true });
  document.addEventListener('click', (e) => {
    const el = (e.target as HTMLElement | null)?.closest?.('[data-flb-cta]');
    if (el) clickedCta = true;
  });

  const flush = (useBeacon = false) => {
    if (buffer.length === 0) return;
    const events = buffer;
    buffer = [];
    const payload = JSON.stringify({
      session_id: sessionId,
      page_id: cfg.pageId,
      slug: cfg.slug,
      variant_id: cfg.variantId || 'control',
      device: window.innerWidth < 768 ? 'mobile' : 'desktop',
      viewport_w: window.innerWidth,
      viewport_h: window.innerHeight,
      events,
      clicked_cta: clickedCta,
      max_scroll_pct: maxScrollPct,
    });
    if (useBeacon && navigator.sendBeacon) {
      navigator.sendBeacon('/api/rrweb', new Blob([payload], { type: 'application/json' }));
      return;
    }
    fetch('/api/rrweb', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: payload,
      keepalive: true,
    }).catch(() => {});
  };

  record({
    emit(event) {
      buffer.push(event);
      if (buffer.length >= 40) {
        flush(false);
      }
    },
    maskAllInputs: true,
    sampling: {
      mousemove: true,
      mouseInteraction: true,
      scroll: 250,
      input: 'last',
    },
  });

  window.setInterval(() => flush(false), 6000);
  window.addEventListener('pagehide', () => flush(true));
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'hidden') flush(true);
  });
})();
