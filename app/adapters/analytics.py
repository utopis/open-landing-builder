"""Umami Analytics & Microsoft Clarity adapters for public landing pages and server-side events."""

from __future__ import annotations

import html
import json
from typing import Any
from urllib.parse import urlparse

import httpx

from app.config import get_settings


def build_analytics_head_snippets() -> str:
    """Return optional Umami and Microsoft Clarity <script> tags when configured via env."""
    s = get_settings()
    snippets: list[str] = []

    if s.umami_url.strip() and s.umami_website_id.strip():
        base = html.escape(s.umami_url.strip().rstrip("/"), quote=True)
        wid = html.escape(s.umami_website_id.strip(), quote=True)
        snippets.append(
            f'<script defer src="{base}/script.js" data-website-id="{wid}"></script>'
        )

    if s.clarity_project_id.strip():
        pid_json = json.dumps(s.clarity_project_id.strip())
        snippets.append(
            "<script type=\"text/javascript\">"
            "(function(c,l,a,r,i,t,y){c[a]=c[a]||function(){(c[a].q=c[a].q||[]).push(arguments)};"
            "t=l.createElement(r);t.async=1;t.src=\"https://www.clarity.ms/tag/\"+i;"
            "y=l.getElementsByTagName(r)[0];y.parentNode.insertBefore(t,y);"
            f"}})(window,document,\"clarity\",\"script\",{pid_json});"
            "</script>"
        )

    return "\n".join(snippets)


async def send_umami_event(
    slug: str,
    event_name: str,
    variant_id: str,
    extra_data: dict[str, Any] | None = None,
    user_agent: str = "OpenLandingBuilder/1.0",
) -> bool:
    """Forward an event to Umami /api/send when UMAMI_URL and UMAMI_WEBSITE_ID are configured.

    Never makes an external HTTP call unless both env vars are set.
    """
    s = get_settings()
    base = s.umami_url.strip().rstrip("/")
    wid = s.umami_website_id.strip()
    if not base or not wid:
        return False

    parsed = urlparse(s.public_base_url)
    hostname = parsed.hostname or "localhost"
    payload = {
        "type": "event",
        "payload": {
            "hostname": hostname,
            "language": "en-US",
            "screen": "1440x900",
            "title": slug,
            "url": f"/p/{slug}",
            "website": wid,
            "name": event_name,
            "data": {"variant_id": variant_id, **(extra_data or {})},
        },
    }
    try:
        async with httpx.AsyncClient(timeout=2.5) as client:
            resp = await client.post(
                f"{base}/api/send",
                json=payload,
                headers={"User-Agent": user_agent, "Content-Type": "application/json"},
            )
            return resp.status_code in (200, 201, 202)
    except Exception:
        return False
