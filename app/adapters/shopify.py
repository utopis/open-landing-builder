"""Read-only Shopify Admin API adapter for attributing orders by UTM parameters.

Strictly READ-ONLY (`GET /admin/api/2025-01/orders.json`). Never creates, modifies,
or deletes anything in Shopify. Does nothing unless SHOPIFY_STORE and
SHOPIFY_ADMIN_TOKEN are configured.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any
from urllib.parse import parse_qs, urlparse

import httpx

from app.config import get_settings


def extract_utms_from_order(order: dict[str, Any]) -> dict[str, str]:
    """Parse utm_campaign and utm_content (variant_id) from landing_site / note_attributes."""
    utms: dict[str, str] = {}
    for field in ("landing_site", "referring_site"):
        raw = order.get(field) or ""
        if "?" in raw:
            qs = parse_qs(urlparse(raw).query)
            for key in ("utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term", "flb_variant"):
                if key in qs and qs[key]:
                    utms[key] = qs[key][0]
    for attr in order.get("note_attributes") or []:
        name = str(attr.get("name", "")).lower()
        val = str(attr.get("value", ""))
        if name in ("utm_source", "utm_medium", "utm_campaign", "utm_content", "flb_variant") and val:
            utms[name] = val
    return utms


async def fetch_shopify_orders_by_utm(days: int = 30) -> dict[str, Any]:
    """Pull read-only Shopify orders over the last N days and aggregate by (utm_campaign, utm_content, day)."""
    s = get_settings()
    store = s.shopify_store.strip().replace("https://", "").replace("http://", "").rstrip("/")
    token = s.shopify_admin_token.strip()

    if not store or not token:
        return {
            "status": "skipped",
            "reason": "SHOPIFY_STORE and SHOPIFY_ADMIN_TOKEN are not configured. Running in demo mode.",
            "orders_scanned": 0,
            "attributed": [],
        }

    since = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    url = f"https://{store}/admin/api/2025-01/orders.json"
    params = {
        "status": "any",
        "created_at_min": since,
        "limit": 250,
        "fields": "id,created_at,total_price,subtotal_price,financial_status,landing_site,referring_site,note_attributes",
    }
    headers = {
        "X-Shopify-Access-Token": token,
        "Accept": "application/json",
    }

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(url, params=params, headers=headers)
            resp.raise_for_status()
            orders = resp.json().get("orders", [])
    except httpx.HTTPStatusError as exc:
        return {
            "status": "error",
            "reason": f"Shopify Admin API returned HTTP {exc.response.status_code}. Check SHOPIFY_STORE and SHOPIFY_ADMIN_TOKEN.",
            "orders_scanned": 0,
            "attributed": [],
        }
    except (httpx.HTTPError, ValueError) as exc:
        return {
            "status": "error",
            "reason": f"Could not reach Shopify Admin API: {exc}",
            "orders_scanned": 0,
            "attributed": [],
        }

    buckets: dict[tuple[str, str, str], dict[str, Any]] = defaultdict(
        lambda: {"orders": 0, "revenue": 0.0}
    )
    for order in orders:
        if order.get("financial_status") in ("voided", "refunded"):
            continue
        utms = extract_utms_from_order(order)
        campaign = utms.get("utm_campaign", "")
        variant = utms.get("flb_variant") or utms.get("utm_content") or ""
        if not campaign or not variant:
            continue
        day = str(order.get("created_at", ""))[:10]
        price = float(order.get("subtotal_price") or order.get("total_price") or 0.0)
        buckets[(campaign, variant, day)]["orders"] += 1
        buckets[(campaign, variant, day)]["revenue"] += price

    attributed = [
        {
            "utm_campaign": camp,
            "variant_id": var,
            "day": day,
            "orders": vals["orders"],
            "revenue": round(vals["revenue"], 2),
        }
        for (camp, var, day), vals in sorted(buckets.items())
    ]
    return {
        "status": "ok",
        "orders_scanned": len(orders),
        "attributed": attributed,
    }
