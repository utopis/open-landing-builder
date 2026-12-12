---
name: open-landing-builder
description: Operate Open Landing Builder locally via its FastAPI REST API to create and publish DTC advertorial/listicle/comparison/quiz landing pages, run GO Feature Flag Bayesian A/B split tests, inspect rrweb session replays and click heatmaps, capture offline Monolith snapshots, and build UTM links.
---

# Open Landing Builder — Agent Operator Skill

Use this skill to boot, configure, and operate **Open Landing Builder** (`http://localhost:8107`) directly through its local REST API.

## 1. Boot & Health Check

```bash
./start.sh
```

- Default URL: `http://localhost:8107` (override via `PORT` in `.env`)
- Health check:

```bash
curl -s http://localhost:8107/api/health | python3 -m json.tool
```

Expect `"status": "ok"` and integration status entries for `goff`, `featbit`, `umami`, `clarity`, `shopify`, `monolith`, and `r2`.

---

## 2. Live REST API Reference

All endpoints are served at `http://localhost:8107`.

### Health & Dashboard
- `GET /api/health` — app health, mode, integration readiness
- `GET /api/dashboard/overview` — summary KPIs, active experiments, top pages, and recent activity

### Landing Pages & Public Renderer
- `GET /api/pages/templates` — list starter templates (`advertorial`, `listicle`, `comparison`, `quiz`)
- `GET /api/pages` — list all landing pages
- `GET /api/pages/{page_id}` — full page config including `puck_data`, `variants_data`, and `theme`
- `POST /api/pages` — create a landing page (returns `201`)
  ```bash
  curl -s -X POST http://localhost:8107/api/pages \
    -H "Content-Type: application/json" \
    -d '{"slug":"7-reasons-electrolytes","title":"7 Reasons Runners Switch to Clean Electrolytes","template_type":"listicle","brand_name":"Kora Hydration","shopify_url":"https://kora-hydration.myshopify.com/products/starter-kit","utm_campaign":"q4_listicle_test","status":"draft"}'
  ```
- `PUT /api/pages/{page_id}` — update page metadata, `puck_data`, `variants_data`, or `theme`
- `POST /api/pages/{page_id}/publish` — publish page live at `/p/{slug}`
- `POST /api/pages/{page_id}/unpublish` — revert page to draft
- `DELETE /api/pages/{page_id}` — delete a page
- `GET /api/pages/export.csv` — export all pages as CSV
- `GET /p/{slug}` — public rendered landing page (evaluates sticky-cookie split-test variant, injects UTM links & `/tracker.js`)
- `GET /tracker.js` — bundled `rrweb` session recorder + click/scroll tracker

### Split-Test Experiments & Bayesian Stats
- `GET /api/experiments` — list all experiments with live variant metrics
- `GET /api/experiments/{exp_id}/stats` — Beta-Binomial Monte Carlo Bayesian evaluation (probability to beat control, expected loss, 95% credible intervals, RPV, guardrail checks)
- `POST /api/experiments` — create a split test with ≥2 variants (returns `201`)
  ```bash
  curl -s -X POST http://localhost:8107/api/experiments \
    -H "Content-Type: application/json" \
    -d '{"name":"Hero Headline Angle Test","page_id":"page_1","flag_key":"hero-headline-test","hypothesis":"Founder story hook increases CTA CTR by 15%","min_visitors":1000,"min_days":14,"variants":[{"variant_id":"control","name":"Control Headline","weight":50,"is_control":true},{"variant_id":"variant_b","name":"Founder Story Hook","weight":50,"is_control":false}]}'
  ```
- `PUT /api/experiments/{exp_id}` — update experiment status (`running`, `paused`, `completed`), traffic weights, or guardrails
- `DELETE /api/experiments/{exp_id}` — delete an experiment
- `GET /api/experiments/flags.yaml` — download generated GO Feature Flag `flags.goff.yaml`
- `GET /api/experiments/export.csv` — export experiments & stats as CSV
- `POST /api/experiments/sync-shopify` — pull read-only Shopify orders (`read_orders`) attributed via `utm_campaign` + `utm_content`/`flb_variant`

### Session Replays (`rrweb`) & Click Heatmaps
- `POST /api/rrweb` — ingest `rrweb` session event batch
- `GET /api/replays` — list recorded sessions
- `GET /api/replays/{session_id}` — fetch full `rrweb` event stream for playback
- `DELETE /api/replays/{session_id}` — delete a session recording
- `GET /api/replays/export.csv` — export replay index as CSV
- `POST /api/events` — ingest page `view`, `scroll_depth`, `cta_click`, or `click` coordinates
- `GET /api/heatmap` — fetch aggregated click coordinates & scroll-depth funnel (filterable by `page_id` / `variant_id`)
- `GET /api/heatmap/export.csv` — export heatmap click points as CSV

### Offline Reference Snapshots (Monolith) & UTM Builder
- `GET /api/snapshots` — list offline reference snapshots
- `POST /api/snapshots` — capture a single-file offline HTML snapshot for structure study (returns `201`)
  ```bash
  curl -s -X POST http://localhost:8107/api/snapshots \
    -H "Content-Type: application/json" \
    -d '{"url":"https://example.com/advertorial","title":"Reference Advertorial Structure","notes":"Study above-the-fold layout only"}'
  ```
