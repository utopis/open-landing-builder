"""FastAPI backend & public landing page renderer for Open Landing Builder."""

from __future__ import annotations

import csv
import io
import uuid
from collections import Counter, defaultdict
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, PlainTextResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from app import __version__, db
from app.adapters.analytics import send_umami_event
from app.adapters.flags import assign_variant, read_flags_yaml, sync_flags_yaml
from app.adapters.monolith import capture_snapshot
from app.adapters.shopify import fetch_shopify_orders_by_utm
from app.adapters.storage import (
    append_rrweb_events,
    read_rrweb_events,
    recording_path,
    snapshot_path,
)
from app.config import (
    PROJECT_ROOT,
    get_integrations_status,
    get_settings,
    read_masked_env,
    save_env_updates,
)
from app.models import (
    EventIn,
    ExperimentCreate,
    ExperimentUpdate,
    PageCreate,
    PageUpdate,
    RrwebBatchIn,
    SettingsUpdate,
    SnapshotCreate,
    UtmBuildRequest,
)
from app.renderer import render_public_page_html
from app.seed import seed_demo_data
from app.stats.bayesian import analyze_bayesian_experiment
from app.templates import get_page_templates
from app.utils.utm import build_cta_url

WEB_DIST_DIR = PROJECT_ROOT / "web" / "dist"


def _csv_response(filename: str, fieldnames: list[str], rows: list[dict[str, Any]]) -> StreamingResponse:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fieldnames, extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _compute_experiment_report(exp: dict[str, Any]) -> dict[str, Any]:
    daily = db.get_experiment_daily_metrics(exp["id"])
    totals: dict[str, dict[str, Any]] = {}
    for v in exp["variants"]:
        totals[v["variant_id"]] = {
            "variant_id": v["variant_id"],
            "name": v["name"],
            "weight": v["weight"],
            "is_control": v["is_control"],
            "description": v.get("description", ""),
            "visitors": 0,
            "cta_clicks": 0,
            "orders": 0,
            "revenue": 0.0,
        }

    days_seen: set[str] = set()
    by_day: dict[str, dict[str, Any]] = {}
    for row in daily:
        vid = row["variant_id"]
        day = row["day"]
        days_seen.add(day)
        if vid in totals:
            totals[vid]["visitors"] += int(row["visitors"])
            totals[vid]["cta_clicks"] += int(row["cta_clicks"])
            totals[vid]["orders"] += int(row["orders"])
            totals[vid]["revenue"] += float(row["revenue"])

        entry = by_day.setdefault(day, {"day": day})
        vis = int(row["visitors"])
        orders = int(row["orders"])
        rev = float(row["revenue"])
        entry[f"{vid}_visitors"] = vis
        entry[f"{vid}_orders"] = orders
        entry[f"{vid}_cvr"] = round((orders / vis * 100.0) if vis > 0 else 0.0, 2)
        entry[f"{vid}_rpv"] = round((rev / vis) if vis > 0 else 0.0, 2)

    days_running = len(days_seen)
    bayesian = analyze_bayesian_experiment(
        list(totals.values()),
        days_running=days_running,
        min_visitors=int(exp.get("min_visitors", 1000)),
        min_days=int(exp.get("min_days", 14)),
    )
    return {
        "experiment": exp,
        "days_running": days_running,
        "variants": bayesian["variants"],
        "posterior_curve": bayesian["posterior_curve"],
        "recommendation": bayesian["recommendation"],
        "daily_trend": [by_day[d] for d in sorted(by_day.keys())],
    }


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db.init_db()
    s = get_settings()
    if db.count_rows("pages") == 0 and not s.has_live_integrations:
        seed_demo_data(force=False)
    else:
        sync_flags_yaml(db.list_experiments())
    yield


