export interface IntegrationStatus {
  id: string;
  name: string;
  category: string;
  configured: boolean;
  mode: string;
  status: 'connected' | 'local_fallback' | 'not_configured';
  detail: string;
  repo: string;
  keys: string[];
  guide: string;
}

export interface HealthResponse {
  status: string;
  version: string;
  mode: 'demo' | 'live';
  demo_data: boolean;
  brand_name: string;
  public_base_url: string;
  counts: {
    pages: number;
    experiments: number;
    replays: number;
    events: number;
    snapshots: number;
  };
  integrations: IntegrationStatus[];
}

export interface PageTheme {
  accentColor?: string;
  backgroundColor?: string;
  textColor?: string;
}

export interface LandingPage {
  id: string;
  slug: string;
  title: string;
  template_type: string;
  brand_name: string;
  shopify_url: string;
  utm_campaign: string;
  status: 'published' | 'draft';
  theme: PageTheme;
  puck_data: {
    content: Array<{ type: string; props: Record<string, unknown> }>;
    root: { props: Record<string, unknown> };
  };
  variants_data: Record<string, { content: Array<{ type: string; props: Record<string, unknown> }>; root: { props: Record<string, unknown> } }>;
  created_at: string;
  updated_at: string;
  active_experiment_id?: string | null;
  active_experiment_name?: string | null;
  block_count?: number;
}

export interface PageTemplate {
  id: string;
  name: string;
  description: string;
  theme: PageTheme;
  puck_data: LandingPage['puck_data'];
}

export interface VariantStats {
  variant_id: string;
  name: string;
  is_control: boolean;
  weight: number;
  visitors: number;
  cta_clicks: number;
  ctr_pct: number;
  orders: number;
  conversion_rate_pct: number;
  revenue: number;
  aov: number;
  rpv: number;
  relative_lift_pct: number;
  rpv_lift_pct: number;
  prob_to_beat_control_pct: number;
  expected_loss_pct: number;
  ci_95_low_pct: number;
  ci_95_high_pct: number;
}

export interface GuardrailItem {
  id: string;
  label: string;
  passed: boolean;
  actual: string;
}

export interface ExperimentRecommendation {
  action: 'call_winner' | 'keep_control' | 'keep_running';
  headline: string;
  reason: string;
  winner_variant_id: string | null;
  guardrails: GuardrailItem[];
}

export interface ExperimentSummary {
  id: string;
  name: string;
  page_id: string;
  page_slug: string;
  page_title: string;
  flag_key: string;
  hypothesis: string;
  status: string;
  min_visitors: number;
  min_days: number;
  started_at: string;
  days_running: number;
  variants: Array<{
    variant_id: string;
    name: string;
    weight: number;
    is_control: boolean;
    description: string;
  }>;
  variants_stats: VariantStats[];
  recommendation: ExperimentRecommendation;
}

export interface ExperimentReport {
  experiment: ExperimentSummary;
  days_running: number;
  variants: VariantStats[];
  posterior_curve: Array<Record<string, number>>;
  recommendation: ExperimentRecommendation;
  daily_trend: Array<Record<string, number | string>>;
}

export interface DashboardOverview {
  kpis: {
    total_visitors: number;
    total_cta_clicks: number;
    ctr_pct: number;
    total_orders: number;
    conversion_rate_pct: number;
    total_revenue: number;
    rpv: number;
    published_pages: number;
    total_pages: number;
    running_experiments: number;
    recorded_sessions: number;
    saved_snapshots: number;
  };
  experiments: Array<{
    id: string;
    name: string;
    page_slug: string;
    status: string;
    days_running: number;
    total_visitors: number;
    total_orders: number;
    total_revenue: number;
    top_variant_name: string;
    prob_to_beat_control_pct: number;
    relative_lift_pct: number;
    recommendation: string;
    recommendation_headline: string;
  }>;
  daily_series: Array<{
    day: string;
    visitors: number;
    clicks: number;
    orders: number;
    revenue: number;
    cvr_pct: number;
    rpv: number;
  }>;
}

export interface ReplaySession {
  session_id: string;
  page_id: string;
  page_title: string;
  slug: string;
  variant_id: string;
  device: string;
  viewport_w: number;
  viewport_h: number;
  duration_ms: number;
  event_count: number;
  max_scroll_pct: number;
  clicked_cta: boolean;
  created_at: string;
  events?: unknown[];
}

export interface HeatmapData {
  page_id: string;
  page_slug: string;
  page_title: string;
  variant_id: string;
  variants: string[];
  summary: {
    total_clicks: number;
    cta_clicks: number;
    cta_share_pct: number;
    avg_scroll_engagement_pct: number;
    top_element: string;
  };
  points: Array<{
    x_pct: number;
    y_pct: number;
    is_cta: boolean;
    variant_id: string;
    selector: string;
    text: string;
  }>;
  top_elements: Array<{
    selector: string;
    element_text: string;
    event_type: string;
    clicks: number;
    share_pct: number;
  }>;
  scroll_funnel: Array<{
    milestone: string;
    pct_of_visitors: number;
    sessions: number;
  }>;
}

export interface ReferenceSnapshot {
  id: string;
  title: string;
  source_url: string;
  method: string;
  size_bytes: number;
  notes: string;
  created_at: string;
}

export interface SettingsPayload {
  mode: 'demo' | 'live';
  demo_data: boolean;
  env: Record<string, { value: string; is_set: boolean; is_secret: boolean }>;
  integrations: IntegrationStatus[];
}
