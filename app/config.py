"""Runtime configuration, .env management, and integration status detection."""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Any

from dotenv import dotenv_values
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
ENV_FILE = PROJECT_ROOT / ".env"
ENV_EXAMPLE_FILE = PROJECT_ROOT / ".env.example"

SECRET_KEYS = {
    "GOFF_API_KEY",
    "FEATBIT_ENV_SECRET",
    "SHOPIFY_ADMIN_TOKEN",
    "R2_SECRET_ACCESS_KEY",
    "R2_ACCESS_KEY_ID",
}

EDITABLE_ENV_KEYS = [
    "PUBLIC_BASE_URL",
    "DEFAULT_BRAND_NAME",
    "DEFAULT_STORE_URL",
    "DATABASE_URL",
    "GOFF_RELAY_URL",
    "GOFF_API_KEY",
    "FEATBIT_EVAL_URL",
    "FEATBIT_ENV_SECRET",
    "UMAMI_URL",
    "UMAMI_WEBSITE_ID",
    "CLARITY_PROJECT_ID",
    "RRWEB_SAMPLE_RATE",
    "CONSENT_BANNER_ENABLED",
    "SHOPIFY_STORE",
    "SHOPIFY_ADMIN_TOKEN",
    "R2_ENDPOINT",
    "R2_BUCKET",
    "R2_ACCESS_KEY_ID",
    "R2_SECRET_ACCESS_KEY",
    "R2_REGION",
]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    port: int = 8107
    public_base_url: str = "http://localhost:8107"
    default_brand_name: str = "Aurelia Swim & Shine"
    default_store_url: str = "https://aurelia-shine.myshopify.com"
    database_url: str = "sqlite:///./data/landing_builder.db"

    # Feature flags / traffic splitting
    goff_relay_url: str = ""
    goff_api_key: str = ""
    featbit_eval_url: str = ""
    featbit_env_secret: str = ""

    # Analytics & heatmaps
    umami_url: str = ""
    umami_website_id: str = ""
    clarity_project_id: str = ""

    # rrweb & privacy
    rrweb_sample_rate: float = 1.0
    consent_banner_enabled: bool = False

    # Shopify read-only attribution
    shopify_store: str = ""
    shopify_admin_token: str = ""

    # Object storage (Cloudflare R2 / S3)
    r2_endpoint: str = ""
    r2_bucket: str = ""
    r2_access_key_id: str = ""
    r2_secret_access_key: str = ""
    r2_region: str = "auto"

    @property
    def sqlite_path(self) -> Path:
        raw = self.database_url
        if raw.startswith("sqlite:///"):
            rel = raw.removeprefix("sqlite:///")
            p = Path(rel)
            return p if p.is_absolute() else (PROJECT_ROOT / p).resolve()
        return (DATA_DIR / "landing_builder.db").resolve()

    @property
    def has_live_integrations(self) -> bool:
        return any(
            [
                bool(self.goff_relay_url.strip()),
                bool(self.featbit_eval_url.strip() and self.featbit_env_secret.strip()),
                bool(self.umami_url.strip() and self.umami_website_id.strip()),
                bool(self.clarity_project_id.strip()),
                bool(self.shopify_store.strip() and self.shopify_admin_token.strip()),
                bool(self.r2_endpoint.strip() and self.r2_bucket.strip()),
            ]
        )


_settings_cache: Settings | None = None


def get_settings(reload: bool = False) -> Settings:
    global _settings_cache
    if _settings_cache is None or reload:
        _settings_cache = Settings()
    return _settings_cache


def mask_value(key: str, value: str) -> str:
    if not value:
        return ""
    if key not in SECRET_KEYS:
        return value
    if len(value) <= 6:
        return "••••••"
    return f"{value[:3]}••••••{value[-4:]}"


