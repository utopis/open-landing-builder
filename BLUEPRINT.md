## 8. Free Landing Page / Advertorial Builder + Split Testing + Heatmaps

**Replaces:** Replo, Shogun, Intelligems/Shoplift (page tests), Hotjar · **Savings:** $200–$900/mo · **Difficulty:** 2+ Weeks · **Hosting:** $5–20/mo

### What it replaces & why it's worth building
Media buyers want to spin up advertorials and listicles fast, split-test them, and watch sessions — on a separate subdomain, so the Shopify theme is never touched. Links go straight to the Shopify product/cart, so there's no risk to the store.

### Verified repos to wire together
| Repo | Stars | Last push | License | Role in this tool |
|---|---|---|---|---|
| [Y2Z/monolith](https://github.com/Y2Z/monolith) | ★15,657 | 2026-12-10 | Free for business (`0BSD`) | Saves any reference page as one self-contained HTML file (for studying layout offline / swipe archive). |
| [puckeditor/puck](https://github.com/puckeditor/puck) | ★13,852 | 2026-12-11 | Free for business (`MIT`) | Visual drag-and-drop React page editor — rebuild advertorial/listicle templates as editable blocks. |
| [featbit/featbit](https://github.com/featbit/featbit) | ★2,009 | 2026-12-12 | Free for business (`MIT`) | Self-hosted feature flags / experiments for splitting traffic between page variants. |
| [thomaspoignant/go-feature-flag](https://github.com/thomaspoignant/go-feature-flag) | ★2,164 | 2026-12-11 | Free for business (`MIT`) | Lighter alternative to FeatBit (flags defined in a file/bucket). |
| [rrweb-io/rrweb](https://github.com/rrweb-io/rrweb) | ★20,546 | 2026-12-11 | Free for business (`MIT`) | Session recording + replay on the landing pages. |
| [microsoft/clarity](https://github.com/microsoft/clarity) | ★2,811 | 2026-12-08 | Free for business (`MIT`) | Open-source library behind Clarity-style heatmaps/aggregated click insights (or use the free hosted Clarity tag). |
| [umami-software/umami](https://github.com/umami-software/umami) | ★40,744 | 2026-12-12 | Free for business (`MIT`) | Privacy-friendly page analytics for visits, clicks and conversions per variant. |
| [bakermoran/BayesABTest](https://github.com/bakermoran/BayesABTest) | ★21 | 2026-11-19 | Free for business (`MIT`) | Bayesian A/B test math for calling winners. |

### Architecture & data flow
1. Research: monolith snapshot of a winning competitor advertorial → stored in R2 for reference (not republished).
2. Build: Puck editor with a block library (Hero, Founder story, Listicle item, Before/After, Review wall, Offer box, Sticky CTA) → JSON page stored in Postgres → rendered by a Next.js/Astro site on Cloudflare Pages at `go.brand.com/slug`.
3. Split: edge middleware asks FeatBit (or go-feature-flag) which variant a visitor gets, sets a sticky cookie, renders variant JSON.
4. Track: Umami events (`view`, `cta_click`), rrweb recording, Clarity heatmap; CTA links carry `utm_content=variant` into Shopify so purchases attribute back via Blueprint 4.
5. Analyze: nightly job joins Umami clicks + Shopify orders by UTM → BayesABTest → probability-to-beat-control on the dashboard.

### Glue code the build agent needs to write
- Puck block components (8–12) with brand theme tokens; `POST /api/pages` save/publish.
- Edge middleware `assignVariant(req)` with sticky cookie + FeatBit SDK.
- rrweb recorder script with input masking; `POST /api/rrweb` batch ingest to R2; replay viewer page.
- CTA link builder appending `utm_source/medium/campaign/content` + variant ID.
- `cron/ab-results` — pull Shopify orders by UTM (read-only Admin API), compute Bayesian results.
- Page templates: Advertorial, Listicle ("7 reasons"), Comparison chart, Quiz-to-offer.

### Hosting & ongoing cost
- Cloudflare Pages + Workers: free tier covers most traffic.
- FeatBit or go-feature-flag + Postgres on Railway ≈ $5–15/mo.
- rrweb recordings in R2: pennies per GB; sample 10–20% of sessions.

### Honest gotchas & hard limits
- Do not republish a competitor's copy, images or design pixel-for-pixel — copyright and Meta ad policy risk. Use monolith only to study structure.
- Heatmaps and replays need a cookie/consent banner in the EU/UK; mask all form inputs.
- This tests landing pages only. Price tests on the Shopify checkout itself are where paid tools like Intelligems still win.
- Separate subdomain means a separate page-speed budget — keep pages light or the ad CPM benefit disappears.

---

