"""Server-side HTML renderer for published Puck JSON landing pages at GET /p/:slug."""

from __future__ import annotations

import html
import json
import re
from typing import Any

from app.adapters.analytics import build_analytics_head_snippets
from app.config import get_settings
from app.utils.utm import build_cta_url

SAFE_CSS_COLOR_RE = re.compile(
    r"^(#[0-9a-fA-F]{3,8}|(rgb|rgba|hsl|hsla)\([0-9.,%\s]+\)|[a-zA-Z]{3,24})$"
)


def _e(val: Any) -> str:
    return html.escape(str(val or ""), quote=True)


def _safe_color(val: Any, fallback: str) -> str:
    raw = str(val or "").strip()
    return raw if SAFE_CSS_COLOR_RE.match(raw) else fallback


def _cta_href(props: dict[str, Any], page: dict[str, Any], variant_id: str) -> str:
    base = props.get("ctaUrl") or page.get("shopify_url") or "https://aurelia-shine.myshopify.com"
    try:
        return build_cta_url(
            base_url=str(base),
            utm_source=str(props.get("utmSource") or "meta"),
            utm_medium=str(props.get("utmMedium") or "paid_social"),
            utm_campaign=str(props.get("utmCampaign") or page.get("utm_campaign") or page.get("slug", "")),
            utm_content=variant_id,
            variant_id=variant_id,
            page_slug=str(page.get("slug", "")),
        )
    except ValueError:
        return "#offer"


