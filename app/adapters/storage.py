"""Storage adapter for rrweb session files and monolith HTML snapshots.

Uses local disk under ./data/ by default, with optional lazy boto3 upload to
Cloudflare R2 / S3 when R2_ENDPOINT + R2_BUCKET + credentials are set.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.config import DATA_DIR, get_settings

RECORDINGS_DIR = DATA_DIR / "recordings"
SNAPSHOTS_DIR = DATA_DIR / "snapshots"


def _maybe_upload_r2(key: str, data: bytes, content_type: str) -> None:
    s = get_settings()
    if not (s.r2_endpoint.strip() and s.r2_bucket.strip() and s.r2_access_key_id.strip() and s.r2_secret_access_key.strip()):
        return
    try:
        import boto3  # type: ignore[import-not-found]
    except ImportError:
        return
    try:
        client = boto3.client(
            "s3",
            endpoint_url=s.r2_endpoint.strip(),
            aws_access_key_id=s.r2_access_key_id.strip(),
            aws_secret_access_key=s.r2_secret_access_key.strip(),
            region_name=s.r2_region.strip() or "auto",
        )
        client.put_object(Bucket=s.r2_bucket.strip(), Key=key, Body=data, ContentType=content_type)
    except Exception:
        # Keep local file as primary fallback if remote upload fails
        pass


def recording_path(session_id: str) -> Path:
    RECORDINGS_DIR.mkdir(parents=True, exist_ok=True)
    safe = "".join(c for c in session_id if c.isalnum() or c in ("-", "_"))[:80]
    if not safe:
        raise ValueError("Invalid session_id: must contain alphanumeric characters.")
    return RECORDINGS_DIR / f"{safe}.json"


def snapshot_path(snap_id: str) -> Path:
    SNAPSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    safe = "".join(c for c in snap_id if c.isalnum() or c in ("-", "_"))[:80]
    if not safe:
        raise ValueError("Invalid snap_id: must contain alphanumeric characters.")
    return SNAPSHOTS_DIR / f"{safe}.html"


def _safe_timestamp(ev: Any) -> int:
    if not isinstance(ev, dict):
        return 0
    raw = ev.get("timestamp", 0)
    try:
        return int(raw) if raw is not None else 0
    except (ValueError, TypeError):
        return 0


def append_rrweb_events(session_id: str, new_events: list[dict[str, Any]]) -> tuple[Path, int, int]:
    """Append rrweb events to the session JSON file, returning (path, total_events, duration_ms)."""
    path = recording_path(session_id)
    existing: list[dict[str, Any]] = []
    if path.exists():
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(loaded, list):
                existing = loaded
        except Exception:
            existing = []
    merged = existing + [e for e in new_events if isinstance(e, dict)]
    merged.sort(key=_safe_timestamp)
    raw = json.dumps(merged).encode("utf-8")
    path.write_bytes(raw)
    _maybe_upload_r2(f"recordings/{path.name}", raw, "application/json")

    duration_ms = 0
    if len(merged) >= 2:
        ts_list = [ts for ts in (_safe_timestamp(e) for e in merged) if ts > 0]
        if len(ts_list) >= 2:
            duration_ms = max(0, max(ts_list) - min(ts_list))
    return path, len(merged), duration_ms


def read_rrweb_events(session_id: str) -> list[dict[str, Any]]:
    path = recording_path(session_id)
    if not path.exists():
        return []
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return []


def write_snapshot_html(snap_id: str, html: str) -> tuple[Path, int]:
    path = snapshot_path(snap_id)
    raw = html.encode("utf-8")
    path.write_bytes(raw)
    _maybe_upload_r2(f"snapshots/{path.name}", raw, "text/html; charset=utf-8")
    return path, len(raw)
