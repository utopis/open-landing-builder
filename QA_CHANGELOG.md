# QA Changelog — Open Landing Builder

Adversarial QA bug-hunt, hole-patching, UI polish, and standalone repo readiness pass for **`open-landing-builder`** (`https://github.com/utopis/open-landing-builder`).

---

## 1. Backend Bugs & Validation Holes Fixed

1. **Unhandled 500 `IntegrityError` on duplicate page slug (`PUT /api/pages/{page_id}`)**
   - **Hole:** Updating a page's `slug` to one already owned by another page raised an uncaught `sqlite3.IntegrityError` (HTTP 500).
   - **Fix:** Added explicit slug-ownership check in `app/main.py` (`api_update_page`) returning HTTP `409 Conflict`, plus strict slug regex/normalization validation (`^[a-z0-9][a-z0-9-]{1,119}$`) in `app/models.py` (`PageCreate`, `PageUpdate`) so invalid slugs (`../evil`, blank strings, spaces/slashes) return `422`.

2. **Unhandled 500s & missing validation on experiments (`POST /api/experiments`, `PUT /api/experiments/{exp_id}`)**
   - **Hole:** Duplicate `flag_key`, duplicate `variant_id`, fewer than 2 variants, zero total traffic weight, arbitrary `status` values, and negative `min_visitors` / `min_days` caused unhandled `sqlite3.IntegrityError` (HTTP 500) or invalid experiments. Also `POST`/`PUT` returned shapes missing `days_running`, `variants_stats`, and `recommendation`.
   - **Fix:** Added `db.get_experiment_by_flag_key()` with `409 Conflict` on duplicate `flag_key`, Pydantic validators requiring >=2 unique variants with positive total weight, constrained `status` to `Literal["running", "paused", "completed"]`, added `ge` bounds on `ExperimentUpdate`, and aligned `POST`/`PUT` response payloads with `GET /api/experiments`.

3. **Shopify UTM sync wiped out daily `visitors` and `cta_clicks` AND crashed with 500 on API errors (`POST /api/experiments/sync-shopify`)**
   - **Hole:** Calling `db.upsert_daily_metric(..., increment=False)` overwrote existing `visitors` and `cta_clicks` with `0` whenever syncing orders/revenue. Uncaught `httpx.HTTPError` in `app/adapters/shopify.py` returned HTTP 500 on invalid credentials/network failures.
   - **Fix:** Added `preserve_traffic=True` mode to `db.upsert_daily_metric()` in `app/db.py` so Shopify sync updates only `orders` and `revenue` without wiping traffic metrics. Caught `httpx.HTTPStatusError`/`httpx.HTTPError` cleanly in `app/adapters/shopify.py` and surfaced upstream failures as `502` with actionable detail in `app/main.py`.

4. **Settings update could corrupt `.env` and crash the server with 500 (`PUT /api/settings`)**
   - **Hole:** Passing invalid values like `RRWEB_SAMPLE_RATE=abc`, `RRWEB_SAMPLE_RATE=2.5`, `CONSENT_BANNER_ENABLED=maybe`, or invalid URLs wrote directly to `.env` and `os.environ` before calling `get_settings(reload=True)`, throwing a Pydantic `ValidationError` (500) and breaking subsequent requests.
   - **Fix:** Added `_validate_env_updates()` in `app/config.py` validating `RRWEB_SAMPLE_RATE` (`0.0`–`1.0`), `CONSENT_BANNER_ENABLED`, `DATABASE_URL` scheme, and `http(s)://` URL fields before touching `.env` or `os.environ`, returning `400 Bad Request` on invalid input.

5. **Malformed `rrweb` timestamps & unsafe `session_id` crashed with 500 (`POST /api/rrweb`)**
   - **Hole:** Non-integer or `null` event timestamps raised `ValueError`/`TypeError` in `app/adapters/storage.py` (`append_rrweb_events`), and all-punctuation `session_id` values (`"!!!"`) wrote to `.json`.
   - **Fix:** Added `_safe_timestamp()` parsing in `app/adapters/storage.py`, non-empty sanitized ID guards in `recording_path()`/`snapshot_path()`, and strict `SAFE_SESSION_RE` + viewport/scroll bounds on `RrwebBatchIn` in `app/models.py`.