def _render_block(block: dict[str, Any], page: dict[str, Any], variant_id: str) -> str:
    btype = block.get("type", "")
    props = block.get("props") or {}

    if btype == "Hero":
        href = _cta_href(props, page, variant_id)
        return f"""
        <section class="flb-section flb-hero" data-block="Hero">
          <div class="flb-container">
            <div class="flb-badge">{_e(props.get("eyebrow", "EDITORIAL SPECIAL REPORT"))}</div>
            <h1 class="flb-h1">{_e(props.get("headline", page.get("title", "")))}</h1>
            <p class="flb-lead">{_e(props.get("subheadline", ""))}</p>
            <div class="flb-proof-row">
              <span class="flb-stars">★★★★★</span>
              <span>{_e(props.get("socialProof", "4.9/5 from 14,200+ verified buyers"))}</span>
            </div>
            <div class="flb-cta-wrap">
              <a class="flb-btn flb-btn-primary" data-flb-cta="hero" href="{_e(href)}">{_e(props.get("ctaLabel", "Claim Your Offer →"))}</a>
              <span class="flb-micro">{_e(props.get("microCopy", "60-Day Waterproof Guarantee · Free Express Shipping"))}</span>
            </div>
          </div>
        </section>
        """

    if btype == "FounderStory":
        return f"""
        <section class="flb-section" data-block="FounderStory">
          <div class="flb-container flb-card flb-founder">
            <div class="flb-founder-head">
              <div class="flb-avatar">{_e((props.get("founderName") or "E")[0])}</div>
              <div>
                <div class="flb-founder-name">{_e(props.get("founderName", "Elena Vance"))}</div>
                <div class="flb-founder-role">{_e(props.get("founderTitle", "Founder & Materials Lead"))}</div>
              </div>
            </div>
            <h2 class="flb-h2">{_e(props.get("heading", "Why We Built This"))}</h2>
            <p class="flb-body">{_e(props.get("story", ""))}</p>
            <blockquote class="flb-quote">“{_e(props.get("pullQuote", ""))}”</blockquote>
          </div>
        </section>
        """

    if btype == "ListicleItem":
        href = _cta_href(props, page, variant_id)
        cta_label = props.get("ctaLabel", "")
        cta_html = (
            f'<a class="flb-inline-link" data-flb-cta="listicle-{_e(props.get("number", "1"))}" href="{_e(href)}">{_e(cta_label)} →</a>'
            if cta_label
            else ""
        )
        return f"""
        <section class="flb-section" data-block="ListicleItem">
          <div class="flb-container flb-listicle">
            <div class="flb-listicle-num">{_e(props.get("number", "01"))}</div>
            <div class="flb-listicle-content">
              <div class="flb-pill-stat">{_e(props.get("statBadge", "Lab Tested"))}</div>
              <h2 class="flb-h2">{_e(props.get("headline", ""))}</h2>
              <p class="flb-body">{_e(props.get("body", ""))}</p>
              {cta_html}
            </div>
          </div>
        </section>
        """

    if btype == "BeforeAfter":
        before_items = "".join(
            f"<li>✕ {_e(line.strip())}</li>"
            for line in str(props.get("beforePoints", "")).splitlines()
            if line.strip()
        )
        after_items = "".join(
            f"<li>✓ {_e(line.strip())}</li>"
            for line in str(props.get("afterPoints", "")).splitlines()
            if line.strip()
        )
        return f"""
        <section class="flb-section" data-block="BeforeAfter">
          <div class="flb-container">
            <div class="flb-center">
              <span class="flb-badge">{_e(props.get("timeframe", "After 30 Days of Daily Wear"))}</span>
              <h2 class="flb-h2">{_e(props.get("heading", "Before vs. After Switching"))}</h2>
            </div>
            <div class="flb-grid-2">
              <div class="flb-card flb-before">
                <h3>{_e(props.get("beforeTitle", "Ordinary Gold-Plated Jewelry"))}</h3>
                <ul>{before_items}</ul>
              </div>
              <div class="flb-card flb-after">
                <h3>{_e(props.get("afterTitle", "Aurelia 18k PVD Waterproof"))}</h3>
                <ul>{after_items}</ul>
              </div>
            </div>
          </div>
        </section>
        """

    if btype == "ReviewWall":
        reviews_raw = props.get("reviews") or []
        if not isinstance(reviews_raw, list):
            reviews_raw = []
        cards = []
        for r in reviews_raw:
            if not isinstance(r, dict):
                continue
            cards.append(
                f"""
                <article class="flb-card flb-review">
                  <div class="flb-stars">★★★★★</div>
                  <h4>{_e(r.get("headline", "Love it"))}</h4>
                  <p class="flb-body">{_e(r.get("quote", ""))}</p>
                  <div class="flb-review-meta"><strong>{_e(r.get("author", "Verified Buyer"))}</strong> · <span>Verified Purchase</span></div>
                </article>
                """
            )
        return f"""
        <section class="flb-section" data-block="ReviewWall">
          <div class="flb-container">
            <h2 class="flb-h2 flb-center">{_e(props.get("heading", "Verified Customer Reviews"))}</h2>
            <div class="flb-grid-3">{"".join(cards)}</div>
          </div>
        </section>
        """

    if btype == "ComparisonChart":
        rows_raw = props.get("rows") or []
        if not isinstance(rows_raw, list):
            rows_raw = []
        trs = []
        for row in rows_raw:
            if not isinstance(row, dict):
                continue
            trs.append(
                f"""
                <tr>
                  <td>{_e(row.get("feature", ""))}</td>
                  <td class="flb-col-us">{_e(row.get("ours", "✓ Yes"))}</td>
                  <td class="flb-col-them">{_e(row.get("theirs", "✕ No"))}</td>
                </tr>
                """
            )
        return f"""
        <section class="flb-section" data-block="ComparisonChart">
          <div class="flb-container">
            <h2 class="flb-h2 flb-center">{_e(props.get("heading", "How We Compare"))}</h2>
            <div class="flb-table-wrap">
              <table class="flb-table">
                <thead>
                  <tr>
                    <th>Feature</th>
                    <th class="flb-col-us">{_e(props.get("ourBrand", page.get("brand_name", "Us")))}</th>
                    <th>{_e(props.get("competitorBrand", "Traditional Brands"))}</th>
                  </tr>
                </thead>
                <tbody>{"".join(trs)}</tbody>
              </table>
            </div>
          </div>
        </section>
        """

    if btype == "OfferBox":
        tiers = props.get("tiers") or []
        if not isinstance(tiers, list):
            tiers = []
        cards = []
        for idx, t in enumerate(tiers):
            if not isinstance(t, dict):
                continue
            is_pop = bool(t.get("popular"))
            tier_props = {**props, "ctaUrl": t.get("ctaUrl") or props.get("ctaUrl") or page.get("shopify_url")}
            href = _cta_href(tier_props, page, variant_id)
            cards.append(
                f"""
                <div class="flb-card flb-tier {'flb-tier-pop' if is_pop else ''}">
                  {'<div class="flb-tier-tag">MOST POPULAR</div>' if is_pop else ''}
                  <h3>{_e(t.get("name", f"Bundle {idx+1}"))}</h3>
                  <div class="flb-price-row">
                    <span class="flb-price">{_e(t.get("price", "$48"))}</span>
                    <span class="flb-compare">{_e(t.get("compareAt", "$78"))}</span>
                  </div>
                  <div class="flb-save">{_e(t.get("savings", "Save 35%"))}</div>
                  <p class="flb-body">{_e(t.get("perks", ""))}</p>
                  <a class="flb-btn {'flb-btn-primary' if is_pop else 'flb-btn-secondary'}" data-flb-cta="offer-tier-{idx+1}" href="{_e(href)}">{_e(t.get("ctaLabel", "Select Bundle →"))}</a>
                </div>
                """
            )
        return f"""
        <section class="flb-section" id="offer" data-block="OfferBox">
          <div class="flb-container">
            <div class="flb-center">
              <span class="flb-badge">{_e(props.get("badge", "LIMITED BUNDLE OFFER"))}</span>
              <h2 class="flb-h2">{_e(props.get("heading", "Choose Your Waterproof Stack"))}</h2>
              <p class="flb-lead">{_e(props.get("subheading", "Bundle & save up to 42% + free lifetime color warranty."))}</p>
            </div>
            <div class="flb-grid-3">{"".join(cards)}</div>
          </div>
        </section>
        """

    if btype == "FAQ":
        items = props.get("items") or []
        if not isinstance(items, list):
            items = []
        blocks = []
        for item in items:
            if not isinstance(item, dict):
                continue
            blocks.append(
                f"""
                <details class="flb-faq-item">
                  <summary>{_e(item.get("question", ""))}</summary>
                  <p class="flb-body">{_e(item.get("answer", ""))}</p>
                </details>
                """
            )
        return f"""
        <section class="flb-section" data-block="FAQ">
          <div class="flb-container">
            <h2 class="flb-h2 flb-center">{_e(props.get("heading", "Frequently Asked Questions"))}</h2>
            <div class="flb-faq-list">{"".join(blocks)}</div>
          </div>
        </section>
        """

    if btype == "Guarantee":
        return f"""
        <section class="flb-section" data-block="Guarantee">
          <div class="flb-container flb-card flb-guarantee">
            <div class="flb-shield">{_e(props.get("days", "60"))}-DAY</div>
            <div>
              <h3 class="flb-h3">{_e(props.get("headline", "Lifetime Waterproof Color Guarantee"))}</h3>
              <p class="flb-body">{_e(props.get("description", ""))}</p>
            </div>
          </div>
        </section>
        """

    if btype == "UGCVideoEmbed":
        return f"""
        <section class="flb-section" data-block="UGCVideoEmbed">
          <div class="flb-container flb-card flb-ugc">
            <div class="flb-ugc-screen">
              <div class="flb-play">▶</div>
              <div class="flb-ugc-caption">“{_e(props.get("hookCaption", "I wore this in the ocean for 14 days straight..."))}”</div>
            </div>
            <div class="flb-ugc-meta">
              <div class="flb-badge">{_e(props.get("creatorHandle", "@maya.lifts"))}</div>
              <h3 class="flb-h3">{_e(props.get("title", "Real 30-Day Shower & Ocean Test"))}</h3>
              <p class="flb-body">{_e(props.get("summary", ""))}</p>
            </div>
          </div>
        </section>
        """

    if btype == "QuizToOffer":
        href = _cta_href(props, page, variant_id)
        options = [o.strip() for o in str(props.get("options", "Daily Minimalist\nBold Layered Stack\nActive Swim & Gym")).splitlines() if o.strip()]
        btns = "".join(
            f'<button type="button" class="flb-quiz-opt" data-quiz-option="{_e(opt)}" onclick="window.__flbSelectQuiz(this)">{_e(opt)}</button>'
            for opt in options
        )
        return f"""
        <section class="flb-section" data-block="QuizToOffer">
          <div class="flb-container flb-card flb-quiz">
            <span class="flb-badge">{_e(props.get("badge", "30-SECOND MATCHER"))}</span>
            <h2 class="flb-h2">{_e(props.get("question", "What is your daily wear style?"))}</h2>
            <div class="flb-quiz-grid">{btns}</div>
            <div id="flb-quiz-result" class="flb-quiz-result" style="display:none;">
              <div class="flb-quiz-match">Recommended Stack: <strong id="flb-quiz-choice"></strong></div>
              <p class="flb-body">{_e(props.get("resultCopy", "Unlocked: 35% off our bestselling 3-piece Waterproof Starter Stack + free ring."))}</p>
              <a class="flb-btn flb-btn-primary" data-flb-cta="quiz-result" href="{_e(href)}">{_e(props.get("ctaLabel", "Unlock My Custom Stack →"))}</a>
            </div>
          </div>
        </section>
        """

    if btype == "StickyCTA":
        href = _cta_href(props, page, variant_id)
        return f"""
        <div class="flb-sticky-bar" data-block="StickyCTA">
          <div class="flb-sticky-inner">
            <div>
              <strong>{_e(props.get("offerText", "Buy 2 Get 1 Free + Lifetime Warranty"))}</strong>
              <span class="flb-sticky-sub">{_e(props.get("urgencyText", "Ships today · 60-day guarantee"))}</span>
            </div>
            <a class="flb-btn flb-btn-primary flb-btn-sm" data-flb-cta="sticky" href="{_e(href)}">{_e(props.get("ctaLabel", "Shop Offer →"))}</a>
          </div>
        </div>
        """

    return ""


