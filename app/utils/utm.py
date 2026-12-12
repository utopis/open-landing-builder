"""CTA link builder that appends UTM parameters and variant IDs to Shopify URLs."""

from __future__ import annotations

from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse


def build_cta_url(
    base_url: str,
    utm_source: str = "meta",
    utm_medium: str = "paid_social",
    utm_campaign: str = "",
    utm_content: str = "",
    utm_term: str = "",
    variant_id: str = "control",
    page_slug: str = "",
) -> str:
    """Append utm_source/medium/campaign/content + flb_variant to a Shopify product/cart URL."""
    raw = (base_url or "https://aurelia-shine.myshopify.com").strip()
    lower = raw.lower()
    if lower.startswith(("javascript:", "data:", "vbscript:", "file:")):
        raise ValueError("Unsupported URL scheme. Use http:// or https://.")
    if not raw.startswith(("http://", "https://")):
        raw = "https://" + raw.lstrip("/")

    parsed = urlparse(raw)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("base_url must be a valid http:// or https:// URL.")
    params = dict(parse_qsl(parsed.query, keep_blank_values=False))

    if utm_source:
        params["utm_source"] = utm_source.strip()
    if utm_medium:
        params["utm_medium"] = utm_medium.strip()
    if utm_campaign or page_slug:
        params["utm_campaign"] = (utm_campaign or page_slug).strip()
    params["utm_content"] = (utm_content or variant_id or "control").strip()
    if utm_term:
        params["utm_term"] = utm_term.strip()
    params["flb_variant"] = (variant_id or "control").strip()
    if page_slug:
        params["flb_page"] = page_slug.strip()

    new_query = urlencode(params)
    return urlunparse((parsed.scheme, parsed.netloc, parsed.path, parsed.params, new_query, parsed.fragment))