6. **Unvalidated event payloads & missing 404 on heatmap CSV export (`POST /api/events`, `GET /api/heatmap/export.csv`)**
   - **Hole:** `EventIn` accepted arbitrary `event_type` strings and out-of-range coordinates (`x_pct: 150`). `GET /api/heatmap/export.csv?page_id=nonexistent` returned `200` empty CSV instead of `404` and interpolated raw `page_id` into `Content-Disposition`.
   - **Fix:** Constrained `EventIn.event_type` to `Literal["view", "scroll_depth", "cta_click", "click"]`, bounded percentage/pixel fields, verified page existence (`404`) and sanitized export filename in `api_heatmap_export_csv`.

7. **XSS, CSS injection, and malformed-block crashes in public renderer (`app/renderer.py`, `app/adapters/analytics.py`, `app/utils/utm.py`)**
   - **Hole:** `QuizToOffer` interpolated option text into inline JS `onclick="window.__flbSelectQuiz(this, '...')"`, breaking on single quotes (`'`). Theme colors (`accentColor`, `backgroundColor`, `textColor`) were interpolated into `<style>` without CSS validation. Non-dict elements in `reviews`/`rows`/`tiers`/`items` caused `AttributeError` (500). `build_cta_url` and `PageCreate`/`UtmBuildRequest` did not reject `javascript:`/`data:` URLs. Analytics head snippets did not escape env values.
   - **Fix:** Replaced inline JS string interpolation with `data-quiz-option` attribute, added strict `SAFE_CSS_COLOR_RE` sanitization, guarded array/dict block iteration, rejected forbidden URL schemes (`javascript:`, `data:`, `vbscript:`, `file:`) across `models.py` and `utm.py`, and properly escaped Umami/Clarity head snippets.

8. **SSRF redirect check & path safety (`app/adapters/monolith.py`, `app/main.py`)**
   - **Hole:** `monolith.py` checked `_validate_public_url()` before `client.get(..., follow_redirects=True)` but did not re-validate final redirected URLs or inlined CSS/image URLs. `spa_fallback` did not explicitly verify resolved paths stayed inside `web/dist`.
   - **Fix:** Re-validated `str(resp.url)` after redirects plus subresource URLs before fetching, added `snapshot_path(snap_id)` fallback if stored path moved, and added `.resolve().is_relative_to(dist_root)` check in `spa_fallback`.

9. **Bayesian recommendation wording edge case (`app/stats/bayesian.py`)**
   - **Hole:** If `sample_ok`, `days_ok`, and `prob_ok` passed while `loss_ok` failed, `missing` was empty and produced `"Not ready to call: ."`.
   - **Fix:** Added explicit `expected_loss` threshold reason when `prob_ok and not loss_ok`.

---

## 2. Frontend Bugs, Missing Flows & UI Polish Fixed

1. **Broken mobile / 375px responsive layout (`web/src/App.tsx`)**
   - **Hole:** Fixed `w-60` (240px) sidebar stayed permanently expanded on 375px screens, squishing all main content into 135px.
   - **Fix:** Converted sidebar to desktop-only (`hidden lg:flex`) with a slide-over mobile drawer triggered from the header (backdrop click, close button, Escape key, and auto-close on navigation), plus responsive spacing (`p-4 sm:p-6`).

2. **Pydantic 422 errors rendered as `[object Object]` (`web/src/api.ts`)**
   - **Hole:** `String(body.detail)` turned FastAPI validation arrays into `"[object Object]"`, and `flagsYaml()` ignored non-OK HTTP responses.
   - **Fix:** Added `formatErrorDetail()` to format FastAPI validation arrays cleanly, checked `res.ok` in `flagsYaml()`, added `api.deleteReplay()`, and upgraded `downloadCsv()` to fetch + validate HTTP status + trigger blob download cleanly.

3. **Missing loading, error, and empty states across all 8 views**
   - **DashboardView:** Added loading skeleton, error banner with Retry, and empty states for the 30-day chart and experiments table.
   - **PagesView:** Added loading/error states, empty states (0 pages vs filter mismatch), fixed draft "Live" link (draft pages now open `/p/:slug?variant=control` labeled `Preview` instead of 404), fixed light-mode styling on Create modal, added client-side slug validation, and surfaced UTM builder errors.
   - **EditorView:** Fixed `useEffect` bug where changing `initialPageId` did not switch pages and `selectedId` re-fetched `listPages()`; added loading/error/empty states, instant theme color save, and a `+ Variant` button to duplicate variants directly from the toolbar.
   - **ExperimentsView:** Added loading/error/empty states, `try/catch` + inline error display for Create/Shopify sync/YAML modal, Copy button in `flags.goff.yaml` modal, light-mode modal styling, and working **Pause / Resume**, **Ship Winner (100% traffic / Complete)**, and **Delete** controls wired to `PUT`/`DELETE /api/experiments/{id}`.
   - **ReplaysView:** Added loading/error/empty states, wired **Delete** button to `DELETE /api/replays/{session_id}`, fixed 375px player width overflow (`Math.max(260, host.clientWidth - 16)`), and properly called `$destroy()` on `rrwebPlayer` cleanup.
   - **HeatmapView:** Added loading/error/empty states (0 pages, 0 tracked clicks with direct `/p/:slug` link, empty top elements list) and responsive height on mobile.
   - **SnapshotsView:** Added loading/error/empty states and fixed stale closure bug when deleting the currently selected snapshot.
   - **SettingsView:** Added loading/error states, `try/catch` error banners on Save & Reset Demo, refreshed form inputs from masked response after Save so newly saved secrets immediately mask, and fixed light-mode text contrast.

