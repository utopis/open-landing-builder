"""Feature flag & split-test traffic assignment adapters.

Supports three modes:
1. GO Feature Flag Relay Proxy (thomaspoignant/go-feature-flag) via OpenFeature OFREP HTTP API
   when GOFF_RELAY_URL is configured.
2. FeatBit evaluation server (featbit/featbit) via REST evaluate endpoint
   when FEATBIT_EVAL_URL + FEATBIT_ENV_SECRET are configured.
3. Built-in deterministic evaluator reading/writing ./data/flags.goff.yaml in exact
   GO Feature Flag YAML format with sticky visitor cookies.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

import httpx
import yaml

from app.config import DATA_DIR, get_settings

FLAGS_YAML_PATH = DATA_DIR / "flags.goff.yaml"


def sync_flags_yaml(experiments: list[dict[str, Any]], path: Path | None = None) -> Path:
    """Write all experiments to a GO Feature Flag-compatible flags.goff.yaml file."""
    target = path or FLAGS_YAML_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    doc: dict[str, Any] = {}
    for exp in experiments:
        variants = exp.get("variants", [])
        if not variants:
            continue
        variations_map = {v["variant_id"]: v["variant_id"] for v in variants}
        total_w = sum(float(v.get("weight", 0.0)) for v in variants) or 100.0
        pct_map = {
            v["variant_id"]: round((float(v.get("weight", 0.0)) / total_w) * 100.0, 2)
            for v in variants
        }
        control_id = next((v["variant_id"] for v in variants if v.get("is_control")), variants[0]["variant_id"])
        doc[exp["flag_key"]] = {
            "variations": variations_map,
            "defaultRule": {
                "percentage": pct_map,
            },
            "disable": exp.get("status") != "running",
            "trackEvents": True,
            "metadata": {
                "experiment_id": exp["id"],
                "page_slug": exp.get("page_slug", ""),
                "control": control_id,
                "name": exp["name"],
            },
        }
    target.write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return target


def read_flags_yaml(path: Path | None = None) -> str:
    target = path or FLAGS_YAML_PATH
    if not target.exists():
        return "# No active experiments configured yet.\n"
    return target.read_text(encoding="utf-8")


def _bucket_from_key(flag_key: str, visitor_id: str) -> float:
    """Deterministic uniform bucket in [0, 100) using SHA-256."""
    digest = hashlib.sha256(f"{flag_key}:{visitor_id}".encode("utf-8")).digest()
    val = int.from_bytes(digest[:4], "big")
    return (val / 0xFFFFFFFF) * 100.0


def evaluate_local_goff_yaml(
    flag_key: str,
    visitor_id: str,
    fallback_variants: list[dict[str, Any]] | None = None,
    path: Path | None = None,
) -> tuple[str, str]:
    """Evaluate a GO Feature Flag YAML file in-app."""
    target = path or FLAGS_YAML_PATH
    pct_map: dict[str, float] = {}
    if target.exists():
        loaded = yaml.safe_load(target.read_text(encoding="utf-8")) or {}
        flag_def = loaded.get(flag_key)
        if isinstance(flag_def, dict):
            if flag_def.get("disable"):
                ctrl = flag_def.get("metadata", {}).get("control", "control")
                return str(ctrl), "local-goff-disabled"
            default_rule = flag_def.get("defaultRule", {})
            raw_pct = default_rule.get("percentage", {})
            if isinstance(raw_pct, dict) and raw_pct:
                pct_map = {str(k): float(v) for k, v in raw_pct.items()}

    if not pct_map and fallback_variants:
        total = sum(float(v.get("weight", 0.0)) for v in fallback_variants) or 100.0
        pct_map = {v["variant_id"]: (float(v.get("weight", 0.0)) / total) * 100.0 for v in fallback_variants}

    if not pct_map:
        return "control", "default"

    bucket = _bucket_from_key(flag_key, visitor_id)
    cumulative = 0.0
    last_key = "control"
    for var_id, weight in pct_map.items():
        last_key = var_id
        cumulative += weight
        if bucket < cumulative:
            return var_id, "local-goff-yaml"
    return last_key, "local-goff-yaml"


async def evaluate_goff_relay(flag_key: str, visitor_id: str, default_value: str = "control") -> tuple[str, str] | None:
    """Call GO Feature Flag Relay Proxy OpenFeature OFREP endpoint when GOFF_RELAY_URL is set."""
    s = get_settings()
    base = s.goff_relay_url.strip().rstrip("/")
    if not base:
        return None
    url = f"{base}/ofrep/v1/evaluate/flags/{flag_key}"
    headers = {"Content-Type": "application/json"}
    if s.goff_api_key.strip():
        headers["Authorization"] = f"Bearer {s.goff_api_key.strip()}"
    payload = {"context": {"targetingKey": visitor_id}}
    try:
        async with httpx.AsyncClient(timeout=2.5) as client:
            resp = await client.post(url, json=payload, headers=headers)
            if resp.status_code == 200:
                body = resp.json()
                val = body.get("value")
                if isinstance(val, str) and val:
                    return val, "goff-relay"
    except Exception:
        return None
    return default_value, "goff-relay-fallback"


async def evaluate_featbit(flag_key: str, visitor_id: str, default_value: str = "control") -> tuple[str, str] | None:
    """Call FeatBit evaluation endpoint when FEATBIT_EVAL_URL and FEATBIT_ENV_SECRET are set."""
    s = get_settings()
    base = s.featbit_eval_url.strip().rstrip("/")
    secret = s.featbit_env_secret.strip()
    if not base or not secret:
        return None
    url = f"{base}/api/v1/evaluate"
    headers = {
        "Content-Type": "application/json",
        "Authorization": secret,
    }
    payload = {
        "flagKey": flag_key,
        "user": {"keyId": visitor_id, "name": visitor_id},
        "defaultValue": default_value,
    }
    try:
        async with httpx.AsyncClient(timeout=2.5) as client:
            resp = await client.post(url, json=payload, headers=headers)
            if resp.status_code == 200:
                body = resp.json()
                val = body.get("variation") or body.get("value")
                if isinstance(val, str) and val:
                    return val, "featbit"
    except Exception:
        return None
    return default_value, "featbit-fallback"


async def assign_variant(
    flag_key: str,
    visitor_id: str,
    sticky_cookie_value: str | None = None,
    valid_variants: list[dict[str, Any]] | None = None,
    forced_variant: str | None = None,
) -> dict[str, Any]:
    """Assign a visitor to a variant with sticky cookie + GOFF/FeatBit/local YAML evaluation."""
    valid_ids = {v["variant_id"] for v in (valid_variants or [])}

    if forced_variant and (not valid_ids or forced_variant in valid_ids):
        return {"variant_id": forced_variant, "source": "preview-override", "sticky": False}

    if sticky_cookie_value and (not valid_ids or sticky_cookie_value in valid_ids):
        return {"variant_id": sticky_cookie_value, "source": "sticky-cookie", "sticky": True}

    s = get_settings()
    if s.goff_relay_url.strip():
        res = await evaluate_goff_relay(flag_key, visitor_id)
        if res and (not valid_ids or res[0] in valid_ids):
            return {"variant_id": res[0], "source": res[1], "sticky": False}

    if s.featbit_eval_url.strip() and s.featbit_env_secret.strip():
        res = await evaluate_featbit(flag_key, visitor_id)
        if res and (not valid_ids or res[0] in valid_ids):
            return {"variant_id": res[0], "source": res[1], "sticky": False}

    var_id, source = evaluate_local_goff_yaml(flag_key, visitor_id, fallback_variants=valid_variants)
    return {"variant_id": var_id, "source": source, "sticky": False}