- `GET /api/snapshots/{snap_id}/html` — view captured offline HTML snapshot
- `DELETE /api/snapshots/{snap_id}` — delete snapshot
- `GET /api/snapshots/export.csv` — export snapshot metadata as CSV
- `POST /api/utm/build` — generate a standardized Shopify CTA URL with UTM & `flb_variant` tags
  ```bash
  curl -s -X POST http://localhost:8107/api/utm/build \
    -H "Content-Type: application/json" \
    -d '{"base_url":"https://yourstore.myshopify.com/products/hero-sku","utm_source":"meta","utm_medium":"paid_social","utm_campaign":"q4_prospecting","utm_content":"variant_b","variant_id":"variant_b","page_slug":"7-reasons-electrolytes"}'
  ```

### Settings & Demo Reset
- `GET /api/settings` — read masked `.env` values and integration statuses
- `PUT /api/settings` — persist validated `.env` updates (`{"values": {...}}`)
  ```bash
  curl -s -X PUT http://localhost:8107/api/settings \
    -H "Content-Type: application/json" \
    -d '{"values":{"DEFAULT_BRAND_NAME":"Kora Hydration","DEFAULT_STORE_URL":"https://kora-hydration.myshopify.com","RRWEB_SAMPLE_RATE":"0.25","CONSENT_BANNER_ENABLED":"true"}}'
  ```
- `POST /api/settings/reset-demo` — reset the fictional demo dataset

---

## 3. Environment Variables & Connecting Live Accounts

Edit `.env` or call `PUT /api/settings`:

| Variable | Default | What It Unlocks & How to Connect |
|---|---|---|
| `PORT` / `PUBLIC_BASE_URL` | `8107` / `http://localhost:8107` | Server port & canonical base URL for share links |
| `DEFAULT_BRAND_NAME` / `DEFAULT_STORE_URL` | Demo brand / placeholder URL | Brand label and default Shopify destination for new pages |
| `DATABASE_URL` | `sqlite:///./data/landing_builder.db` | Local SQLite DB (swap to Postgres/Neon with `uv sync --extra full`) |
| `GOFF_RELAY_URL` / `GOFF_API_KEY` | *(empty)* | Evaluate variants via GO Feature Flag OFREP Relay Proxy instead of local `flags.goff.yaml` |
| `FEATBIT_EVAL_URL` / `FEATBIT_ENV_SECRET` | *(empty)* | Optional FeatBit split-test flag server |
| `UMAMI_URL` / `UMAMI_WEBSITE_ID` | *(empty)* | Inject Umami script on `/p/{slug}` & forward events to `/api/send` |
| `CLARITY_PROJECT_ID` | *(empty)* | Inject Microsoft Clarity tag on `/p/{slug}` (free project at `clarity.microsoft.com`) |
| `RRWEB_SAMPLE_RATE` | `1.0` | Fraction (`0.0`–`1.0`) of sessions recorded (`0.15`–`0.25` recommended in production) |
| `CONSENT_BANNER_ENABLED` | `false` | Enable EU/UK session-replay consent banner on `/p/{slug}` |
| `SHOPIFY_STORE` / `SHOPIFY_ADMIN_TOKEN` | *(empty)* | Read-only Shopify order attribution (`read_orders` scope ONLY — Shopify Admin → Develop apps → copy `shpat_` token) |
| `R2_ENDPOINT` / `R2_BUCKET` / `R2_ACCESS_KEY_ID` / `R2_SECRET_ACCESS_KEY` / `R2_REGION` | *(empty)* | Offload `rrweb` recordings & snapshots to Cloudflare R2 / S3 (requires `uv sync --extra full`) |

---

## 4. Operator Workflows for AI Agents

1. **Spin Up & Publish a New Advertorial or Listicle:** Fetch starter structures from `GET /api/pages/templates`, create a brand-tailored page via `POST /api/pages`, publish it with `POST /api/pages/{page_id}/publish`, and verify the live HTML at `GET /p/{slug}`.
2. **Launch a 50/50 Bayesian Split Test:** Create an experiment via `POST /api/experiments` pointing to the published `page_id`, verify the generated `GET /api/experiments/flags.yaml`, and generate ad-ready UTM links via `POST /api/utm/build`.
3. **Evaluate Winner & Ship Winning Variant:** Poll `GET /api/experiments/{exp_id}/stats` to inspect `prob_beat_control`, `expected_loss`, and guardrail status (`min_visitors`, `min_days`), then call `PUT /api/experiments/{exp_id}` to shift traffic to 100% on the winner or mark `status: "completed"`.
4. **Sync Live Shopify Revenue Attribution:** Configure read-only `SHOPIFY_STORE` + `SHOPIFY_ADMIN_TOKEN` via `PUT /api/settings`, then run `POST /api/experiments/sync-shopify` to update Revenue per Visitor (RPV) per variant.
5. **Audit Drop-Offs with Heatmaps & Replays:** Pull `GET /api/heatmap` and `GET /api/replays`, identify where visitors stop scrolling or miss the CTA, and export CSV reports (`/api/heatmap/export.csv`, `/api/experiments/export.csv`).

---

## 5. Troubleshooting

- **Port 8107 already in use:** Stop the existing process (`lsof -i :8107`) or set `PORT=8117` in `.env` and re-run `./start.sh`.
- **Missing `uv` or `node`:**
  - `uv`: `curl -LsSf https://astral.sh/uv/install.sh | sh`
  - `node`: Install Node.js 20+ from `https://nodejs.org`
- **Missing `web/dist/tracker.js`:** Run `cd web && npm install && npm run build` (which runs `scripts/build-tracker.mjs`).
- **Reset local database / demo data:** Call `POST /api/settings/reset-demo` or delete `data/landing_builder.db` and run `uv run python -m app.seed`.
