"""Deterministic demo dataset seeder for Open Landing Builder.

Brand: Aurelia Swim & Shine — an 8-figure DTC waterproof 18k PVD gold jewelry brand.
Run via CLI to reset demo data at any time:
    uv run python -m app.seed
"""

from __future__ import annotations

import copy
import random
from datetime import datetime, timedelta, timezone
from typing import Any

import numpy as np

from app import db
from app.adapters.flags import sync_flags_yaml
from app.adapters.storage import append_rrweb_events, write_snapshot_html
from app.templates import get_page_templates


def _build_demo_rrweb_events(
    base_ts_ms: int,
    headline: str,
    brand: str,
    variant_id: str,
    clicked_cta: bool,
    rng: random.Random,
) -> list[dict[str, Any]]:
    """Build a valid, playable rrweb v2 event stream with real DOM snapshot + mouse/scroll/click playback."""
    # rrweb v2 event types: 4 = Meta, 2 = FullSnapshot, 3 = IncrementalSnapshot
    # IncrementalSnapshot sources: 1 = MouseMove, 2 = MouseInteraction (Click=2), 3 = Scroll
    events: list[dict[str, Any]] = [
        {
            "type": 4,
            "data": {
                "href": f"https://go.aureliashine.com/p/{variant_id}",
                "width": 1024,
                "height": 680,
            },
            "timestamp": base_ts_ms,
        },
        {
            "type": 2,
            "data": {
                "node": {
                    "type": 0,
                    "id": 1,
                    "childNodes": [
                        {"type": 1, "name": "html", "publicId": "", "systemId": "", "id": 2},
                        {
                            "type": 2,
                            "tagName": "html",
                            "attributes": {"lang": "en"},
                            "id": 3,
                            "childNodes": [
                                {
                                    "type": 2,
                                    "tagName": "head",
                                    "attributes": {},
                                    "id": 4,
                                    "childNodes": [
                                        {
                                            "type": 2,
                                            "tagName": "style",
                                            "attributes": {},
                                            "id": 5,
                                            "childNodes": [
                                                {
                                                    "type": 3,
                                                    "id": 6,
                                                    "isStyle": True,
                                                    "textContent": (
                                                        "body{margin:0;font-family:Inter,system-ui,sans-serif;background:#faf8f5;color:#18181b;}"
                                                        ".bar{background:#111114;color:#fbbf24;text-align:center;padding:8px;font-size:12px;font-weight:700;}"
                                                        ".wrap{max-width:760px;margin:0 auto;padding:36px 24px;}"
                                                        ".tag{display:inline-block;background:#fef3c7;color:#b45309;padding:4px 12px;border-radius:99px;font-size:11px;font-weight:700;margin-bottom:14px;}"
                                                        "h1{font-size:34px;line-height:1.15;margin:0 0 14px;}"
                                                        "p{color:#52525b;font-size:16px;line-height:1.6;}"
                                                        ".cta{display:inline-block;margin:18px 0 28px;background:#d97706;color:#fff;padding:15px 28px;border-radius:10px;font-weight:700;font-size:16px;}"
                                                        ".card{background:#fff;border:1px solid #e4e4e7;border-radius:14px;padding:22px;margin-bottom:18px;}"
                                                        ".grid{display:grid;grid-template-columns:1fr 1fr 1fr;gap:14px;margin-top:20px;}"
                                                        ".tier{background:#fff;border:1px solid #e4e4e7;border-radius:12px;padding:18px;text-align:center;}"
                                                        ".tier.pop{border:2px solid #d97706;}"
                                                        ".price{font-size:26px;font-weight:800;margin:8px 0;}"
                                                        ".input{width:100%;padding:10px;border:1px solid #d4d4d8;border-radius:8px;margin-top:10px;}"
                                                    ),
                                                }
                                            ],
                                        }
                                    ],
                                },
                                {
                                    "type": 2,
                                    "tagName": "body",
                                    "attributes": {},
                                    "id": 7,
                                    "childNodes": [
                                        {
                                            "type": 2,
                                            "tagName": "div",
                                            "attributes": {"class": "bar"},
                                            "id": 8,
                                            "childNodes": [
                                                {
                                                    "type": 3,
                                                    "id": 9,
                                                    "textContent": f"{brand.upper()} · VARIANT: {variant_id} · FREE EXPRESS SHIPPING",
                                                }
                                            ],
                                        },
                                        {
                                            "type": 2,
                                            "tagName": "div",
                                            "attributes": {"class": "wrap"},
                                            "id": 10,
                                            "childNodes": [
                                                {
                                                    "type": 2,
                                                    "tagName": "span",
                                                    "attributes": {"class": "tag"},
                                                    "id": 11,
                                                    "childNodes": [{"type": 3, "id": 12, "textContent": "VERIFIED WATERPROOF 18K PVD"}],
                                                },
                                                {
                                                    "type": 2,
                                                    "tagName": "h1",
                                                    "attributes": {},
                                                    "id": 13,
                                                    "childNodes": [{"type": 3, "id": 14, "textContent": headline}],
                                                },
                                                {
                                                    "type": 2,
                                                    "tagName": "p",
                                                    "attributes": {},
                                                    "id": 15,
                                                    "childNodes": [
                                                        {
                                                            "type": 3,
                                                            "id": 16,
                                                            "textContent": "Shower, swim, and work out daily without tarnish or green skin. Backed by our 60-day swim test & lifetime color warranty.",
                                                        }
                                                    ],
                                                },
                                                {
                                                    "type": 2,
                                                    "tagName": "div",
                                                    "attributes": {"class": "cta"},
                                                    "id": 17,
                                                    "childNodes": [{"type": 3, "id": 18, "textContent": "Claim 3-Piece Waterproof Stack (42% Off) →"}],
                                                },
                                                {
                                                    "type": 2,
                                                    "tagName": "div",
                                                    "attributes": {"class": "card"},
                                                    "id": 19,
                                                    "childNodes": [
                                                        {
                                                            "type": 2,
                                                            "tagName": "h3",
                                                            "attributes": {},
                                                            "id": 20,
                                                            "childNodes": [{"type": 3, "id": 21, "textContent": "01 · Vacuum PVD Bonding Over 316L Steel"}],
                                                        },
                                                        {
                                                            "type": 2,
                                                            "tagName": "p",
                                                            "attributes": {},
                                                            "id": 22,
                                                            "childNodes": [
                                                                {
                                                                    "type": 3,
                                                                    "id": 23,
                                                                    "textContent": "Traditional flash-plated brass fades in 2 weeks. Vacuum PVD fuses real 18k gold onto hypoallergenic surgical stainless steel.",
                                                                }
                                                            ],
                                                        },
                                                    ],
                                                },
                                                {
                                                    "type": 2,
                                                    "tagName": "div",
                                                    "attributes": {"class": "grid"},
                                                    "id": 24,
                                                    "childNodes": [
                                                        {
                                                            "type": 2,
                                                            "tagName": "div",
                                                            "attributes": {"class": "tier"},
                                                            "id": 25,
                                                            "childNodes": [
                                                                {"type": 3, "id": 26, "textContent": "1 Piece Starter — $48"},
                                                            ],
                                                        },
                                                        {
                                                            "type": 2,
                                                            "tagName": "div",
                                                            "attributes": {"class": "tier pop"},
                                                            "id": 27,
                                                            "childNodes": [
                                                                {"type": 3, "id": 28, "textContent": "MOST POPULAR: 3-Piece Stack — $108 (Save 42%)"},
                                                            ],
                                                        },
                                                        {
                                                            "type": 2,
                                                            "tagName": "div",
                                                            "attributes": {"class": "tier"},
                                                            "id": 29,
                                                            "childNodes": [
                                                                {"type": 3, "id": 30, "textContent": "5-Piece Vault — $159"},
                                                            ],
                                                        },
                                                    ],
                                                },
                                                {
                                                    "type": 2,
                                                    "tagName": "div",
                                                    "attributes": {"class": "card", "style": "margin-top:20px;"},
                                                    "id": 31,
                                                    "childNodes": [
                                                        {"type": 3, "id": 32, "textContent": "VIP Restock Alert (input masked by rrweb maskAllInputs: true):"},
                                                        {
                                                            "type": 2,
                                                            "tagName": "input",
                                                            "attributes": {
                                                                "class": "input",
                                                                "type": "text",
                                                                "value": "••••••••••••••••••",
                                                            },
                                                            "id": 33,
                                                            "childNodes": [],
                                                        },
                                                    ],
                                                },
                                            ],
                                        },
                                    ],
                                },
                            ],
                        },
                    ],
                },
                "initialOffset": {"top": 0, "left": 0},
            },
            "timestamp": base_ts_ms + 80,
        },
    ]

    # Add smooth realistic pointer path, scroll depth, and optional CTA click
    t = base_ts_ms + 500
    waypoints = [
        (320, 180),
        (460, 230),
        (510, 310),
        (420, 410),
        (520, 495),
        (510, 560),
    ]
    for idx, (wx, wy) in enumerate(waypoints):
        positions = []
        for step in range(4):
            dx = wx + step * 14 + rng.randint(-6, 6)
            dy = wy + step * 8 + rng.randint(-4, 4)
            positions.append({"x": dx, "y": dy, "id": 10, "timeOffset": -150 + step * 50})
        events.append(
            {
                "type": 3,
                "data": {"source": 1, "positions": positions},
                "timestamp": t,
            }
        )
        t += 1200 + rng.randint(200, 700)
        if idx in (1, 3):
            events.append(
                {
                    "type": 3,
                    "data": {"source": 3, "id": 1, "x": 0, "y": 140 * (idx + 1)},
                    "timestamp": t,
                }
            )
            t += 900

    if clicked_cta:
        # Click on Most Popular tier / CTA button
        events.append(
            {
                "type": 3,
                "data": {"source": 2, "type": 2, "id": 27, "x": 512, "y": 540},
                "timestamp": t + 400,
            }
        )
    else:
        # Click on FAQ / card hover before exit
        events.append(
            {
                "type": 3,
                "data": {"source": 2, "type": 2, "id": 19, "x": 420, "y": 410},
                "timestamp": t + 400,
            }
        )

    return events


