"""Thin SQLite data-access layer (designed for clean Postgres/Neon swap via DATABASE_URL)."""

from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from app.config import DATA_DIR, get_settings

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS app_meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS pages (
    id TEXT PRIMARY KEY,
    slug TEXT UNIQUE NOT NULL,
    title TEXT NOT NULL,
    template_type TEXT NOT NULL,
    brand_name TEXT NOT NULL,
    shopify_url TEXT NOT NULL,
    utm_campaign TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'draft',
    theme_json TEXT NOT NULL DEFAULT '{}',
    puck_json TEXT NOT NULL DEFAULT '{}',
    variants_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS experiments (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    page_id TEXT NOT NULL,
    flag_key TEXT UNIQUE NOT NULL,
    hypothesis TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'running',
    min_visitors INTEGER NOT NULL DEFAULT 1000,
    min_days INTEGER NOT NULL DEFAULT 14,
    started_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (page_id) REFERENCES pages(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS experiment_variants (
    id TEXT PRIMARY KEY,
    experiment_id TEXT NOT NULL,
    variant_id TEXT NOT NULL,
    name TEXT NOT NULL,
    weight REAL NOT NULL DEFAULT 50.0,
    is_control INTEGER NOT NULL DEFAULT 0,
    description TEXT NOT NULL DEFAULT '',
    UNIQUE (experiment_id, variant_id),
    FOREIGN KEY (experiment_id) REFERENCES experiments(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS experiment_daily_metrics (
    id TEXT PRIMARY KEY,
    experiment_id TEXT NOT NULL,
    variant_id TEXT NOT NULL,
    day TEXT NOT NULL,
    visitors INTEGER NOT NULL DEFAULT 0,
    cta_clicks INTEGER NOT NULL DEFAULT 0,
    orders INTEGER NOT NULL DEFAULT 0,
    revenue REAL NOT NULL DEFAULT 0.0,
    UNIQUE (experiment_id, variant_id, day),
    FOREIGN KEY (experiment_id) REFERENCES experiments(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS events (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    page_id TEXT NOT NULL,
    slug TEXT NOT NULL,
    variant_id TEXT NOT NULL,
    event_type TEXT NOT NULL,
    x_pct REAL,
    y_pct REAL,
    x_px INTEGER,
    y_px INTEGER,
    viewport_w INTEGER,
    viewport_h INTEGER,
    scroll_pct REAL,
    element_selector TEXT NOT NULL DEFAULT '',
    element_text TEXT NOT NULL DEFAULT '',
    target_url TEXT NOT NULL DEFAULT '',
    meta_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_events_page_variant ON events(page_id, variant_id, event_type);

CREATE TABLE IF NOT EXISTS rrweb_sessions (
    session_id TEXT PRIMARY KEY,
    page_id TEXT NOT NULL,
    slug TEXT NOT NULL,
    variant_id TEXT NOT NULL,
    device TEXT NOT NULL DEFAULT 'desktop',
    viewport_w INTEGER NOT NULL DEFAULT 1280,
    viewport_h INTEGER NOT NULL DEFAULT 800,
    duration_ms INTEGER NOT NULL DEFAULT 0,
    event_count INTEGER NOT NULL DEFAULT 0,
    max_scroll_pct REAL NOT NULL DEFAULT 0.0,
    clicked_cta INTEGER NOT NULL DEFAULT 0,
    storage_path TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS snapshots (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    source_url TEXT NOT NULL,
    method TEXT NOT NULL,
    size_bytes INTEGER NOT NULL DEFAULT 0,
    notes TEXT NOT NULL DEFAULT '',
    storage_path TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


def utcnow_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def new_id(prefix: str = "") -> str:
    raw = uuid.uuid4().hex[:12]
    return f"{prefix}_{raw}" if prefix else raw


def get_db_path() -> Path:
    path = get_settings().sqlite_path
    path.parent.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    return path


@contextmanager
def get_conn() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(str(get_db_path()), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(SCHEMA_SQL)


def get_meta(key: str, default: str = "") -> str:
    with get_conn() as conn:
        row = conn.execute("SELECT value FROM app_meta WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else default


def set_meta(key: str, value: str) -> None:
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO app_meta(key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )


def is_demo_data() -> bool:
    return get_meta("is_demo_data", "false") == "true"


def count_rows(table: str) -> int:
    allowed = {"pages", "experiments", "events", "rrweb_sessions", "snapshots"}
    if table not in allowed:
        raise ValueError(f"Unsupported table: {table}")
    with get_conn() as conn:
        row = conn.execute(f"SELECT COUNT(*) AS c FROM {table}").fetchone()
        return int(row["c"]) if row else 0


# ── Pages repository ────────────────────────────────────────────────────

def _row_to_page(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "slug": row["slug"],
        "title": row["title"],
        "template_type": row["template_type"],
        "brand_name": row["brand_name"],
        "shopify_url": row["shopify_url"],
        "utm_campaign": row["utm_campaign"],
        "status": row["status"],
        "theme": json.loads(row["theme_json"] or "{}"),
        "puck_data": json.loads(row["puck_json"] or "{}"),
        "variants_data": json.loads(row["variants_json"] or "{}"),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def list_pages() -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM pages ORDER BY updated_at DESC").fetchall()
        return [_row_to_page(r) for r in rows]


def get_page(page_id: str) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM pages WHERE id = ?", (page_id,)).fetchone()
        return _row_to_page(row) if row else None


def get_page_by_slug(slug: str) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM pages WHERE slug = ?", (slug,)).fetchone()
        return _row_to_page(row) if row else None


def create_page(data: dict[str, Any]) -> dict[str, Any]:
    now = utcnow_iso()
    page_id = data.get("id") or new_id("pg")
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO pages (
                id, slug, title, template_type, brand_name, shopify_url,
                utm_campaign, status, theme_json, puck_json, variants_json,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                page_id,
                data["slug"].strip().lower(),
                data["title"],
                data.get("template_type", "advertorial"),
                data.get("brand_name", "Aurelia Swim & Shine"),
                data.get("shopify_url", "https://aurelia-shine.myshopify.com"),
                data.get("utm_campaign", data["slug"]),
                data.get("status", "draft"),
                json.dumps(data.get("theme", {})),
                json.dumps(data.get("puck_data", {"content": [], "root": {"props": {}}})),
                json.dumps(data.get("variants_data", {})),
                data.get("created_at", now),
                data.get("updated_at", now),
            ),
        )
    return get_page(page_id)  # type: ignore[return-value]


def update_page(page_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
    existing = get_page(page_id)
    if not existing:
        return None
    merged = {**existing, **{k: v for k, v in updates.items() if v is not None}}
    now = utcnow_iso()
    with get_conn() as conn:
        conn.execute(
            """
            UPDATE pages SET
                slug = ?, title = ?, template_type = ?, brand_name = ?,
                shopify_url = ?, utm_campaign = ?, status = ?,
                theme_json = ?, puck_json = ?, variants_json = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                merged["slug"].strip().lower(),
                merged["title"],
                merged["template_type"],
                merged["brand_name"],
                merged["shopify_url"],
                merged["utm_campaign"],
                merged["status"],
                json.dumps(merged["theme"]),
                json.dumps(merged["puck_data"]),
                json.dumps(merged["variants_data"]),
                now,
                page_id,
            ),
        )
    return get_page(page_id)


def delete_page(page_id: str) -> bool:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM pages WHERE id = ?", (page_id,))
        return cur.rowcount > 0


# ── Experiments repository ──────────────────────────────────────────────

def list_experiments() -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT e.*, p.slug AS page_slug, p.title AS page_title
            FROM experiments e
            JOIN pages p ON p.id = e.page_id
            ORDER BY e.started_at DESC
            """
        ).fetchall()
        results: list[dict[str, Any]] = []
        for row in rows:
            exp = dict(row)
            vrows = conn.execute(
                "SELECT * FROM experiment_variants WHERE experiment_id = ? ORDER BY is_control DESC, variant_id ASC",
                (exp["id"],),
            ).fetchall()
            exp["variants"] = [
                {
                    "id": v["id"],
                    "variant_id": v["variant_id"],
                    "name": v["name"],
                    "weight": v["weight"],
                    "is_control": bool(v["is_control"]),
                    "description": v["description"],
                }
                for v in vrows
            ]
            results.append(exp)
        return results


def get_experiment(exp_id: str) -> dict[str, Any] | None:
    for exp in list_experiments():
        if exp["id"] == exp_id:
            return exp
    return None


def get_experiment_by_flag_key(flag_key: str) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute("SELECT id FROM experiments WHERE flag_key = ?", (flag_key,)).fetchone()
        return get_experiment(row["id"]) if row else None


def get_active_experiment_for_page(page_id: str) -> dict[str, Any] | None:
    for exp in list_experiments():
        if exp["page_id"] == page_id and exp["status"] == "running":
            return exp
    return None


def create_experiment(data: dict[str, Any]) -> dict[str, Any]:
    now = utcnow_iso()
    exp_id = data.get("id") or new_id("exp")
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO experiments (
                id, name, page_id, flag_key, hypothesis, status,
                min_visitors, min_days, started_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                exp_id,
                data["name"],
                data["page_id"],
                data["flag_key"],
                data.get("hypothesis", ""),
                data.get("status", "running"),
                int(data.get("min_visitors", 1000)),
                int(data.get("min_days", 14)),
                data.get("started_at", now),
                data.get("updated_at", now),
            ),
        )
        for v in data.get("variants", []):
            conn.execute(
                """
                INSERT INTO experiment_variants (id, experiment_id, variant_id, name, weight, is_control, description)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    new_id("var"),
                    exp_id,
                    v["variant_id"],
                    v["name"],
                    float(v.get("weight", 50.0)),
                    1 if v.get("is_control") else 0,
                    v.get("description", ""),
                ),
            )
    return get_experiment(exp_id)  # type: ignore[return-value]


def update_experiment(exp_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
    existing = get_experiment(exp_id)
    if not existing:
        return None
    now = utcnow_iso()
    with get_conn() as conn:
        conn.execute(
            """
            UPDATE experiments SET
                name = ?, hypothesis = ?, status = ?, min_visitors = ?, min_days = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                updates.get("name") or existing["name"],
                updates["hypothesis"] if updates.get("hypothesis") is not None else existing["hypothesis"],
                updates.get("status") or existing["status"],
                int(updates["min_visitors"]) if updates.get("min_visitors") is not None else existing["min_visitors"],
                int(updates["min_days"]) if updates.get("min_days") is not None else existing["min_days"],
                now,
                exp_id,
            ),
        )
        if updates.get("variants") is not None:
            conn.execute("DELETE FROM experiment_variants WHERE experiment_id = ?", (exp_id,))
            for v in updates["variants"]:
                conn.execute(
                    """
                    INSERT INTO experiment_variants (id, experiment_id, variant_id, name, weight, is_control, description)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        new_id("var"),
                        exp_id,
                        v["variant_id"],
                        v["name"],
                        float(v.get("weight", 50.0)),
                        1 if v.get("is_control") else 0,
                        v.get("description", ""),
                    ),
                )
    return get_experiment(exp_id)


def delete_experiment(exp_id: str) -> bool:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM experiments WHERE id = ?", (exp_id,))
        return cur.rowcount > 0


def get_experiment_daily_metrics(exp_id: str) -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT day, variant_id, visitors, cta_clicks, orders, revenue
            FROM experiment_daily_metrics
            WHERE experiment_id = ?
            ORDER BY day ASC, variant_id ASC
            """,
            (exp_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def upsert_daily_metric(
    exp_id: str,
    variant_id: str,
    day: str,
    visitors: int = 0,
    cta_clicks: int = 0,
    orders: int = 0,
    revenue: float = 0.0,
    increment: bool = False,
    preserve_traffic: bool = False,
) -> None:
    with get_conn() as conn:
        if increment:
            conn.execute(
                """
                INSERT INTO experiment_daily_metrics (id, experiment_id, variant_id, day, visitors, cta_clicks, orders, revenue)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(experiment_id, variant_id, day) DO UPDATE SET
                    visitors = visitors + excluded.visitors,
                    cta_clicks = cta_clicks + excluded.cta_clicks,
                    orders = orders + excluded.orders,
                    revenue = revenue + excluded.revenue
                """,
                (new_id("edm"), exp_id, variant_id, day, visitors, cta_clicks, orders, revenue),
            )
        elif preserve_traffic:
            conn.execute(
                """
                INSERT INTO experiment_daily_metrics (id, experiment_id, variant_id, day, visitors, cta_clicks, orders, revenue)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(experiment_id, variant_id, day) DO UPDATE SET
                    orders = excluded.orders,
                    revenue = excluded.revenue
                """,
                (new_id("edm"), exp_id, variant_id, day, visitors, cta_clicks, orders, revenue),
            )
        else:
            conn.execute(
                """
                INSERT INTO experiment_daily_metrics (id, experiment_id, variant_id, day, visitors, cta_clicks, orders, revenue)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(experiment_id, variant_id, day) DO UPDATE SET
                    visitors = excluded.visitors,
                    cta_clicks = excluded.cta_clicks,
                    orders = excluded.orders,
                    revenue = excluded.revenue
                """,
                (new_id("edm"), exp_id, variant_id, day, visitors, cta_clicks, orders, revenue),
            )


# ── Events & Heatmaps repository ────────────────────────────────────────

def insert_event(data: dict[str, Any]) -> str:
    ev_id = data.get("id") or new_id("evt")
    now = data.get("created_at") or utcnow_iso()
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO events (
                id, session_id, page_id, slug, variant_id, event_type,
                x_pct, y_pct, x_px, y_px, viewport_w, viewport_h,
                scroll_pct, element_selector, element_text, target_url,
                meta_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ev_id,
                data.get("session_id", ""),
                data.get("page_id", ""),
                data.get("slug", ""),
                data.get("variant_id", "control"),
                data["event_type"],
                data.get("x_pct"),
                data.get("y_pct"),
                data.get("x_px"),
                data.get("y_px"),
                data.get("viewport_w"),
                data.get("viewport_h"),
                data.get("scroll_pct"),
                data.get("element_selector", ""),
                data.get("element_text", ""),
                data.get("target_url", ""),
                json.dumps(data.get("meta", {})),
                now,
            ),
        )
    return ev_id


def query_heatmap_events(page_id: str, variant_id: str | None = None) -> list[dict[str, Any]]:
    with get_conn() as conn:
        if variant_id and variant_id != "all":
            rows = conn.execute(
                """
                SELECT * FROM events
                WHERE page_id = ? AND variant_id = ?
                ORDER BY created_at DESC
                LIMIT 5000
                """,
                (page_id, variant_id),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT * FROM events
                WHERE page_id = ?
                ORDER BY created_at DESC
                LIMIT 5000
                """,
                (page_id,),
            ).fetchall()
        return [dict(r) for r in rows]


# ── rrweb Sessions repository ───────────────────────────────────────────

def upsert_rrweb_session(data: dict[str, Any]) -> dict[str, Any]:
    now = utcnow_iso()
    with get_conn() as conn:
        existing = conn.execute(
            "SELECT * FROM rrweb_sessions WHERE session_id = ?",
            (data["session_id"],),
        ).fetchone()
        if existing:
            conn.execute(
                """
                UPDATE rrweb_sessions SET
                    duration_ms = MAX(duration_ms, ?),
                    event_count = ?,
                    max_scroll_pct = MAX(max_scroll_pct, ?),
                    clicked_cta = MAX(clicked_cta, ?),
                    storage_path = ?,
                    updated_at = ?
                WHERE session_id = ?
                """,
                (
                    int(data.get("duration_ms", 0)),
                    int(data.get("event_count", existing["event_count"])),
                    float(data.get("max_scroll_pct", 0.0)),
                    1 if data.get("clicked_cta") else 0,
                    data.get("storage_path", existing["storage_path"]),
                    now,
                    data["session_id"],
                ),
            )
        else:
            conn.execute(
                """
                INSERT INTO rrweb_sessions (
                    session_id, page_id, slug, variant_id, device,
                    viewport_w, viewport_h, duration_ms, event_count,
                    max_scroll_pct, clicked_cta, storage_path, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    data["session_id"],
                    data.get("page_id", ""),
                    data.get("slug", ""),
                    data.get("variant_id", "control"),
                    data.get("device", "desktop"),
                    int(data.get("viewport_w", 1280)),
                    int(data.get("viewport_h", 800)),
                    int(data.get("duration_ms", 0)),
                    int(data.get("event_count", 0)),
                    float(data.get("max_scroll_pct", 0.0)),
                    1 if data.get("clicked_cta") else 0,
                    data.get("storage_path", ""),
                    data.get("created_at", now),
                    now,
                ),
            )
    return get_rrweb_session(data["session_id"])  # type: ignore[return-value]


def list_rrweb_sessions(page_id: str | None = None, variant_id: str | None = None) -> list[dict[str, Any]]:
    with get_conn() as conn:
        clauses: list[str] = []
        params: list[Any] = []
        if page_id and page_id != "all":
            clauses.append("s.page_id = ?")
            params.append(page_id)
        if variant_id and variant_id != "all":
            clauses.append("s.variant_id = ?")
            params.append(variant_id)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        rows = conn.execute(
            f"""
            SELECT s.*, COALESCE(p.title, s.slug) AS page_title
            FROM rrweb_sessions s
            LEFT JOIN pages p ON p.id = s.page_id
            {where}
            ORDER BY s.created_at DESC
            """,
            params,
        ).fetchall()
        results = []
        for r in rows:
            d = dict(r)
            d["clicked_cta"] = bool(d["clicked_cta"])
            results.append(d)
        return results


def get_rrweb_session(session_id: str) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT s.*, COALESCE(p.title, s.slug) AS page_title
            FROM rrweb_sessions s
            LEFT JOIN pages p ON p.id = s.page_id
            WHERE s.session_id = ?
            """,
            (session_id,),
        ).fetchone()
        if not row:
            return None
        d = dict(row)
        d["clicked_cta"] = bool(d["clicked_cta"])
        return d


def delete_rrweb_session(session_id: str) -> bool:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM rrweb_sessions WHERE session_id = ?", (session_id,))
        return cur.rowcount > 0


# ── Snapshots repository ────────────────────────────────────────────────

def create_snapshot_record(data: dict[str, Any]) -> dict[str, Any]:
    snap_id = data.get("id") or new_id("snap")
    now = data.get("created_at") or utcnow_iso()
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO snapshots (id, title, source_url, method, size_bytes, notes, storage_path, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                snap_id,
                data["title"],
                data["source_url"],
                data.get("method", "python-fallback"),
                int(data.get("size_bytes", 0)),
                data.get("notes", ""),
                data["storage_path"],
                now,
            ),
        )
    return get_snapshot(snap_id)  # type: ignore[return-value]


def list_snapshots() -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM snapshots ORDER BY created_at DESC").fetchall()
        return [dict(r) for r in rows]


def get_snapshot(snap_id: str) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM snapshots WHERE id = ?", (snap_id,)).fetchone()
        return dict(row) if row else None


def delete_snapshot(snap_id: str) -> bool:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM snapshots WHERE id = ?", (snap_id,))
        return cur.rowcount > 0


def reset_all_tables() -> None:
    with get_conn() as conn:
        for table in [
            "experiment_daily_metrics",
            "experiment_variants",
            "experiments",
            "events",
            "rrweb_sessions",
            "snapshots",
            "pages",
            "app_meta",
        ]:
            conn.execute(f"DELETE FROM {table}")
