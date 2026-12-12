# Open Landing Builder — Free Self-Hosted Landing Page Builder, Split Tests & Heatmaps

Stop paying **$200–$900/mo** for page-builder, split-test, and session-replay tools just to launch advertorials, run split tests, and watch session replays.

**Open Landing Builder** is a free, open-source, obsidian dark-mode (with light-mode toggle) landing page & advertorial builder, Bayesian split-testing engine, `rrweb` session replayer, and click heatmap suite built by the **[AI Commerce Community](https://ai-commerce-community.up.railway.app)**. Run it locally on your own Mac/PC (or self-host on Docker/Railway) for **$0/mo** on a separate subdomain — without ever touching your Shopify theme.

---

## What It Does
- **Visual Drag-and-Drop Builder (Puck):** Build advertorials, listicles ("7 Reasons"), Us-vs-Them comparisons, and Quiz-to-Offer funnels with 12 DTC-ready blocks (Hero, Founder Story, Listicle Item, Before/After, Review Wall, Comparison Chart, 3-Tier Offer Box, FAQ, Guarantee, Sticky CTA, UGC Video Embed, Quiz-to-Offer) and customizable brand accent tokens.
- **Zero-Risk Separate Subdomain Publishing (`/p/:slug`):** Serve fast published pages that link straight to your Shopify product or cart URL with automatic `utm_source`, `utm_medium`, `utm_campaign`, `utm_content`, and `flb_variant` attribution.
- **Traffic Splitting + Bayesian Winner Engine:** Sticky-cookie variant assignment backed by a GO Feature Flag (`flags.goff.yaml`) evaluator — with optional adapters for a GO Feature Flag Relay Proxy (OFREP) or FeatBit — paired with Beta-Binomial Monte Carlo Bayesian stats (probability to beat control, expected loss, 95% credible intervals, RPV, and guardrailed "Call the Winner" / "Ship Winner" controls).
- **Session Replays (`rrweb`) + Click Heatmaps:** Built-in `rrweb` recorder (`maskAllInputs: true`, configurable sample rate) + interactive `rrweb-player` replay viewer, click coordinate heatmap overlay with scroll-depth funnel, plus optional Umami Analytics & Microsoft Clarity adapters.
- **Offline Reference Snapshots (Monolith):** Save reference pages as self-contained single-file HTML snapshots via `monolith` CLI (or built-in Python inliner fallback) to study layout structure offline — with a strict "structure study only, do not republish" safeguard.
- **Instant Demo Mode + CSV Exports Everywhere:** Boots out of the box with a clearly labeled, deterministic **fictional demo dataset** (4 published pages, 3 running 30-day experiments, playable `rrweb` sessions, click heatmaps, and 2 offline swipe snapshots). Reset demo data anytime in **Settings** or via `uv run python -m app.seed`.

---

## Option 1 · 1-Prompt Setup (Claude Code / Antigravity / Cursor) — Fastest

Paste this single sentence into Claude Code, Antigravity, or Cursor:

> *"Clone `https://github.com/utopis/open-landing-builder`, run `./start.sh`, and give me the local URL (`http://localhost:8107`) so I can open Open Landing Builder and launch my first advertorial split test."*

> **Built-in AI Agent Skill:** This repo includes [`SKILL.md`](SKILL.md) and [`CLAUDE.md`](CLAUDE.md) so Claude Code, Antigravity, and Cursor can automatically boot the server, configure keys, publish landing pages, launch Bayesian split tests, and export heatmap/experiment reports via the local REST API.

---

## Option 2 · 1-Command Terminal Setup (Mac / Linux)

```bash
git clone https://github.com/utopis/open-landing-builder.git && cd open-landing-builder && ./start.sh
```

Then open **`http://localhost:8107`** in your browser. It starts immediately in **Demo Mode** with fictional sample data — no API keys or Docker required.

---

## Option 3 · Docker Compose

```bash
git clone https://github.com/utopis/open-landing-builder.git && cd open-landing-builder
docker compose up --build
```

Or run in detached mode via `./start.sh`:

```bash
USE_DOCKER=1 ./start.sh
```

Open **`http://localhost:8107`** in your browser. Persistent SQLite data, recordings, snapshots, and `flags.goff.yaml` are mounted at `./data:/app/data`.

---

## Configuration & Environment Variables

All external integrations are optional. `./start.sh` copies `.env.example` to `.env` automatically on first run, and you can also update masked values from the in-app **Settings** tab.

| Env Variable | Service | Default / Required | Purpose |
|---|---|---|---|
| `PORT` | Server | `8107` (Optional) | HTTP port for FastAPI + built React SPA |
| `PUBLIC_BASE_URL` | Server | `http://localhost:8107` | Base URL used for share links & analytics hostname |
| `DEFAULT_BRAND_NAME` | Brand | `Aurelia Swim & Shine` | Default brand label shown in header & new pages |
| `DEFAULT_STORE_URL` | Shopify | Placeholder URL | Default Shopify destination URL for CTA UTM builder |
| `DATABASE_URL` | SQLite / Postgres | `sqlite:///./data/landing_builder.db` | Local SQLite file by default (swap to Postgres/Neon when scaling) |
| `GOFF_RELAY_URL`, `GOFF_API_KEY` | GO Feature Flag | Optional | Evaluates variants via OpenFeature OFREP relay instead of local `flags.goff.yaml` |
| `FEATBIT_EVAL_URL`, `FEATBIT_ENV_SECRET` | FeatBit | Optional | Evaluates split-test variants via self-hosted FeatBit server |
| `UMAMI_URL`, `UMAMI_WEBSITE_ID` | Umami Analytics | Optional | Injects Umami script on `/p/:slug` and forwards server-side events to `/api/send` |
| `CLARITY_PROJECT_ID` | Microsoft Clarity | Optional | Injects optional Microsoft Clarity heatmap tag on `/p/:slug` |
| `RRWEB_SAMPLE_RATE` | Session Recorder | `1.0` (Optional) | Fraction (`0.0`–`1.0`) of `/p/:slug` sessions recorded (recommend `0.15`–`0.25` in production) |
| `CONSENT_BANNER_ENABLED` | Privacy | `false` (Optional) | Displays an EU/UK session replay consent banner on public `/p/:slug` pages |
| `SHOPIFY_STORE`, `SHOPIFY_ADMIN_TOKEN` | Shopify Admin (Read-Only) | Optional | Pulls orders (`read_orders` scope only) by `utm_campaign` + `utm_content`/`flb_variant` |
| `R2_ENDPOINT`, `R2_BUCKET`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_REGION` | Cloudflare R2 / S3 | Optional | Offloads `rrweb` recordings and snapshots to S3-compatible storage (requires `uv sync --extra full`) |

---

## Honest Limitations

- **Demo data on first boot:** Until you connect live integrations or replace seeded pages, the app boots with a clearly labeled fictional demo brand (*Aurelia Swim & Shine*) so every chart, heatmap, and replay can be inspected immediately.
- **Do not republish reference pages:** Never copy another brand's copy, images, or layout pixel-for-pixel (copyright and ad-platform policy risk). Use Monolith snapshots strictly to study structure offline and build original pages in Puck.
- **Landing page split tests only:** Open Landing Builder split-tests standalone advertorials, listicles, comparisons, and quiz pages on a separate subdomain. In-checkout Shopify price or shipping-threshold testing is outside scope.
- **Privacy & consent:** Heatmaps and `rrweb` replays require visitor consent in the EU/UK (`CONSENT_BANNER_ENABLED=true`). All form inputs are masked via `maskAllInputs: true`.
- **Single-node SQLite default:** Out of the box, storage uses local SQLite (`./data/landing_builder.db`) and local disk. For high-traffic production deployments, sample `rrweb` at 15–25% (`RRWEB_SAMPLE_RATE=0.2`), configure Cloudflare R2/S3, and scale behind a reverse proxy.
- **No built-in multi-user authentication:** Designed for local or private internal operator use; place it behind Cloudflare Access, Tailscale, or reverse-proxy auth if exposing the admin dashboard publicly.

---

## Want to Turn Winning Landing Pages Into 100+ New AI Ads a Week?

Building and split-testing high-converting pages should be free. **Scaling the winning angles with AI** is what we do inside the **[AI Commerce Community](https://ai-commerce-community.up.railway.app)**:
- **Member API workflows** plugging AI creative & landing workflows into Claude, Antigravity, or Cursor
- **AI B-roll & agentic editing pipelines** for rapid creative iteration
- **E-commerce operators** sharing playbooks, prompts, and open-source tools

👉 **[Check out the AI Commerce Community →](https://ai-commerce-community.up.railway.app)**

---

---

## Unlock All 13+ Free E-Commerce Repos & Private AI Agent Skills

This tool is just **1 of 13+ open-source e-commerce SaaS replacements** built by the **[AI Commerce Community](https://ai-commerce-community.up.railway.app)** — covering Creative Analytics, 1st-Party Attribution, Store & Meta Ad Spy, GEO/SEO AI Search, AI Ad Ripper, Creator CRM, Landing Page Builder, MMM Budget Planner, Server-Side Tracking, AI Helpdesk, LTV Cohorts, AI Shopping Agent, and SMS Commerce.

Inside the **[AI Commerce Community](https://ai-commerce-community.up.railway.app)** you get:
- **Every free & member-only e-commerce repo** in one place (with `SKILL.md` agent setups for Claude Code, Antigravity & Cursor)
- **Private agentic ad-creation, AI B-roll, and one-shot creative workflows**
- **50%+ off frontier AI models** and 40+ 8- and 9-figure operators sharing what is working right now

👉 **[Join the AI Commerce Community for all our other repos →](https://ai-commerce-community.up.railway.app)**


## License & Attribution

MIT License — see [LICENSE](LICENSE).

Built with open-source packages, adapters, and patterns from:
- [`puckeditor/puck`](https://github.com/puckeditor/puck) (MIT) — `@puckeditor/core` visual drag-and-drop page editor
- [`rrweb-io/rrweb`](https://github.com/rrweb-io/rrweb) (MIT) — `rrweb` session recorder & `rrweb-player` playback UI
- [`thomaspoignant/go-feature-flag`](https://github.com/thomaspoignant/go-feature-flag) (MIT) — `flags.goff.yaml` format & OpenFeature OFREP relay adapter
- [`featbit/featbit`](https://github.com/featbit/featbit) (MIT) — HTTP evaluation adapter for self-hosted FeatBit flags
- [`umami-software/umami`](https://github.com/umami-software/umami) (MIT) — Analytics script injection & `/api/send` forwarding adapter
- [`microsoft/clarity`](https://github.com/microsoft/clarity) (MIT) — Optional Clarity tag injection & click/scroll heatmap pattern
- [`Y2Z/monolith`](https://github.com/Y2Z/monolith) (0BSD) — CLI invocation for single-file HTML snapshots (with built-in Python inliner fallback)
- [`bakermoran/BayesABTest`](https://github.com/bakermoran/BayesABTest) (MIT) — Beta-Binomial Monte Carlo Bayesian evaluation pattern