def _demo_snapshot_html(title: str, brand_alias: str, layout_notes: str, blocks: list[tuple[str, str]]) -> str:
    sections = "\n".join(
        f"""
        <section style="background:#fff;border:1px solid #e4e4e7;border-radius:12px;padding:24px;margin-bottom:18px;">
          <div style="font-size:11px;text-transform:uppercase;letter-spacing:.08em;color:#d97706;font-weight:700;margin-bottom:6px;">{section_type}</div>
          <p style="margin:0;color:#27272a;font-size:15px;line-height:1.6;">{desc}</p>
        </section>
        """
        for section_type, desc in blocks
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>{title}</title>
</head>
<body style="margin:0;font-family:Inter,system-ui,sans-serif;background:#f4f4f5;color:#18181b;">
  <div style="position:sticky;top:0;background:#18181b;color:#fbbf24;border-bottom:1px solid #3f3f46;padding:10px 18px;font-size:12px;display:flex;justify-content:space-between;">
    <span><strong>REFERENCE SNAPSHOT — STRUCTURE STUDY ONLY:</strong> Fictional swipe-file layout. Never republish competitor copy, images, or designs.</span>
    <span style="color:#a1a1aa;">Archived offline (self-contained HTML)</span>
  </div>
  <main style="max-width:780px;margin:28px auto;padding:0 18px 40px;">
    <div style="background:#111114;color:#f4f4f5;border-radius:14px;padding:28px;margin-bottom:20px;">
      <div style="font-size:12px;color:#fbbf24;font-weight:700;margin-bottom:8px;">FICTIONAL REFERENCE · {brand_alias}</div>
      <h1 style="margin:0 0 10px;font-size:28px;line-height:1.2;">{title}</h1>
      <p style="margin:0;color:#a1a1aa;font-size:14px;">{layout_notes}</p>
    </div>
    {sections}
  </main>
</body>
</html>
"""


def seed_demo_data(force: bool = False) -> dict[str, Any]:
    """Seed deterministic 8-figure DTC waterproof jewelry demo dataset."""
    db.init_db()
    if not force and db.count_rows("pages") > 0:
        return {"seeded": False, "reason": "Database already populated"}

    db.reset_all_tables()
    rng = random.Random(42)
    np_rng = np.random.default_rng(42)
    now = datetime.now(timezone.utc).replace(microsecond=0)

    templates = {t["id"]: t for t in get_page_templates()}

    # ── 1. Four published landing pages with variant Puck JSONs ─────────
    listicle_puck = copy.deepcopy(templates["listicle"]["puck_data"])
    listicle_variant = copy.deepcopy(listicle_puck)
    listicle_variant["content"][0]["props"]["eyebrow"] = "FOUNDER LAB CHALLENGE · 2026"
    listicle_variant["content"][0]["props"]["headline"] = (
        "I Wore This $48 Waterproof Gold Chain in the Ocean for 30 Days — Here Are 7 Reasons I Tossed My $250 Necklaces"
    )
    listicle_variant["content"][0]["props"]["ctaLabel"] = "Try the 30-Day Swim Stack (42% Off) →"

    advertorial_puck = copy.deepcopy(templates["advertorial"]["puck_data"])
    advertorial_variant = copy.deepcopy(advertorial_puck)
    advertorial_variant["content"][0]["props"]["headline"] = (
        "The $108 Waterproof 3-Piece Stack Replacing $600 Demi-Fine Jewelry Collections"
    )
    advertorial_variant["content"][0]["props"]["ctaLabel"] = "Unlock the 3-Piece Stack + Free Ring →"

    comparison_puck = copy.deepcopy(templates["comparison"]["puck_data"])
    comparison_variant = copy.deepcopy(comparison_puck)
    comparison_variant["content"][0]["props"]["headline"] = (
        "Why Pay $240 for Tarnishing Gold Vermeil When 18k PVD Starts at $48?"
    )

    quiz_puck = copy.deepcopy(templates["quiz"]["puck_data"])

    pages_spec = [
        {
            "id": "pg_listicle_waterproof",
            "slug": "7-reasons-waterproof-gold",
            "title": "7 Reasons 48,000+ Women Switched to Waterproof 18k PVD Gold",
            "template_type": "listicle",
            "brand_name": "Aurelia Swim & Shine",
            "shopify_url": "https://aurelia-shine.myshopify.com/collections/waterproof-stacks",
            "utm_campaign": "q4_listicle_waterproof",
            "status": "published",
            "theme": templates["listicle"]["theme"],
            "puck_data": listicle_puck,
            "variants_data": {
                "control": listicle_puck,
                "founder-hook": listicle_variant,
            },
            "created_at": (now - timedelta(days=34)).isoformat(),
            "updated_at": (now - timedelta(days=1)).isoformat(),
        },
        {
            "id": "pg_advertorial_secret",
            "slug": "dermatologist-jewelry-secret",
            "title": "Why Your $200 Gold Necklace Turns Green in 3 Weeks (And The $48 Fix)",
            "template_type": "advertorial",
            "brand_name": "Aurelia Swim & Shine",
            "shopify_url": "https://aurelia-shine.myshopify.com/products/solstice-herringbone",
            "utm_campaign": "q4_advertorial_green_skin",
            "status": "published",
            "theme": templates["advertorial"]["theme"],
            "puck_data": advertorial_puck,
            "variants_data": {
                "control": advertorial_puck,
                "bundle-hero": advertorial_variant,
            },
            "created_at": (now - timedelta(days=26)).isoformat(),
            "updated_at": (now - timedelta(hours=14)).isoformat(),
        },
        {
            "id": "pg_comparison_gold",
            "slug": "aurelia-vs-traditional-gold",
            "title": "Aurelia 18k PVD vs. Traditional Demi-Fine Gold Vermeil",
            "template_type": "comparison",
            "brand_name": "Aurelia Swim & Shine",
            "shopify_url": "https://aurelia-shine.myshopify.com/collections/waterproof-stacks",
            "utm_campaign": "q4_retargeting_comparison",
            "status": "published",
            "theme": templates["comparison"]["theme"],
            "puck_data": comparison_puck,
            "variants_data": {
                "control": comparison_puck,
                "price-anchor": comparison_variant,
            },
            "created_at": (now - timedelta(days=32)).isoformat(),
            "updated_at": (now - timedelta(days=2)).isoformat(),
        },
        {
            "id": "pg_quiz_stack",
            "slug": "find-your-signature-stack",
            "title": "30-Second Stack Finder: Match Your Waterproof Daily Stack",
            "template_type": "quiz",
            "brand_name": "Aurelia Swim & Shine",
            "shopify_url": "https://aurelia-shine.myshopify.com/collections/waterproof-stacks",
            "utm_campaign": "q4_quiz_stack_matcher",
            "status": "published",
            "theme": templates["quiz"]["theme"],
            "puck_data": quiz_puck,
            "variants_data": {"control": quiz_puck},
            "created_at": (now - timedelta(days=18)).isoformat(),
            "updated_at": (now - timedelta(hours=5)).isoformat(),
        },
    ]

    for p in pages_spec:
        db.create_page(p)

    # ── 2. Three running experiments with 30 days of realistic metrics ──
    # Exp 1: Clear Winner (30 days, strong lift +31% CVR, P(beat) > 99.9%)
    # Exp 2: Inconclusive (30 days logged, tight lift ~3.42% vs 3.55%, P(beat) ~71%)
    # Exp 3: Clear Loser (30 days, variant drops CVR by -20%, P(beat) < 0.5%)
    experiments_spec = [
        {
            "id": "exp_listicle_hook",
            "name": "Listicle Hero: Editorial Report vs. First-Person Founder Swim Hook",
            "page_id": "pg_listicle_waterproof",
            "flag_key": "lp-7-reasons-hero-hook",
            "hypothesis": "Leading with a first-person 30-day ocean challenge hook increases scroll-to-offer CTR and bundle conversion rate on cold Meta prospecting traffic.",
            "status": "running",
            "min_visitors": 1500,
            "min_days": 14,
            "started_at": (now - timedelta(days=30)).isoformat(),
            "variants": [
                {
                    "variant_id": "control",
                    "name": "Control · Editorial Report Hero",
                    "weight": 50.0,
                    "is_control": True,
                    "description": "Original '7 Reasons 48,000+ Women...' headline",
                    "daily_vis": 610,
                    "ctr": 0.215,
                    "cvr": 0.0312,
                    "aov": 91.50,
                },
                {
                    "variant_id": "founder-hook",
                    "name": "Variant B · First-Person 30-Day Swim Hook",
                    "weight": 50.0,
                    "is_control": False,
                    "description": "First-person ocean test headline + 'Try the 30-Day Swim Stack' CTA",
                    "daily_vis": 615,
                    "ctr": 0.268,
                    "cvr": 0.0410,
                    "aov": 96.40,
                },
            ],
        },
        {
            "id": "exp_advertorial_bundle",
            "name": "Advertorial Above-the-Fold: Story Lead vs. Direct Bundle Value Hero",
            "page_id": "pg_advertorial_secret",
            "flag_key": "lp-advertorial-bundle-hero",
            "hypothesis": "Revealing the $108 3-piece bundle value above the fold lifts RPV without hurting editorial reading depth.",
            "status": "running",
            "min_visitors": 1500,
            "min_days": 14,
            "started_at": (now - timedelta(days=30)).isoformat(),
            "variants": [
                {
                    "variant_id": "control",
                    "name": "Control · Editorial Mystery Lead",
                    "weight": 50.0,
                    "is_control": True,
                    "description": "Classic 'Why Your $200 Gold Necklace Turns Green' curiosity headline",
                    "daily_vis": 240,
                    "ctr": 0.192,
                    "cvr": 0.0344,
                    "aov": 94.00,
                },
                {
                    "variant_id": "bundle-hero",
                    "name": "Variant B · Direct $108 Bundle Hero",
                    "weight": 50.0,
                    "is_control": False,
                    "description": "Explicit $108 3-piece stack savings headline above the fold",
                    "daily_vis": 238,
                    "ctr": 0.204,
                    "cvr": 0.0358,
                    "aov": 95.80,
                },
            ],
        },
        {
            "id": "exp_comparison_anchor",
            "name": "Comparison Retargeting: Value Breakdown vs. Aggressive Price Anchor",
            "page_id": "pg_comparison_gold",
            "flag_key": "lp-comparison-price-anchor",
            "hypothesis": "Leading immediately with '$240 vs $48' price anchoring outperforms the neutral 2026 Buyer's Guide headline on BOF retargeting.",
            "status": "running",
            "min_visitors": 1200,
            "min_days": 14,
            "started_at": (now - timedelta(days=30)).isoformat(),
            "variants": [
                {
                    "variant_id": "control",
                    "name": "Control · 2026 Buyer's Guide Breakdown",
                    "weight": 50.0,
                    "is_control": True,
                    "description": "Objective side-by-side durability + value matrix",
                    "daily_vis": 410,
                    "ctr": 0.245,
                    "cvr": 0.0372,
                    "aov": 98.20,
                },
                {
                    "variant_id": "price-anchor",
                    "name": "Variant B · Aggressive $240 vs $48 Headline",
                    "weight": 50.0,
                    "is_control": False,
                    "description": "Discount-heavy price comparison headline (feels lower luxury)",
                    "daily_vis": 408,
                    "ctr": 0.208,
                    "cvr": 0.0294,
                    "aov": 86.90,
                },
            ],
        },
    ]

    for spec in experiments_spec:
        db.create_experiment(
            {
                "id": spec["id"],
                "name": spec["name"],
                "page_id": spec["page_id"],
                "flag_key": spec["flag_key"],
                "hypothesis": spec["hypothesis"],
                "status": spec["status"],
                "min_visitors": spec["min_visitors"],
                "min_days": spec["min_days"],
                "started_at": spec["started_at"],
                "variants": [
                    {
                        "variant_id": v["variant_id"],
                        "name": v["name"],
                        "weight": v["weight"],
                        "is_control": v["is_control"],
                        "description": v["description"],
                    }
                    for v in spec["variants"]
                ],
            }
        )

        # Generate 30 days of realistic daily performance (with weekend bump & smooth variance)
        for day_offset in range(29, -1, -1):
            day_dt = now - timedelta(days=day_offset)
            day_str = day_dt.strftime("%Y-%m-%d")
            weekend_mult = 1.14 if day_dt.weekday() >= 5 else 1.0
            trend_mult = 1.0 + ((30 - day_offset) / 30.0) * 0.08
            for v in spec["variants"]:
                vis = max(60, int(np_rng.poisson(v["daily_vis"] * weekend_mult * trend_mult)))
                clicks = int(np_rng.binomial(vis, min(0.95, max(0.02, v["ctr"]))))
                orders = int(np_rng.binomial(vis, min(0.5, max(0.002, v["cvr"]))))
                aov_noise = float(np_rng.normal(v["aov"], 4.5))
                revenue = round(max(0.0, orders * max(48.0, aov_noise)), 2)
                db.upsert_daily_metric(
                    exp_id=spec["id"],
                    variant_id=v["variant_id"],
                    day=day_str,
                    visitors=vis,
                    cta_clicks=clicks,
                    orders=orders,
                    revenue=revenue,
                )

    # Write GO Feature Flag flags.goff.yaml
    sync_flags_yaml(db.list_experiments())

    # ── 3. Sample rrweb Session Recordings (playable in rrweb-player) ───
    replay_specs = [
        ("sess_aur_001", "pg_listicle_waterproof", "7-reasons-waterproof-gold", "founder-hook", "desktop", 1280, 800, 92.0, True, "I Wore This $48 Waterproof Gold Chain in the Ocean for 30 Days"),
        ("sess_aur_002", "pg_listicle_waterproof", "7-reasons-waterproof-gold", "control", "mobile", 390, 844, 76.0, True, "7 Reasons 48,000+ Women Ditched Tarnished Jewelry"),
        ("sess_aur_003", "pg_advertorial_secret", "dermatologist-jewelry-secret", "bundle-hero", "desktop", 1440, 900, 88.0, True, "The $108 Waterproof 3-Piece Stack Replacing $600 Collections"),
        ("sess_aur_004", "pg_advertorial_secret", "dermatologist-jewelry-secret", "control", "mobile", 390, 844, 54.0, False, "Why Your $200 Gold Necklace Turns Green in 3 Weeks"),
        ("sess_aur_005", "pg_comparison_gold", "aurelia-vs-traditional-gold", "control", "desktop", 1366, 768, 96.0, True, "Aurelia 18k PVD vs. Traditional Demi-Fine Gold Vermeil"),
        ("sess_aur_006", "pg_quiz_stack", "find-your-signature-stack", "control", "mobile", 414, 896, 84.0, True, "Find Your Everyday Waterproof Gold Stack in 30 Seconds"),
    ]
    for idx, (sid, pid, slug, vid, dev, vw, vh, scroll_pct, clicked, hl) in enumerate(replay_specs):
        created_dt = now - timedelta(hours=3 * (idx + 1) + rng.randint(0, 2))
        base_ms = int(created_dt.timestamp() * 1000)
        evts = _build_demo_rrweb_events(base_ms, hl, "Aurelia Swim & Shine", vid, clicked, rng)
        path, count, dur_ms = append_rrweb_events(sid, evts)
        db.upsert_rrweb_session(
            {
                "session_id": sid,
                "page_id": pid,
                "slug": slug,
                "variant_id": vid,
                "device": dev,
                "viewport_w": vw,
                "viewport_h": vh,
                "duration_ms": max(dur_ms, 14_500 + idx * 3200),
                "event_count": count,
                "max_scroll_pct": scroll_pct,
                "clicked_cta": clicked,
                "storage_path": str(path),
                "created_at": created_dt.isoformat(),
            }
        )

    # ── 4. Click Heatmap & Scroll Depth Events ──────────────────────────
    # Realistic hotspots across Hero CTA, Listicle inline links, Offer Box (3-piece popular tier),
    # FAQ accordions, and Sticky CTA bar.
    hotspots = [
        # (x_mean, y_mean, x_sd, y_sd, event_type, selector, text, weight)
        (50.0, 14.5, 6.5, 2.2, "cta_click", 'a[data-flb-cta="hero"]', "Build Your Waterproof Stack (Save 35%) →", 28),
        (50.0, 58.0, 5.0, 3.0, "cta_click", 'a[data-flb-cta="offer-tier-2"]', "Claim Most Popular Stack ($108) →", 32),
        (24.0, 58.5, 4.5, 2.5, "cta_click", 'a[data-flb-cta="offer-tier-1"]', "Shop Single Piece ($48) →", 9),
        (76.0, 58.5, 4.5, 2.5, "cta_click", 'a[data-flb-cta="offer-tier-3"]', "Shop Full Vault ($159) →", 11),
        (78.0, 95.5, 6.0, 1.4, "cta_click", 'a[data-flb-cta="sticky"]', "Claim Stack Offer →", 18),
        (36.0, 29.0, 7.0, 2.5, "click", 'a[data-flb-cta="listicle-01"]', "See the 30-day saltwater lab test →", 10),
        (48.0, 44.0, 8.0, 2.5, "click", "div.flb-ugc-screen", "Play 30-Day Ocean Test UGC", 14),
        (46.0, 79.0, 10.0, 2.0, "click", "summary.flb-faq-chlorine", "Can I wear this in chlorine & saltwater?", 12),
        (46.0, 83.5, 10.0, 2.0, "click", "summary.flb-faq-color", "Does the color match solid 14k/18k gold?", 9),
        (50.0, 36.0, 12.0, 3.0, "click", "button.flb-quiz-opt", "Clean Minimalist Stack", 8),
    ]

    page_variant_pairs = [
        ("pg_listicle_waterproof", "7-reasons-waterproof-gold", "control", 180),
        ("pg_listicle_waterproof", "7-reasons-waterproof-gold", "founder-hook", 230),
        ("pg_advertorial_secret", "dermatologist-jewelry-secret", "control", 130),
        ("pg_advertorial_secret", "dermatologist-jewelry-secret", "bundle-hero", 145),
        ("pg_comparison_gold", "aurelia-vs-traditional-gold", "control", 140),
        ("pg_comparison_gold", "aurelia-vs-traditional-gold", "price-anchor", 110),
        ("pg_quiz_stack", "find-your-signature-stack", "control", 120),
    ]

    weights = [h[7] for h in hotspots]
    for pid, slug, vid, n_clicks in page_variant_pairs:
        # Insert scroll depth distribution events (for scroll funnel chart)
        for s_idx in range(40):
            sid = f"sv_{pid}_{vid}_{s_idx}"
            ev_ts = (now - timedelta(hours=rng.randint(1, 240))).isoformat()
            db.insert_event(
                {
                    "session_id": sid,
                    "page_id": pid,
                    "slug": slug,
                    "variant_id": vid,
                    "event_type": "view",
                    "created_at": ev_ts,
                }
            )
            max_depth = rng.choices([25, 50, 75, 100], weights=[14, 24, 34, 28])[0]
            for m in (25, 50, 75, 100):
                if m <= max_depth:
                    db.insert_event(
                        {
                            "session_id": sid,
                            "page_id": pid,
                            "slug": slug,
                            "variant_id": vid,
                            "event_type": "scroll_depth",
                            "scroll_pct": float(m),
                            "created_at": ev_ts,
                        }
                    )

        # Insert realistic click coordinates
        for c_idx in range(n_clicks):
            xm, ym, xs, ys, etype, sel, txt, _ = rng.choices(hotspots, weights=weights, k=1)[0]
            # Subtle variant shift on hero vs bundle clicks
            y_shift = -1.2 if vid in ("founder-hook", "bundle-hero") and ym < 20 else 0.0
            xp = round(min(96.0, max(4.0, float(np_rng.normal(xm, xs)))), 1)
            yp = round(min(98.0, max(2.0, float(np_rng.normal(ym + y_shift, ys)))), 1)
            db.insert_event(
                {
                    "session_id": f"clk_{pid}_{vid}_{c_idx}",
                    "page_id": pid,
                    "slug": slug,
                    "variant_id": vid,
                    "event_type": etype,
                    "x_pct": xp,
                    "y_pct": yp,
                    "x_px": int(xp * 12.8),
                    "y_px": int(yp * 24.0),
                    "viewport_w": 1280,
                    "viewport_h": 800,
                    "element_selector": sel,
                    "element_text": txt,
                    "target_url": "https://aurelia-shine.myshopify.com/collections/waterproof-stacks",
                    "created_at": (now - timedelta(hours=rng.randint(1, 300))).isoformat(),
                }
            )

    # ── 5. Two Pre-Made Offline Reference Snapshots (local, zero network)
    snap1_html = _demo_snapshot_html(
        title="5 Reasons Derm-Tested Mineral SPF Replaced Heavy Foundations",
        brand_alias="LumaSkin Labs (Fictional Skincare Swipe)",
        layout_notes="Structure breakdown: Curiosity editorial header → 5 numbered proof cards with inline micro-CTAs → 3-tier bundle table → sticky bottom bar.",
        blocks=[
            ("Section 1 · Editorial Eyebrow + Social Proof", "Publication-style masthead with read-time badge, star rating strip, and above-the-fold anchor jump button."),
            ("Section 2 · Problem Agitation & Visual Split", "Two-column Before/After visual comparison showing greasy white-cast SPF vs sheer tinted serum."),
            ("Section 3 · 5 Numbered Proof Cards", "Alternating image + concise 3-line explanation blocks; each ends with a soft text CTA link."),
            ("Section 4 · 3-Tier Subscription / Bundle Offer Box", "Middle tier highlighted with 'Most Popular' ribbon, crossed-out compare-at price, and free gift callout."),
            ("Section 5 · Risk Reversal + Sticky CTA", "60-day empty-bottle guarantee box paired with persistent mobile-friendly bottom CTA bar."),
        ],
    )
    snap1_path, snap1_size = write_snapshot_html("snap_demo_listicle", snap1_html)
    db.create_snapshot_record(
        {
            "id": "snap_demo_listicle",
            "title": "Fictional Skincare 5-Reason Listicle Structure",
            "source_url": "https://example-swipe.invalid/5-reasons-mineral-spf",
            "method": "demo-local-bundle",
            "size_bytes": snap1_size,
            "notes": "Strong pacing between social proof bar and first offer anchor; study block cadence only.",
            "storage_path": str(snap1_path),
            "created_at": (now - timedelta(days=9)).isoformat(),
        }
    )

    snap2_html = _demo_snapshot_html(
        title="Why Sleep Researchers Are Rethinking Weighted Silk Masks",
        brand_alias="Nocturne Rest Co. (Fictional Advertorial Swipe)",
        layout_notes="Structure breakdown: Long-form founder letter → clinical lab chart → verified buyer quote grid → direct bundle checkout.",
        blocks=[
            ("Section 1 · Native Magazine Headline", "Journalistic serif headline with author byline, publication date, and 4-minute read indicator."),
            ("Section 2 · Founder Origin Story", "First-person narrative introducing the core mechanism before mentioning the product."),
            ("Section 3 · Side-by-Side Comparison Matrix", "5-row checkmark table contrasting the new mechanism against legacy foam masks."),
            ("Section 4 · Verified Customer Review Wall", "3-column review cards highlighting objection-busting themes (side sleepers, eyelash clearance, washability)."),
            ("Section 5 · Direct Offer Transition", "Single clean offer box with 2-pack savings anchor and guarantee seal."),
        ],
    )
    snap2_path, snap2_size = write_snapshot_html("snap_demo_advertorial", snap2_html)
    db.create_snapshot_record(
        {
            "id": "snap_demo_advertorial",
            "title": "Fictional Sleep-Tech Native Advertorial Structure",
            "source_url": "https://example-swipe.invalid/sleep-research-advertorial",
            "method": "demo-local-bundle",
            "size_bytes": snap2_size,
            "notes": "Clean native advertorial flow; good reference for founder story → comparison table handoff.",
            "storage_path": str(snap2_path),
            "created_at": (now - timedelta(days=4)).isoformat(),
        }
    )

    db.set_meta("is_demo_data", "true")
    db.set_meta("seeded_at", now.isoformat())
    return {
        "seeded": True,
        "pages": db.count_rows("pages"),
        "experiments": db.count_rows("experiments"),
        "replays": db.count_rows("rrweb_sessions"),
        "events": db.count_rows("events"),
        "snapshots": db.count_rows("snapshots"),
    }


if __name__ == "__main__":
    result = seed_demo_data(force=True)
    print(f"Seeded deterministic demo dataset: {result}")