app = FastAPI(
    title="Open Landing Builder — Advertorials, Split Tests & Heatmaps",
    version=__version__,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Health & Dashboard Overview ─────────────────────────────────────────

@app.get("/api/health")
def api_health() -> dict[str, Any]:
    s = get_settings()
    demo_flag = db.is_demo_data() and not s.has_live_integrations
    mode = "live" if s.has_live_integrations else "demo"
    return {
        "status": "ok",
        "version": __version__,
        "mode": mode,
        "demo_data": demo_flag,
        "brand_name": s.default_brand_name,
        "public_base_url": s.public_base_url,
        "counts": {
            "pages": db.count_rows("pages"),
            "experiments": db.count_rows("experiments"),
            "replays": db.count_rows("rrweb_sessions"),
            "events": db.count_rows("events"),
            "snapshots": db.count_rows("snapshots"),
        },
        "integrations": get_integrations_status(s),
    }


@app.get("/api/dashboard/overview")
def api_dashboard_overview() -> dict[str, Any]:
    pages = db.list_pages()
    experiments = db.list_experiments()
    replays = db.list_rrweb_sessions()
    snapshots = db.list_snapshots()

    total_visitors = 0
    total_clicks = 0
    total_orders = 0
    total_revenue = 0.0
    exp_summaries: list[dict[str, Any]] = []
    daily_rollup: dict[str, dict[str, Any]] = {}

    for exp in experiments:
        report = _compute_experiment_report(exp)
        exp_vis = sum(v["visitors"] for v in report["variants"])
        exp_orders = sum(v["orders"] for v in report["variants"])
        exp_clicks = sum(v["cta_clicks"] for v in report["variants"])
        exp_rev = sum(v["revenue"] for v in report["variants"])
        total_visitors += exp_vis
        total_clicks += exp_clicks
        total_orders += exp_orders
        total_revenue += exp_rev

        challengers = [v for v in report["variants"] if not v["is_control"]]
        top_challenger = max(challengers, key=lambda v: v["prob_to_beat_control_pct"]) if challengers else None

        exp_summaries.append(
            {
                "id": exp["id"],
                "name": exp["name"],
                "page_slug": exp["page_slug"],
                "status": exp["status"],
                "days_running": report["days_running"],
                "total_visitors": exp_vis,
                "total_orders": exp_orders,
                "total_revenue": round(exp_rev, 2),
                "top_variant_name": top_challenger["name"] if top_challenger else "Control",
                "prob_to_beat_control_pct": top_challenger["prob_to_beat_control_pct"] if top_challenger else 50.0,
                "relative_lift_pct": top_challenger["relative_lift_pct"] if top_challenger else 0.0,
                "recommendation": report["recommendation"]["action"],
                "recommendation_headline": report["recommendation"]["headline"],
            }
        )

        for row in db.get_experiment_daily_metrics(exp["id"]):
            d = row["day"]
            bucket = daily_rollup.setdefault(d, {"day": d, "visitors": 0, "clicks": 0, "orders": 0, "revenue": 0.0})
            bucket["visitors"] += int(row["visitors"])
            bucket["clicks"] += int(row["cta_clicks"])
            bucket["orders"] += int(row["orders"])
            bucket["revenue"] = round(bucket["revenue"] + float(row["revenue"]), 2)

    daily_series = []
    for d in sorted(daily_rollup.keys()):
        b = daily_rollup[d]
        b["cvr_pct"] = round((b["orders"] / b["visitors"] * 100.0) if b["visitors"] > 0 else 0.0, 2)
        b["rpv"] = round((b["revenue"] / b["visitors"]) if b["visitors"] > 0 else 0.0, 2)
        daily_series.append(b)

    return {
        "kpis": {
            "total_visitors": total_visitors,
            "total_cta_clicks": total_clicks,
            "ctr_pct": round((total_clicks / total_visitors * 100.0) if total_visitors > 0 else 0.0, 2),
            "total_orders": total_orders,
            "conversion_rate_pct": round((total_orders / total_visitors * 100.0) if total_visitors > 0 else 0.0, 2),
            "total_revenue": round(total_revenue, 2),
            "rpv": round((total_revenue / total_visitors) if total_visitors > 0 else 0.0, 2),
            "published_pages": sum(1 for p in pages if p["status"] == "published"),
            "total_pages": len(pages),
            "running_experiments": sum(1 for e in experiments if e["status"] == "running"),
            "recorded_sessions": len(replays),
            "saved_snapshots": len(snapshots),
        },
        "experiments": exp_summaries,
        "daily_series": daily_series,
    }


# ── Pages & Templates ───────────────────────────────────────────────────

@app.get("/api/pages/templates")
def api_page_templates() -> list[dict[str, Any]]:
    return get_page_templates()


@app.get("/api/pages/export.csv")
def api_pages_export_csv() -> StreamingResponse:
    pages = db.list_pages()
    rows = [
        {
            "id": p["id"],
            "slug": p["slug"],
            "title": p["title"],
            "template_type": p["template_type"],
            "brand_name": p["brand_name"],
            "status": p["status"],
            "shopify_url": p["shopify_url"],
            "utm_campaign": p["utm_campaign"],
            "variant_count": max(1, len(p.get("variants_data") or {})),
            "updated_at": p["updated_at"],
        }
        for p in pages
    ]
    return _csv_response(
        "landing_pages.csv",
        ["id", "slug", "title", "template_type", "brand_name", "status", "shopify_url", "utm_campaign", "variant_count", "updated_at"],
        rows,
    )


@app.get("/api/pages")
def api_list_pages() -> list[dict[str, Any]]:
    pages = db.list_pages()
    exps = db.list_experiments()
    exp_by_page = {e["page_id"]: e for e in exps if e["status"] == "running"}
    for p in pages:
        exp = exp_by_page.get(p["id"])
        p["active_experiment_id"] = exp["id"] if exp else None
        p["active_experiment_name"] = exp["name"] if exp else None
        p["block_count"] = len((p.get("puck_data") or {}).get("content") or [])
    return pages


@app.get("/api/pages/{page_id}")
def api_get_page(page_id: str) -> dict[str, Any]:
    page = db.get_page(page_id)
    if not page:
        raise HTTPException(status_code=404, detail="Page not found")
    return page


@app.post("/api/pages", status_code=201)
def api_create_page(payload: PageCreate) -> dict[str, Any]:
    slug = payload.slug.strip().lower().replace(" ", "-")
    if db.get_page_by_slug(slug):
        raise HTTPException(status_code=409, detail=f"Slug '{slug}' already exists")

    data = payload.model_dump()
    data["slug"] = slug
    # Hydrate from starter template if puck_data has no blocks
    if not (data.get("puck_data") or {}).get("content"):
        tpls = {t["id"]: t for t in get_page_templates()}
        tpl = tpls.get(data["template_type"], tpls["advertorial"])
        data["puck_data"] = tpl["puck_data"]
        if not data.get("theme"):
            data["theme"] = tpl["theme"]
    if not data.get("variants_data"):
        data["variants_data"] = {"control": data["puck_data"]}
    return db.create_page(data)


@app.put("/api/pages/{page_id}")
def api_update_page(page_id: str, payload: PageUpdate) -> dict[str, Any]:
    existing = db.get_page(page_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Page not found")
    updates = payload.model_dump(exclude_none=True)
    if "slug" in updates:
        slug_owner = db.get_page_by_slug(updates["slug"])
        if slug_owner and slug_owner["id"] != page_id:
            raise HTTPException(status_code=409, detail=f"Slug '{updates['slug']}' already exists")
    updated = db.update_page(page_id, updates)
    if not updated:
        raise HTTPException(status_code=404, detail="Page not found")
    return updated


@app.post("/api/pages/{page_id}/publish")
def api_publish_page(page_id: str) -> dict[str, Any]:
    updated = db.update_page(page_id, {"status": "published"})
    if not updated:
        raise HTTPException(status_code=404, detail="Page not found")
    return updated


@app.post("/api/pages/{page_id}/unpublish")
def api_unpublish_page(page_id: str) -> dict[str, Any]:
    updated = db.update_page(page_id, {"status": "draft"})
    if not updated:
        raise HTTPException(status_code=404, detail="Page not found")
    return updated


@app.delete("/api/pages/{page_id}")
def api_delete_page(page_id: str) -> dict[str, Any]:
    if not db.delete_page(page_id):
        raise HTTPException(status_code=404, detail="Page not found")
    sync_flags_yaml(db.list_experiments())
    return {"deleted": True, "id": page_id}


# ── Experiments & Bayesian Stats ────────────────────────────────────────

@app.get("/api/experiments/flags.yaml", response_class=PlainTextResponse)
def api_flags_yaml() -> str:
    sync_flags_yaml(db.list_experiments())
    return read_flags_yaml()


@app.get("/api/experiments/export.csv")
def api_experiments_export_csv() -> StreamingResponse:
    rows: list[dict[str, Any]] = []
    for exp in db.list_experiments():
        rep = _compute_experiment_report(exp)
        for v in rep["variants"]:
            rows.append(
                {
                    "experiment_id": exp["id"],
                    "experiment_name": exp["name"],
                    "page_slug": exp["page_slug"],
                    "status": exp["status"],
                    "days_running": rep["days_running"],
                    "variant_id": v["variant_id"],
                    "variant_name": v["name"],
                    "is_control": v["is_control"],
                    "weight_pct": v["weight"],
                    "visitors": v["visitors"],
                    "cta_clicks": v["cta_clicks"],
                    "ctr_pct": v["ctr_pct"],
                    "orders": v["orders"],
                    "conversion_rate_pct": v["conversion_rate_pct"],
                    "revenue": v["revenue"],
                    "aov": v["aov"],
                    "rpv": v["rpv"],
                    "relative_lift_pct": v["relative_lift_pct"],
                    "prob_to_beat_control_pct": v["prob_to_beat_control_pct"],
                    "expected_loss_pct": v["expected_loss_pct"],
                    "ci_95_low_pct": v["ci_95_low_pct"],
                    "ci_95_high_pct": v["ci_95_high_pct"],
                    "recommendation": rep["recommendation"]["headline"],
                }
            )
    return _csv_response(
        "experiments_bayesian_results.csv",
        [
            "experiment_id",
            "experiment_name",
            "page_slug",
            "status",
            "days_running",
            "variant_id",
            "variant_name",
            "is_control",
            "weight_pct",
            "visitors",
            "cta_clicks",
            "ctr_pct",
            "orders",
            "conversion_rate_pct",
            "revenue",
            "aov",
            "rpv",
            "relative_lift_pct",
            "prob_to_beat_control_pct",
            "expected_loss_pct",
            "ci_95_low_pct",
            "ci_95_high_pct",
            "recommendation",
        ],
        rows,
    )


@app.get("/api/experiments")
def api_list_experiments() -> list[dict[str, Any]]:
    results = []
    for exp in db.list_experiments():
        rep = _compute_experiment_report(exp)
        results.append(
            {
                **exp,
                "days_running": rep["days_running"],
                "variants_stats": rep["variants"],
                "recommendation": rep["recommendation"],
            }
        )
    return results


@app.get("/api/experiments/{exp_id}/stats")
def api_experiment_stats(exp_id: str) -> dict[str, Any]:
    exp = db.get_experiment(exp_id)
    if not exp:
        raise HTTPException(status_code=404, detail="Experiment not found")
    return _compute_experiment_report(exp)


@app.post("/api/experiments", status_code=201)
def api_create_experiment(payload: ExperimentCreate) -> dict[str, Any]:
    page = db.get_page(payload.page_id)
    if not page:
        raise HTTPException(status_code=404, detail="Page not found")
    if db.get_experiment_by_flag_key(payload.flag_key):
        raise HTTPException(status_code=409, detail=f"Flag key '{payload.flag_key}' already exists")
    data = payload.model_dump()
    exp = db.create_experiment(data)
    # Ensure each variant exists in the page's variants_data
    variants_data = dict(page.get("variants_data") or {})
    changed = False
    for v in exp["variants"]:
        if v["variant_id"] not in variants_data:
            variants_data[v["variant_id"]] = page["puck_data"]
            changed = True
    if changed:
        db.update_page(page["id"], {"variants_data": variants_data})
    sync_flags_yaml(db.list_experiments())
    rep = _compute_experiment_report(exp)
    return {
        **exp,
        "days_running": rep["days_running"],
        "variants_stats": rep["variants"],
        "recommendation": rep["recommendation"],
    }


@app.put("/api/experiments/{exp_id}")
def api_update_experiment(exp_id: str, payload: ExperimentUpdate) -> dict[str, Any]:
    updated = db.update_experiment(exp_id, payload.model_dump(exclude_none=True))
    if not updated:
        raise HTTPException(status_code=404, detail="Experiment not found")
    sync_flags_yaml(db.list_experiments())
    rep = _compute_experiment_report(updated)
    return {
        **updated,
        "days_running": rep["days_running"],
        "variants_stats": rep["variants"],
        "recommendation": rep["recommendation"],
    }


@app.delete("/api/experiments/{exp_id}")
def api_delete_experiment(exp_id: str) -> dict[str, Any]:
    if not db.delete_experiment(exp_id):
        raise HTTPException(status_code=404, detail="Experiment not found")
    sync_flags_yaml(db.list_experiments())
    return {"deleted": True, "id": exp_id}


@app.post("/api/experiments/sync-shopify")
async def api_sync_shopify_orders(days: int = Query(default=30, ge=1, le=90)) -> dict[str, Any]:
    res = await fetch_shopify_orders_by_utm(days=days)
    if res["status"] == "error":
        raise HTTPException(status_code=502, detail=res.get("reason", "Shopify sync failed"))
    if res["status"] != "ok":
        return res

    # Join attributed orders by page utm_campaign + variant_id
    pages = {p["utm_campaign"]: p for p in db.list_pages() if p.get("utm_campaign")}
    exps_by_page = {e["page_id"]: e for e in db.list_experiments()}
    matched_rows = 0
    for item in res["attributed"]:
        page = pages.get(item["utm_campaign"])
        if not page:
            continue
        exp = exps_by_page.get(page["id"])
        if not exp:
            continue
        db.upsert_daily_metric(
            exp_id=exp["id"],
            variant_id=item["variant_id"],
            day=item["day"],
            orders=item["orders"],
            revenue=item["revenue"],
            preserve_traffic=True,
        )
        matched_rows += 1
    return {**res, "matched_experiment_rows": matched_rows}


# ── rrweb Session Recordings ────────────────────────────────────────────

@app.post("/api/rrweb")
def api_ingest_rrweb(payload: RrwebBatchIn) -> dict[str, Any]:
    if not payload.session_id.strip():
        raise HTTPException(status_code=400, detail="session_id is required")
    page_id = payload.page_id
    if not page_id and payload.slug:
        p = db.get_page_by_slug(payload.slug)
        if p:
            page_id = p["id"]
    try:
        path, total_events, dur_ms = append_rrweb_events(payload.session_id, payload.events)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    rec = db.upsert_rrweb_session(
        {
            "session_id": payload.session_id,
            "page_id": page_id,
            "slug": payload.slug,
            "variant_id": payload.variant_id or "control",
            "device": payload.device,
            "viewport_w": payload.viewport_w,
            "viewport_h": payload.viewport_h,
            "duration_ms": dur_ms,
            "event_count": total_events,
            "max_scroll_pct": payload.max_scroll_pct,
            "clicked_cta": payload.clicked_cta,
            "storage_path": str(path),
        }
    )
    return {"status": "ok", "session": rec}


@app.get("/api/replays/export.csv")
def api_replays_export_csv() -> StreamingResponse:
    sessions = db.list_rrweb_sessions()
    return _csv_response(
        "session_replays.csv",
        [
            "session_id",
            "page_title",
            "slug",
            "variant_id",
            "device",
            "viewport_w",
            "viewport_h",
            "duration_ms",
            "event_count",
            "max_scroll_pct",
            "clicked_cta",
            "created_at",
        ],
        sessions,
    )


@app.get("/api/replays")
def api_list_replays(page_id: str | None = None, variant_id: str | None = None) -> list[dict[str, Any]]:
    return db.list_rrweb_sessions(page_id=page_id, variant_id=variant_id)


@app.get("/api/replays/{session_id}")
def api_get_replay(session_id: str) -> dict[str, Any]:
    rec = db.get_rrweb_session(session_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Session replay not found")
    events = read_rrweb_events(session_id)
    return {**rec, "events": events}


@app.delete("/api/replays/{session_id}")
def api_delete_replay(session_id: str) -> dict[str, Any]:
    if not db.delete_rrweb_session(session_id):
        raise HTTPException(status_code=404, detail="Session replay not found")
    p = recording_path(session_id)
    if p.exists():
        p.unlink(missing_ok=True)
    return {"deleted": True, "session_id": session_id}


# ── Events & Click Heatmaps ─────────────────────────────────────────────

@app.post("/api/events")
async def api_ingest_event(payload: EventIn, request: Request) -> dict[str, Any]:
    data = payload.model_dump()
    if not data.get("page_id") and data.get("slug"):
        p = db.get_page_by_slug(data["slug"])
        if p:
            data["page_id"] = p["id"]
    ev_id = db.insert_event(data)

    # Also roll live views & CTA clicks into today's running experiment row
    if data.get("page_id") and data["event_type"] in ("view", "cta_click"):
        exp = db.get_active_experiment_for_page(data["page_id"])
        if exp:
            today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
            db.upsert_daily_metric(
                exp_id=exp["id"],
                variant_id=data.get("variant_id") or "control",
                day=today,
                visitors=1 if data["event_type"] == "view" else 0,
                cta_clicks=1 if data["event_type"] == "cta_click" else 0,
                increment=True,
            )

    # Forward to Umami when configured
    if data.get("slug") and data["event_type"] in ("view", "cta_click", "scroll_depth"):
        await send_umami_event(
            slug=data["slug"],
            event_name=data["event_type"],
            variant_id=data.get("variant_id") or "control",
            extra_data={"scroll_pct": data.get("scroll_pct")} if data.get("scroll_pct") else None,
            user_agent=request.headers.get("user-agent", "OpenLandingBuilder/1.0"),
        )

    return {"status": "ok", "id": ev_id}


def _aggregate_heatmap(page_id: str, variant_id: str | None = None) -> dict[str, Any]:
    events = db.query_heatmap_events(page_id=page_id, variant_id=variant_id)
    click_points: list[dict[str, Any]] = []
    element_counter: Counter[tuple[str, str, str]] = Counter()
    scroll_sessions: dict[int, set[str]] = defaultdict(set)
    view_sessions: set[str] = set()
    cta_clicks = 0

    for ev in events:
        et = ev["event_type"]
        sid = ev["session_id"] or ev["id"]
        if et == "view":
            view_sessions.add(sid)
        elif et == "scroll_depth" and ev["scroll_pct"] is not None:
            milestone = int(ev["scroll_pct"])
            scroll_sessions[milestone].add(sid)
        elif et in ("click", "cta_click") and ev["x_pct"] is not None and ev["y_pct"] is not None:
            is_cta = et == "cta_click"
            if is_cta:
                cta_clicks += 1
            click_points.append(
                {
                    "x_pct": float(ev["x_pct"]),
                    "y_pct": float(ev["y_pct"]),
                    "is_cta": is_cta,
                    "variant_id": ev["variant_id"],
                    "selector": ev["element_selector"],
                    "text": ev["element_text"],
                }
            )
            element_counter[(ev["element_selector"] or "unknown", ev["element_text"] or "(unnamed)", et)] += 1

    total_clicks = len(click_points)
    top_elements = [
        {
            "selector": sel,
            "element_text": txt,
            "event_type": etype,
            "clicks": cnt,
            "share_pct": round((cnt / total_clicks * 100.0) if total_clicks > 0 else 0.0, 1),
        }
        for (sel, txt, etype), cnt in element_counter.most_common(25)
    ]

    base_views = max(len(view_sessions), len(scroll_sessions.get(25, set())), 1)
    scroll_funnel = [
        {
            "milestone": f"{m}%",
            "pct_of_visitors": round(min(100.0, (len(scroll_sessions.get(m, set())) / base_views) * 100.0), 1),
            "sessions": len(scroll_sessions.get(m, set())),
        }
        for m in (25, 50, 75, 100)
    ]

    avg_scroll = 0.0
    if scroll_funnel:
        avg_scroll = round(sum(s["pct_of_visitors"] for s in scroll_funnel) / 4.0, 1)

    return {
        "page_id": page_id,
        "variant_id": variant_id or "all",
        "summary": {
            "total_clicks": total_clicks,
            "cta_clicks": cta_clicks,
            "cta_share_pct": round((cta_clicks / total_clicks * 100.0) if total_clicks > 0 else 0.0, 1),
            "avg_scroll_engagement_pct": avg_scroll,
            "top_element": top_elements[0]["element_text"] if top_elements else "No clicks yet",
        },
        "points": click_points,
        "top_elements": top_elements,
        "scroll_funnel": scroll_funnel,
    }


@app.get("/api/heatmap/export.csv")
def api_heatmap_export_csv(page_id: str, variant_id: str | None = None) -> StreamingResponse:
    page = db.get_page(page_id)
    if not page:
        raise HTTPException(status_code=404, detail="Page not found")
    safe_name = "".join(c for c in page_id if c.isalnum() or c in ("-", "_")) or "page"
    data = _aggregate_heatmap(page_id=page_id, variant_id=variant_id)
    return _csv_response(
        f"heatmap_{safe_name}.csv",
        ["selector", "element_text", "event_type", "clicks", "share_pct"],
        data["top_elements"],
    )


@app.get("/api/heatmap")
def api_get_heatmap(page_id: str, variant_id: str | None = None) -> dict[str, Any]:
    page = db.get_page(page_id)
    if not page:
        raise HTTPException(status_code=404, detail="Page not found")
    data = _aggregate_heatmap(page_id=page_id, variant_id=variant_id)
    data["page_slug"] = page["slug"]
    data["page_title"] = page["title"]
    data["variants"] = list((page.get("variants_data") or {"control": {}}).keys())
    return data


# ── Reference Snapshots (Monolith / Fallback) ───────────────────────────

@app.get("/api/snapshots/export.csv")
def api_snapshots_export_csv() -> StreamingResponse:
    snaps = db.list_snapshots()
    return _csv_response(
        "reference_snapshots.csv",
        ["id", "title", "source_url", "method", "size_bytes", "notes", "created_at"],
        snaps,
    )


@app.get("/api/snapshots")
def api_list_snapshots() -> list[dict[str, Any]]:
    return db.list_snapshots()


@app.post("/api/snapshots", status_code=201)
async def api_create_snapshot(payload: SnapshotCreate) -> dict[str, Any]:
    snap_id = db.new_id("snap")
    out_path = snapshot_path(snap_id)
    try:
        meta = await capture_snapshot(payload.url, out_path, title_override=payload.title)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Snapshot capture failed: {exc}") from exc

    return db.create_snapshot_record(
        {
            "id": snap_id,
            "title": meta["title"],
            "source_url": meta["source_url"],
            "method": meta["method"],
            "size_bytes": meta["size_bytes"],
            "notes": payload.notes,
            "storage_path": meta["storage_path"],
        }
    )


@app.get("/api/snapshots/{snap_id}/html", response_class=HTMLResponse)
def api_snapshot_html(snap_id: str) -> HTMLResponse:
    snap = db.get_snapshot(snap_id)
    if not snap:
        raise HTTPException(status_code=404, detail="Snapshot not found")
    p = Path(snap["storage_path"])
    if not p.exists():
        p = snapshot_path(snap_id)
    if not p.exists():
        raise HTTPException(status_code=404, detail="Snapshot HTML file missing")
    return HTMLResponse(
        content=p.read_text(encoding="utf-8", errors="ignore"),
        headers={"Content-Security-Policy": "sandbox allow-same-origin; script-src 'none'"},
    )


@app.delete("/api/snapshots/{snap_id}")
def api_delete_snapshot(snap_id: str) -> dict[str, Any]:
    snap = db.get_snapshot(snap_id)
    if not snap:
        raise HTTPException(status_code=404, detail="Snapshot not found")
    db.delete_snapshot(snap_id)
    p = Path(snap["storage_path"])
    if not p.exists():
        try:
            p = snapshot_path(snap_id)
        except ValueError:
            p = Path("")
    if p.exists() and p.is_file():
        p.unlink(missing_ok=True)
    return {"deleted": True, "id": snap_id}


# ── UTM CTA Link Builder & Settings ─────────────────────────────────────

@app.post("/api/utm/build")
def api_build_utm(payload: UtmBuildRequest) -> dict[str, str]:
    try:
        url = build_cta_url(
            base_url=payload.base_url,
            utm_source=payload.utm_source,
            utm_medium=payload.utm_medium,
            utm_campaign=payload.utm_campaign,
            utm_content=payload.utm_content or payload.variant_id,
            utm_term=payload.utm_term,
            variant_id=payload.variant_id,
            page_slug=payload.page_slug,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"url": url}


@app.get("/api/settings")
def api_get_settings() -> dict[str, Any]:
    s = get_settings()
    return {
        "mode": "live" if s.has_live_integrations else "demo",
        "demo_data": db.is_demo_data() and not s.has_live_integrations,
        "env": read_masked_env(),
        "integrations": get_integrations_status(s),
    }


@app.put("/api/settings")
def api_put_settings(payload: SettingsUpdate) -> dict[str, Any]:
    try:
        masked = save_env_updates(payload.values)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    s = get_settings()
    return {
        "status": "saved",
        "mode": "live" if s.has_live_integrations else "demo",
        "demo_data": db.is_demo_data() and not s.has_live_integrations,
        "env": masked,
        "integrations": get_integrations_status(s),
    }


@app.post("/api/settings/reset-demo")
def api_reset_demo() -> dict[str, Any]:
    res = seed_demo_data(force=True)
    return {"status": "ok", **res}


# ── Public Landing Page Renderer (/p/:slug) ─────────────────────────────

@app.get("/p/{slug}", response_class=HTMLResponse)
async def public_landing_page(
    slug: str,
    request: Request,
    variant: str | None = Query(default=None),
    heatmap_preview: bool = Query(default=False),
    preview: bool = Query(default=False),
) -> HTMLResponse:
    page = db.get_page_by_slug(slug.strip().lower())
    if not page:
        raise HTTPException(status_code=404, detail="Landing page not found")
    is_preview = heatmap_preview or preview
    if page["status"] != "published" and not is_preview:
        raise HTTPException(status_code=404, detail="Landing page is currently unpublished")

    exp = db.get_active_experiment_for_page(page["id"])
    visitor_cookie_name = "flb_vid"
    visitor_id = request.cookies.get(visitor_cookie_name) or f"v_{uuid.uuid4().hex[:14]}"
    variant_cookie_name = f"flb_var_{page['slug']}"
    sticky_variant = request.cookies.get(variant_cookie_name)

    assigned_variant = "control"
    assignment_source = "direct"
    experiment_id = exp["id"] if exp else None

    if exp:
        assignment = await assign_variant(
            flag_key=exp["flag_key"],
            visitor_id=visitor_id,
            sticky_cookie_value=sticky_variant,
            valid_variants=exp["variants"],
            forced_variant=variant,
        )
        assigned_variant = assignment["variant_id"]
        assignment_source = assignment["source"]
    elif variant:
        assigned_variant = variant
        assignment_source = "preview-override"

    html_doc = render_public_page_html(
        page=page,
        variant_id=assigned_variant,
        experiment_id=experiment_id,
        assignment_source=assignment_source,
        preview_mode=is_preview,
    )
    resp = HTMLResponse(content=html_doc)
    resp.headers["X-FLB-Variant"] = assigned_variant
    resp.headers["X-FLB-Assignment-Source"] = assignment_source
    if not is_preview:
        resp.set_cookie(visitor_cookie_name, visitor_id, max_age=60 * 60 * 24 * 90, samesite="lax")
        if not variant:
            resp.set_cookie(variant_cookie_name, assigned_variant, max_age=60 * 60 * 24 * 30, samesite="lax")
    return resp


# ── Static Frontend SPA Serving (./web/dist) ────────────────────────────

@app.get("/tracker.js")
def serve_tracker_js():
    tracker_file = WEB_DIST_DIR / "tracker.js"
    if tracker_file.exists():
        return FileResponse(tracker_file, media_type="application/javascript")
    return PlainTextResponse("// rrweb tracker bundle not built yet\n", media_type="application/javascript")


if (WEB_DIST_DIR / "assets").exists():
    app.mount("/assets", StaticFiles(directory=str(WEB_DIST_DIR / "assets")), name="assets")


@app.get("/{full_path:path}")
def spa_fallback(full_path: str):
    if full_path.startswith("api/"):
        return JSONResponse({"detail": "API route not found"}, status_code=404)
    if full_path and WEB_DIST_DIR.exists():
        dist_root = WEB_DIST_DIR.resolve()
        candidate = (dist_root / full_path).resolve()
        if candidate.is_relative_to(dist_root) and candidate.exists() and candidate.is_file():
            return FileResponse(candidate)
    index_file = WEB_DIST_DIR / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return HTMLResponse(
        "<h1>Open Landing Builder</h1><p>Frontend not built yet. Run <code>cd web && npm install && npm run build</code>.</p>",
        status_code=200,
    )