4. **Obsidian Dark Mode + Light Mode Polish (`web/index.html`, `web/src/App.tsx`, views)**
   - Added pre-paint theme initialization script in `web/index.html` reading `localStorage.getItem('flb_theme')` to prevent dark/light flash on reload, refined light-mode contrast across badges/cards/modals, and verified toggle persistence in `localStorage`.

---

## 3. Standalone Repo, `start.sh`, Docker & Documentation Updates

- Renamed all remaining references from `free-landing-builder` / `Free Landing Builder` / `utopis/ai-commerce-community` / `free-tools/` to **`Open Landing Builder`** / **`open-landing-builder`** / **`https://github.com/utopis/open-landing-builder`** across `pyproject.toml`, `web/package.json`, `web/index.html`, `app/`, `web/src/`, `.env.example`, `start.sh`, and `README.md`.
- Updated `start.sh` to copy `.env.example` -> `.env`, **fail fast with a clear error message if port `8107` (or configured `PORT`) is already in use**, run `uv sync`, build `web/dist` if missing, and launch `uvicorn` on port `8107`.
- Updated `docker-compose.yml` to use `required: false` on `.env` so `docker compose up` works from a fresh clone without manual `.env` creation.
- Added `[dependency-groups] dev` in `pyproject.toml` so `uv sync && uv run pytest -q` works out of the box.
- Rewrote `README.md` matching the `open-ad-spy` standalone template (1-Prompt Setup, 1-Command Terminal Setup, Docker Compose, env table, honest limitations, AI Commerce Community CTA, and accurate MIT/0BSD upstream attribution).

---

## 4. Verification & Exact Final Test Results

### Automated Backend Tests (`uv run pytest -q`)
```text
...........                                                              [100%]
11 passed, 2 warnings in 2.38s
```

### Frontend Typecheck, Production Build & rrweb Tracker Bundle (`cd web && npm install --no-audit --no-fund && npm run build`)
```text
> open-landing-builder-web@1.0.0 build
> tsc --noEmit && vite build && node scripts/build-tracker.mjs

vite v6.4.6 building for production...
✓ 2181 modules transformed.
dist/index.html                              1.14 kB │ gzip:   0.59 kB
dist/assets/index-CGTrzIgk.css             135.45 kB │ gzip:  22.49 kB
dist/assets/index-Bd92kNwc.js            1,606.42 kB │ gzip: 457.21 kB
✓ built in 5.18s
Built dist/tracker.js (real rrweb recorder bundle)
```

### Live Server & Port-Conflict Verification (`./start.sh` + `curl` against `http://127.0.0.1:8107`)
- `./start.sh` created `.env` from `.env.example`, synced dependencies, and booted FastAPI + SPA cleanly on port `8107`.
- Re-running `./start.sh` while port `8107` was busy exited non-zero with:
  `❌ Port 8107 is already in use. Stop the process using port 8107 or set a different PORT in .env, then re-run ./start.sh.`
- Live `curl` suite exercised all routes (SPA `/`, `/tracker.js`, `/p/:slug`, `/api/health`, `/api/dashboard/overview`, Pages CRUD + publish/unpublish + CSV, Experiments CRUD + stats + YAML + Shopify sync + CSV, rrweb ingest + Replays list/get/delete + CSV, Events ingest + Heatmap + CSV, Snapshots list/html/SSRF block + CSV, UTM builder, Settings get/put/reset-demo, plus bad-input 4xx assertions): **all checks passed (`ALL_LIVE_API_CHECKS_PASSED`) with zero 5xx responses**.
- Stopped server and confirmed port `8107` is free (`port 8107 in use: False`).