def render_public_page_html(
    page: dict[str, Any],
    variant_id: str,
    experiment_id: str | None = None,
    assignment_source: str = "direct",
    preview_mode: bool = False,
) -> str:
    """Render the full HTML document for GET /p/:slug."""
    s = get_settings()
    theme = page.get("theme") or {}
    accent = _safe_color(theme.get("accentColor"), "#d97706")
    bg = _safe_color(theme.get("backgroundColor"), "#faf8f5")
    text_color = _safe_color(theme.get("textColor"), "#18181b")

    # Use variant-specific Puck JSON if defined, else default puck_data
    variants_data = page.get("variants_data") or {}
    puck_data = variants_data.get(variant_id) or page.get("puck_data") or {"content": []}
    content_blocks = puck_data.get("content") if isinstance(puck_data, dict) else []
    if not isinstance(content_blocks, list):
        content_blocks = []

    rendered_blocks = "\n".join(_render_block(b, page, variant_id) for b in content_blocks if isinstance(b, dict))
    analytics_snippets = "" if preview_mode else build_analytics_head_snippets()

    consent_html = ""
    if s.consent_banner_enabled and not preview_mode:
        consent_html = """
        <div id="flb-consent" style="position:fixed;bottom:76px;right:16px;max-width:340px;background:#18181b;color:#f4f4f5;border:1px solid #3f3f46;border-radius:10px;padding:12px 14px;font-size:12px;z-index:9000;box-shadow:0 12px 30px rgba(0,0,0,.35);">
          <div style="margin-bottom:8px;">We use anonymous session replay (inputs masked) & analytics to improve this page.</div>
          <div style="display:flex;gap:8px;">
            <button onclick="localStorage.setItem('flb_consent','1');this.closest('#flb-consent').remove();" style="background:#f59e0b;color:#09090b;border:none;padding:5px 10px;border-radius:6px;font-weight:600;cursor:pointer;">Accept</button>
            <button onclick="localStorage.setItem('flb_consent','0');this.closest('#flb-consent').remove();" style="background:#27272a;color:#e4e4e7;border:none;padding:5px 10px;border-radius:6px;cursor:pointer;">Decline</button>
          </div>
        </div>
        """

    tracker_config = json.dumps(
        {
            "pageId": page["id"],
            "slug": page["slug"],
            "variantId": variant_id,
            "experimentId": experiment_id or "",
            "sampleRate": 0.0 if preview_mode else float(s.rrweb_sample_rate),
            "previewMode": preview_mode,
        }
    )

    tracker_script = (
        ""
        if preview_mode
        else f"""
    <script>window.__FLB_CONFIG = {tracker_config};</script>
    <script defer src="/tracker.js"></script>
    <script>
      (function() {{
        var cfg = window.__FLB_CONFIG || {{}};
        if (cfg.previewMode) return;
        var sid = sessionStorage.getItem('flb_sid') || ('sess_' + Math.random().toString(36).slice(2, 12));
        sessionStorage.setItem('flb_sid', sid);
        function sendEvent(payload) {{
          var body = JSON.stringify(Object.assign({{
            session_id: sid,
            page_id: cfg.pageId,
            slug: cfg.slug,
            variant_id: cfg.variantId,
            viewport_w: window.innerWidth,
            viewport_h: window.innerHeight
          }}, payload));
          if (navigator.sendBeacon) {{
            navigator.sendBeacon('/api/events', new Blob([body], {{type: 'application/json'}}));
          }} else {{
            fetch('/api/events', {{method: 'POST', headers: {{'Content-Type': 'application/json'}}, body: body, keepalive: true}}).catch(function(){{}});
          }}
        }}
        sendEvent({{event_type: 'view'}});
        var milestones = {{25: false, 50: false, 75: false, 100: false}};
        window.addEventListener('scroll', function() {{
          var docH = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
          var pct = Math.min(100, Math.round((window.scrollY / docH) * 100));
          [25, 50, 75, 100].forEach(function(m) {{
            if (pct >= m && !milestones[m]) {{
              milestones[m] = true;
              sendEvent({{event_type: 'scroll_depth', scroll_pct: m}});
            }}
          }});
        }}, {{passive: true}});
        document.addEventListener('click', function(ev) {{
          var target = ev.target && ev.target.closest ? ev.target.closest('a,button,[data-flb-cta],summary') || ev.target : ev.target;
          var docW = Math.max(1, document.documentElement.scrollWidth);
          var docH = Math.max(1, document.documentElement.scrollHeight);
          var xPct = Math.round(((ev.pageX || ev.clientX) / docW) * 1000) / 10;
          var yPct = Math.round(((ev.pageY || ev.clientY) / docH) * 1000) / 10;
          var isCta = !!(target && target.getAttribute && target.getAttribute('data-flb-cta'));
          sendEvent({{
            event_type: isCta ? 'cta_click' : 'click',
            x_pct: xPct,
            y_pct: yPct,
            x_px: Math.round(ev.pageX || ev.clientX || 0),
            y_px: Math.round(ev.pageY || ev.clientY || 0),
            element_selector: (target && target.tagName ? target.tagName.toLowerCase() : 'el') + (isCta ? '[data-flb-cta="' + target.getAttribute('data-flb-cta') + '"]' : ''),
            element_text: (target && target.innerText ? target.innerText.trim().slice(0, 60) : ''),
            target_url: (target && target.href ? target.href : '')
          }});
        }});
      }})();
    </script>
    """
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{_e(page.get("title", "Landing Page"))} · {_e(page.get("brand_name", ""))}</title>
  <meta name="flb-variant" content="{_e(variant_id)}" />
  <meta name="flb-assignment" content="{_e(assignment_source)}" />
  {analytics_snippets}
  <style>
    :root {{
      --accent: {_e(accent)};
      --bg: {_e(bg)};
      --text: {_e(text_color)};
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      padding: 0 0 92px 0;
      background: var(--bg);
      color: var(--text);
      font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      line-height: 1.6;
      -webkit-font-smoothing: antialiased;
    }}
    .flb-topbar {{
      background: #111114;
      color: #f4f4f5;
      font-size: 12px;
      padding: 8px 16px;
      text-align: center;
      letter-spacing: 0.03em;
    }}
    .flb-nav {{
      border-bottom: 1px solid rgba(24,24,27,0.08);
      padding: 14px 20px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      max-width: 960px;
      margin: 0 auto;
    }}
    .flb-brand {{ font-weight: 800; letter-spacing: 0.06em; text-transform: uppercase; font-size: 14px; }}
    .flb-var-pill {{ font-size: 11px; background: rgba(217,119,6,0.12); color: var(--accent); padding: 3px 9px; border-radius: 999px; font-weight: 600; }}
    .flb-section {{ padding: 40px 20px; }}
    .flb-container {{ max-width: 820px; margin: 0 auto; }}
    .flb-hero {{ text-align: center; padding-top: 52px; padding-bottom: 44px; }}
    .flb-badge {{ display: inline-block; font-size: 11px; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; color: var(--accent); background: rgba(217,119,6,0.12); padding: 5px 12px; border-radius: 999px; margin-bottom: 14px; }}
    .flb-h1 {{ font-size: clamp(30px, 5vw, 46px); line-height: 1.12; margin: 0 0 16px; font-weight: 800; letter-spacing: -0.02em; }}
    .flb-h2 {{ font-size: clamp(22px, 3.2vw, 30px); line-height: 1.22; margin: 0 0 14px; font-weight: 700; }}
    .flb-h3 {{ font-size: 19px; margin: 0 0 8px; font-weight: 700; }}
    .flb-lead {{ font-size: 18px; color: #52525b; max-width: 660px; margin: 0 auto 22px; }}
    .flb-body {{ font-size: 16px; color: #3f3f46; margin: 0 0 14px; }}
    .flb-proof-row {{ display: inline-flex; gap: 8px; align-items: center; font-size: 14px; color: #3f3f46; margin-bottom: 24px; }}
    .flb-stars {{ color: #f59e0b; letter-spacing: 2px; }}
    .flb-cta-wrap {{ display: flex; flex-direction: column; align-items: center; gap: 10px; }}
    .flb-btn {{ display: inline-block; text-decoration: none; font-weight: 700; padding: 15px 28px; border-radius: 10px; font-size: 16px; transition: transform .12s ease, opacity .12s ease; cursor: pointer; }}
    .flb-btn:hover {{ transform: translateY(-1px); opacity: .94; }}
    .flb-btn-primary {{ background: var(--accent); color: #fff; box-shadow: 0 8px 24px rgba(217,119,6,0.28); }}
    .flb-btn-secondary {{ background: #18181b; color: #fff; }}
    .flb-btn-sm {{ padding: 10px 18px; font-size: 14px; }}
    .flb-micro {{ font-size: 13px; color: #71717a; }}
    .flb-card {{ background: #ffffff; border: 1px solid #e4e4e7; border-radius: 14px; padding: 26px; box-shadow: 0 2px 12px rgba(0,0,0,0.03); }}
    .flb-founder-head {{ display: flex; align-items: center; gap: 14px; margin-bottom: 16px; }}
    .flb-avatar {{ width: 46px; height: 46px; border-radius: 999px; background: var(--accent); color: #fff; display: flex; align-items: center; justify-content: center; font-weight: 800; font-size: 18px; }}
    .flb-founder-name {{ font-weight: 700; }}
    .flb-founder-role {{ font-size: 13px; color: #71717a; }}
    .flb-quote {{ margin: 16px 0 0; padding: 14px 18px; border-left: 3px solid var(--accent); background: #fffbeb; font-style: italic; color: #27272a; border-radius: 0 8px 8px 0; }}
    .flb-listicle {{ display: grid; grid-template-columns: 64px 1fr; gap: 20px; align-items: start; background: #fff; border: 1px solid #e4e4e7; border-radius: 14px; padding: 24px; }}
    .flb-listicle-num {{ font-size: 32px; font-weight: 800; color: var(--accent); line-height: 1; }}
    .flb-pill-stat {{ display: inline-block; font-size: 11px; font-weight: 700; background: #f4f4f5; color: #27272a; padding: 3px 10px; border-radius: 999px; margin-bottom: 8px; }}
    .flb-inline-link {{ color: var(--accent); font-weight: 700; text-decoration: none; }}
    .flb-center {{ text-align: center; }}
    .flb-grid-2 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 18px; margin-top: 20px; }}
    .flb-grid-3 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; margin-top: 20px; }}
    .flb-before {{ border-color: #fecaca; background: #fef2f2; }}
    .flb-after {{ border-color: #bbf7d0; background: #f0fdf4; }}
    .flb-before ul, .flb-after ul {{ list-style: none; padding: 0; margin: 12px 0 0; display: grid; gap: 8px; font-size: 14px; }}
    .flb-review h4 {{ margin: 8px 0; font-size: 15px; }}
    .flb-review-meta {{ font-size: 12px; color: #71717a; margin-top: 10px; }}
    .flb-table-wrap {{ overflow-x: auto; background: #fff; border: 1px solid #e4e4e7; border-radius: 14px; }}
    .flb-table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
    .flb-table th, .flb-table td {{ padding: 14px 16px; border-bottom: 1px solid #f4f4f5; text-align: left; }}
    .flb-col-us {{ background: rgba(217,119,6,0.06); font-weight: 700; color: #92400e; }}
    .flb-tier {{ position: relative; text-align: center; display: flex; flex-direction: column; justify-content: space-between; }}
    .flb-tier-pop {{ border: 2px solid var(--accent); }}
    .flb-tier-tag {{ position: absolute; top: -12px; left: 50%; transform: translateX(-50%); background: var(--accent); color: #fff; font-size: 10px; font-weight: 800; padding: 3px 10px; border-radius: 999px; }}
    .flb-price-row {{ display: flex; align-items: baseline; justify-content: center; gap: 8px; margin: 10px 0 4px; }}
    .flb-price {{ font-size: 32px; font-weight: 800; }}
    .flb-compare {{ text-decoration: line-through; color: #a1a1aa; font-size: 16px; }}
    .flb-save {{ font-size: 12px; font-weight: 700; color: #15803d; margin-bottom: 10px; }}
    .flb-faq-list {{ display: grid; gap: 10px; margin-top: 18px; }}
    .flb-faq-item {{ background: #fff; border: 1px solid #e4e4e7; border-radius: 10px; padding: 14px 18px; }}
    .flb-faq-item summary {{ font-weight: 700; cursor: pointer; }}
    .flb-guarantee {{ display: flex; gap: 20px; align-items: center; background: #18181b; color: #f4f4f5; border-color: #27272a; }}
    .flb-guarantee .flb-body {{ color: #a1a1aa; margin-bottom: 0; }}
    .flb-shield {{ min-width: 78px; height: 78px; border-radius: 14px; background: var(--accent); color: #fff; display: flex; align-items: center; justify-content: center; font-weight: 800; font-size: 16px; text-align: center; }}
    .flb-ugc {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 20px; align-items: center; }}
    .flb-ugc-screen {{ background: linear-gradient(135deg, #18181b, #27272a); color: #fff; border-radius: 12px; padding: 36px 20px; text-align: center; min-height: 200px; display: flex; flex-direction: column; justify-content: center; align-items: center; gap: 14px; }}
    .flb-play {{ width: 52px; height: 52px; border-radius: 999px; background: var(--accent); display: flex; align-items: center; justify-content: center; font-size: 20px; }}
    .flb-quiz-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 12px; margin: 18px 0; }}
    .flb-quiz-opt {{ border: 1px solid #d4d4d8; background: #fafafa; padding: 14px; border-radius: 10px; font-weight: 600; cursor: pointer; }}
    .flb-quiz-opt.active {{ border-color: var(--accent); background: #fffbeb; color: #92400e; }}
    .flb-quiz-result {{ margin-top: 16px; padding-top: 16px; border-top: 1px solid #e4e4e7; }}
    .flb-sticky-bar {{ position: fixed; bottom: 0; left: 0; right: 0; background: #111114; color: #fff; border-top: 1px solid #27272a; padding: 12px 20px; z-index: 8000; }}
    .flb-sticky-inner {{ max-width: 860px; margin: 0 auto; display: flex; align-items: center; justify-content: space-between; gap: 12px; }}
    .flb-sticky-sub {{ display: block; font-size: 12px; color: #a1a1aa; }}
    @media (max-width: 600px) {{
      .flb-listicle {{ grid-template-columns: 1fr; }}
      .flb-guarantee {{ flex-direction: column; text-align: center; }}
    }}
  </style>
</head>
<body>
  <div class="flb-topbar">FREE EXPRESS SHIPPING ON BUNDLES · LIFETIME WATERPROOF WARRANTY</div>
  <header class="flb-nav">
    <span class="flb-brand">{_e(page.get("brand_name", "Aurelia Swim & Shine"))}</span>
    <span class="flb-var-pill">Variant: {_e(variant_id)}</span>
  </header>
  <main>
    {rendered_blocks}
  </main>
  {consent_html}
  <script>
    window.__flbSelectQuiz = function(btn) {{
      var label = btn.getAttribute('data-quiz-option') || '';
      document.querySelectorAll('.flb-quiz-opt').forEach(function(b) {{ b.classList.remove('active'); }});
      btn.classList.add('active');
      var res = document.getElementById('flb-quiz-result');
      var choice = document.getElementById('flb-quiz-choice');
      if (choice) choice.textContent = label + ' Recommended Bundle';
      if (res) res.style.display = 'block';
    }};
  </script>
  {tracker_script}
</body>
</html>
"""