def get_integrations_status(s: Settings | None = None) -> list[dict[str, Any]]:
    s = s or get_settings()
    monolith_bin = shutil.which("monolith")
    return [
        {
            "id": "goff",
            "name": "GO Feature Flag",
            "category": "Split Testing",
            "configured": bool(s.goff_relay_url.strip()),
            "mode": "relay" if s.goff_relay_url.strip() else "local-yaml",
            "status": "connected" if s.goff_relay_url.strip() else "local_fallback",
            "detail": (
                f"OFREP Relay: {s.goff_relay_url}"
                if s.goff_relay_url.strip()
                else "Evaluating local ./data/flags.goff.yaml with sticky cookies"
            ),
            "repo": "https://github.com/thomaspoignant/go-feature-flag",
            "keys": ["GOFF_RELAY_URL", "GOFF_API_KEY"],
            "guide": "Deploy the GO Feature Flag Relay Proxy (Docker/Railway) pointing to flags.goff.yaml, then paste its base URL (e.g. https://flags.yourdomain.com).",
        },
        {
            "id": "featbit",
            "name": "FeatBit",
            "category": "Split Testing",
            "configured": bool(s.featbit_eval_url.strip() and s.featbit_env_secret.strip()),
            "mode": "live" if (s.featbit_eval_url.strip() and s.featbit_env_secret.strip()) else "standby",
            "status": "connected" if (s.featbit_eval_url.strip() and s.featbit_env_secret.strip()) else "not_configured",
            "detail": (
                f"Eval Server: {s.featbit_eval_url}"
                if s.featbit_eval_url.strip()
                else "Optional alternative to GO Feature Flag for UI-managed flags"
            ),
            "repo": "https://github.com/featbit/featbit",
            "keys": ["FEATBIT_EVAL_URL", "FEATBIT_ENV_SECRET"],
            "guide": "Self-host FeatBit via Docker/Railway, open Project Settings → Environments, and copy the Evaluation Server URL and Environment Secret.",
        },
        {
            "id": "umami",
            "name": "Umami Analytics",
            "category": "Analytics",
            "configured": bool(s.umami_url.strip() and s.umami_website_id.strip()),
            "mode": "live" if (s.umami_url.strip() and s.umami_website_id.strip()) else "local-events",
            "status": "connected" if (s.umami_url.strip() and s.umami_website_id.strip()) else "local_fallback",
            "detail": (
                f"Website {s.umami_website_id} @ {s.umami_url}"
                if (s.umami_url.strip() and s.umami_website_id.strip())
                else "Recording page views, scroll depth & CTA clicks to local SQLite events table"
            ),
            "repo": "https://github.com/umami-software/umami",
            "keys": ["UMAMI_URL", "UMAMI_WEBSITE_ID"],
            "guide": "Deploy Umami on Railway or use Umami Cloud, add your landing page subdomain (e.g. go.yourbrand.com), and copy the Website ID & instance URL.",
        },
        {
            "id": "clarity",
            "name": "Microsoft Clarity",
            "category": "Heatmaps",
            "configured": bool(s.clarity_project_id.strip()),
            "mode": "live" if s.clarity_project_id.strip() else "built-in-heatmap",
            "status": "connected" if s.clarity_project_id.strip() else "local_fallback",
            "detail": (
                f"Clarity Tag ID: {s.clarity_project_id}"
                if s.clarity_project_id.strip()
                else "Using built-in privacy-first click & scroll heatmap collector"
            ),
            "repo": "https://github.com/microsoft/clarity",
            "keys": ["CLARITY_PROJECT_ID"],
            "guide": "Create a free project at clarity.microsoft.com, go to Settings → Overview, and copy the 10-character Project ID.",
        },
        {
            "id": "shopify",
            "name": "Shopify Admin API (Read-Only)",
            "category": "Attribution",
            "configured": bool(s.shopify_store.strip() and s.shopify_admin_token.strip()),
            "mode": "live" if (s.shopify_store.strip() and s.shopify_admin_token.strip()) else "demo",
            "status": "connected" if (s.shopify_store.strip() and s.shopify_admin_token.strip()) else "not_configured",
            "detail": (
                f"Store: {s.shopify_store} (read_orders only)"
                if (s.shopify_store.strip() and s.shopify_admin_token.strip())
                else "Optional read-only order pull by UTM (utm_content=variant) for Revenue per Visitor"
            ),
            "repo": "https://shopify.dev/docs/api/admin-rest",
            "keys": ["SHOPIFY_STORE", "SHOPIFY_ADMIN_TOKEN"],
            "guide": "In Shopify Admin → Settings → Apps → Develop apps, create a custom app with ONLY the `read_orders` Admin API scope and copy the shpat_ token.",
        },
        {
            "id": "monolith",
            "name": "Monolith Snapshotter",
            "category": "Research",
            "configured": True,
            "mode": "cli" if monolith_bin else "python-fallback",
            "status": "connected",
            "detail": (
                f"monolith CLI detected at {monolith_bin}"
                if monolith_bin
                else "Using built-in Python HTML/CSS/image inliner (install `monolith` CLI for full asset bundling)"
            ),
            "repo": "https://github.com/Y2Z/monolith",
            "keys": [],
            "guide": "Optional: install the Rust CLI via `brew install monolith` or `cargo install monolith` to upgrade from the built-in Python fallback.",
        },
        {
            "id": "r2",
            "name": "Cloudflare R2 / S3 Storage",
            "category": "Storage",
            "configured": bool(s.r2_endpoint.strip() and s.r2_bucket.strip()),
            "mode": "r2" if (s.r2_endpoint.strip() and s.r2_bucket.strip()) else "local-disk",
            "status": "connected" if (s.r2_endpoint.strip() and s.r2_bucket.strip()) else "local_fallback",
            "detail": (
                f"Bucket: {s.r2_bucket} @ {s.r2_endpoint}"
                if (s.r2_endpoint.strip() and s.r2_bucket.strip())
                else "Storing rrweb recordings and monolith snapshots on local disk under ./data/"
            ),
            "repo": "https://developers.cloudflare.com/r2/",
            "keys": ["R2_ENDPOINT", "R2_BUCKET", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY", "R2_REGION"],
            "guide": "In Cloudflare Dashboard → R2 → Manage R2 API Tokens, create an Object Read & Write token and set R2_ENDPOINT to https://<account_id>.r2.cloudflarestorage.com.",
        },
    ]


def read_masked_env() -> dict[str, dict[str, Any]]:
    """Return all editable keys with masked values for display in Settings UI."""
    file_vals = dotenv_values(ENV_FILE) if ENV_FILE.exists() else {}
    s = get_settings()
    result: dict[str, dict[str, Any]] = {}
    for key in EDITABLE_ENV_KEYS:
        env_val = os.environ.get(key)
        raw = str(
            file_vals.get(key)
            if file_vals.get(key) is not None
            else (env_val if env_val is not None else getattr(s, key.lower(), ""))
        )
        result[key] = {
            "value": mask_value(key, raw),
            "is_set": bool(raw.strip()),
            "is_secret": key in SECRET_KEYS,
        }
    return result


def _validate_env_updates(clean_updates: dict[str, str]) -> None:
    """Validate editable .env values before writing them to disk or mutating os.environ."""
    from urllib.parse import urlparse

    url_keys = {
        "PUBLIC_BASE_URL",
        "DEFAULT_STORE_URL",
        "GOFF_RELAY_URL",
        "FEATBIT_EVAL_URL",
        "UMAMI_URL",
        "R2_ENDPOINT",
    }
    for key, val in clean_updates.items():
        if key == "RRWEB_SAMPLE_RATE":
            try:
                rate = float(val)
            except ValueError as exc:
                raise ValueError("RRWEB_SAMPLE_RATE must be a number between 0.0 and 1.0.") from exc
            if not (0.0 <= rate <= 1.0):
                raise ValueError("RRWEB_SAMPLE_RATE must be between 0.0 and 1.0.")
        elif key == "CONSENT_BANNER_ENABLED":
            if val.lower() not in {"true", "false", "1", "0", "yes", "no"}:
                raise ValueError("CONSENT_BANNER_ENABLED must be 'true' or 'false'.")
        elif key == "DATABASE_URL" and val:
            if not val.startswith(("sqlite:///", "postgresql://", "postgres://")):
                raise ValueError("DATABASE_URL must start with sqlite:///, postgresql://, or postgres://.")
        elif key in url_keys and val:
            parsed = urlparse(val)
            if parsed.scheme not in ("http", "https") or not parsed.netloc:
                raise ValueError(f"{key} must be a valid http:// or https:// URL.")


def save_env_updates(updates: dict[str, str]) -> dict[str, dict[str, Any]]:
    """Persist selected environment keys into local .env and reload Settings."""
    lines: list[str] = []
    if ENV_FILE.exists():
        lines = ENV_FILE.read_text(encoding="utf-8").splitlines()
    elif ENV_EXAMPLE_FILE.exists():
        lines = ENV_EXAMPLE_FILE.read_text(encoding="utf-8").splitlines()

    clean_updates: dict[str, str] = {}
    for k, v in updates.items():
        if k not in EDITABLE_ENV_KEYS:
            continue
        # Ignore untouched masked placeholders
        if k in SECRET_KEYS and "••••••" in v:
            continue
        clean_updates[k] = v.strip().replace("\n", "").replace("\r", "")

    _validate_env_updates(clean_updates)

    seen: set[str] = set()
    new_lines: list[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("#") and "=" in stripped:
            key = stripped.split("=", 1)[0].strip()
            if key in clean_updates:
                new_lines.append(f"{key}={clean_updates[key]}")
                os.environ[key] = clean_updates[key]
                seen.add(key)
                continue
        new_lines.append(line)

    for key, val in clean_updates.items():
        if key not in seen:
            new_lines.append(f"{key}={val}")
            os.environ[key] = val

    ENV_FILE.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    get_settings(reload=True)
    return read_masked_env()
