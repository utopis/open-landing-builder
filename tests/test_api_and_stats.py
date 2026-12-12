"""End-to-end API, Bayesian stats, UTM builder, variant assignment, and CSV export tests."""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import db
from app.adapters.flags import assign_variant, evaluate_local_goff_yaml, sync_flags_yaml
from app.main import app
from app.seed import seed_demo_data
from app.stats.bayesian import analyze_bayesian_experiment
from app.utils.utm import build_cta_url


@pytest.fixture(scope="module")
def client() -> TestClient:
    seed_demo_data(force=True)
    with TestClient(app) as c:
        yield c


def test_health_endpoint_demo_mode(client: TestClient):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["mode"] in ("demo", "live")
    assert body["counts"]["pages"] >= 4
    assert body["counts"]["experiments"] >= 3
    assert body["counts"]["replays"] >= 6
    assert body["counts"]["snapshots"] >= 2
    assert isinstance(body["integrations"], list)
    ids = {i["id"] for i in body["integrations"]}
    assert {"goff", "featbit", "umami", "clarity", "shopify", "monolith", "r2"}.issubset(ids)


def test_dashboard_and_seeded_collections(client: TestClient):
    ov = client.get("/api/dashboard/overview")
    assert ov.status_code == 200
    kpis = ov.json()["kpis"]
    assert kpis["total_visitors"] > 10_000
    assert kpis["total_revenue"] > 50_000
    assert kpis["published_pages"] == 4

    pages = client.get("/api/pages").json()
    assert len(pages) == 4

    exps = client.get("/api/experiments").json()
    assert len(exps) == 3
    actions = {e["recommendation"]["action"] for e in exps}
    assert "call_winner" in actions
    assert "keep_control" in actions

    replays = client.get("/api/replays").json()
    assert len(replays) >= 6
    detail = client.get(f"/api/replays/{replays[0]['session_id']}").json()
    assert len(detail["events"]) >= 4

    hm = client.get(f"/api/heatmap?page_id={pages[0]['id']}").json()
    assert hm["summary"]["total_clicks"] > 100
    assert len(hm["scroll_funnel"]) == 4

    snaps = client.get("/api/snapshots").json()
    assert len(snaps) >= 2
    snap_html = client.get(f"/api/snapshots/{snaps[0]['id']}/html")
    assert snap_html.status_code == 200
    assert "STRUCTURE STUDY ONLY" in snap_html.text


def test_public_page_renderer_and_sticky_variant(client: TestClient):
    r1 = client.get("/p/7-reasons-waterproof-gold")
    assert r1.status_code == 200
    assert "utm_content=" in r1.text
    assert "flb_variant=" in r1.text
    assigned = r1.headers.get("X-FLB-Variant")
    assert assigned in ("control", "founder-hook")

    # Second request with sticky cookie must preserve variant
    r2 = client.get(
        "/p/7-reasons-waterproof-gold",
        cookies={"flb_var_7-reasons-waterproof-gold": "founder-hook"},
    )
    assert r2.status_code == 200
    assert r2.headers.get("X-FLB-Variant") == "founder-hook"
    assert r2.headers.get("X-FLB-Assignment-Source") == "sticky-cookie"


def test_csv_exports(client: TestClient):
    pages = client.get("/api/pages").json()
    endpoints = [
        "/api/pages/export.csv",
        "/api/experiments/export.csv",
        "/api/replays/export.csv",
        f"/api/heatmap/export.csv?page_id={pages[0]['id']}",
        "/api/snapshots/export.csv",
    ]
    for ep in endpoints:
        resp = client.get(ep)
        assert resp.status_code == 200, f"Failed CSV export {ep}"
        assert "text/csv" in resp.headers.get("content-type", "")
        lines = [ln for ln in resp.text.splitlines() if ln.strip()]
        assert len(lines) >= 2, f"Expected header + data rows in {ep}"


def test_page_crud_publish_and_tracking_ingest(client: TestClient):
    created = client.post(
        "/api/pages",
        json={
            "slug": "pytest-temp-offer",
            "title": "Pytest Waterproof Offer",
            "template_type": "listicle",
            "shopify_url": "https://aurelia-shine.myshopify.com/products/test-chain",
        },
    )
    assert created.status_code == 201
    page = created.json()
    assert page["status"] == "draft"
    assert len(page["puck_data"]["content"]) >= 5

    pub = client.post(f"/api/pages/{page['id']}/publish")
    assert pub.status_code == 200
    assert pub.json()["status"] == "published"

    # Ingest rrweb batch and click event
    rr = client.post(
        "/api/rrweb",
        json={
            "session_id": "sess_pytest_01",
            "page_id": page["id"],
            "slug": page["slug"],
            "variant_id": "control",
            "events": [
                {"type": 4, "data": {"width": 1280, "height": 800}, "timestamp": 1000},
                {"type": 2, "data": {"node": {"type": 0, "id": 1, "childNodes": []}}, "timestamp": 2500},
            ],
            "clicked_cta": True,
            "max_scroll_pct": 75,
        },
    )
    assert rr.status_code == 200
    assert rr.json()["session"]["event_count"] == 2

    ev = client.post(
        "/api/events",
        json={
            "session_id": "sess_pytest_01",
            "page_id": page["id"],
            "slug": page["slug"],
            "variant_id": "control",
            "event_type": "cta_click",
            "x_pct": 50.0,
            "y_pct": 20.0,
            "element_selector": 'a[data-flb-cta="hero"]',
            "element_text": "Claim Offer",
        },
    )
    assert ev.status_code == 200

    # Clean up test records
    client.delete("/api/replays/sess_pytest_01")
    client.delete(f"/api/pages/{page['id']}")


def test_bayesian_calculations_winner_loser_inconclusive():
    winner_res = analyze_bayesian_experiment(
        [
            {"variant_id": "control", "name": "Control", "is_control": True, "visitors": 5000, "cta_clicks": 1000, "orders": 150, "revenue": 13500.0},
            {"variant_id": "var_b", "name": "Variant B", "is_control": False, "visitors": 5000, "cta_clicks": 1300, "orders": 225, "revenue": 22050.0},
        ],
        days_running=21,
        min_visitors=1000,
        min_days=14,
    )
    assert winner_res["recommendation"]["action"] == "call_winner"
    assert winner_res["recommendation"]["winner_variant_id"] == "var_b"
    var_b = next(v for v in winner_res["variants"] if v["variant_id"] == "var_b")
    assert var_b["prob_to_beat_control_pct"] > 99.0
    assert var_b["relative_lift_pct"] == 50.0
    assert var_b["rpv"] == 4.41
    assert len(winner_res["posterior_curve"]) == 80

    # Guardrail blocks early call when days < min_days
    early_res = analyze_bayesian_experiment(
        [
            {"variant_id": "control", "name": "Control", "is_control": True, "visitors": 5000, "cta_clicks": 1000, "orders": 150, "revenue": 13500.0},
            {"variant_id": "var_b", "name": "Variant B", "is_control": False, "visitors": 5000, "cta_clicks": 1300, "orders": 225, "revenue": 22050.0},
        ],
        days_running=5,
        min_visitors=1000,
        min_days=14,
    )
    assert early_res["recommendation"]["action"] == "keep_running"

    loser_res = analyze_bayesian_experiment(
        [
            {"variant_id": "control", "name": "Control", "is_control": True, "visitors": 5000, "cta_clicks": 1100, "orders": 210, "revenue": 20000.0},
            {"variant_id": "var_bad", "name": "Bad Variant", "is_control": False, "visitors": 5000, "cta_clicks": 800, "orders": 130, "revenue": 11000.0},
        ],
        days_running=20,
        min_visitors=1000,
        min_days=14,
    )
    assert loser_res["recommendation"]["action"] == "keep_control"


def test_utm_builder_and_goff_flag_evaluation(tmp_path: Path):
    url = build_cta_url(
        "https://aurelia-shine.myshopify.com/products/chain?ref=top",
        utm_source="meta",
        utm_medium="paid_social",
        utm_campaign="q4_listicle",
        variant_id="founder-hook",
        page_slug="7-reasons-waterproof-gold",
    )
    assert "utm_source=meta" in url
    assert "utm_campaign=q4_listicle" in url
    assert "utm_content=founder-hook" in url
    assert "flb_variant=founder-hook" in url
    assert "ref=top" in url

    yaml_path = tmp_path / "flags.goff.yaml"
    sync_flags_yaml(
        [
            {
                "id": "exp_t",
                "name": "Test Flag",
                "flag_key": "lp-test-split",
                "page_slug": "test",
                "status": "running",
                "variants": [
                    {"variant_id": "control", "weight": 50.0, "is_control": True},
                    {"variant_id": "challenger", "weight": 50.0, "is_control": False},
                ],
            }
        ],
        path=yaml_path,
    )
    assert yaml_path.exists()
    # Deterministic assignment for same visitor_id
    v1, src1 = evaluate_local_goff_yaml("lp-test-split", "visitor_abc_123", path=yaml_path)
    v2, _ = evaluate_local_goff_yaml("lp-test-split", "visitor_abc_123", path=yaml_path)
    assert v1 == v2
    assert src1 == "local-goff-yaml"

    # Sticky override wins
    res = asyncio.run(
        assign_variant(
            "lp-test-split",
            "visitor_abc_123",
            sticky_cookie_value="challenger",
            valid_variants=[{"variant_id": "control"}, {"variant_id": "challenger"}],
        )
    )
    assert res["variant_id"] == "challenger"
    assert res["source"] == "sticky-cookie"


def test_page_validation_and_duplicate_slug_conflict(client: TestClient):
    # Invalid inputs should return 4xx, never 500
    assert client.post("/api/pages", json={"slug": "../bad", "title": "Bad"}).status_code == 422
    assert client.post("/api/pages", json={"slug": "ok-slug", "title": "   "}).status_code == 422
    assert (
        client.post(
            "/api/pages",
            json={"slug": "ok-slug-2", "title": "Bad Status", "status": "banana"},
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/pages",
            json={"slug": "ok-slug-3", "title": "Bad URL", "shopify_url": "javascript:alert(1)"},
        ).status_code
        == 422
    )

    # Create two temp pages and verify PUT duplicate slug returns 409 instead of 500
    p1 = client.post("/api/pages", json={"slug": "qa-dup-one", "title": "QA One"}).json()
    p2 = client.post("/api/pages", json={"slug": "qa-dup-two", "title": "QA Two"}).json()
    try:
        dup_resp = client.put(f"/api/pages/{p2['id']}", json={"slug": "qa-dup-one"})
        assert dup_resp.status_code == 409
    finally:
        client.delete(f"/api/pages/{p1['id']}")
        client.delete(f"/api/pages/{p2['id']}")


def test_experiment_lifecycle_and_validation(client: TestClient):
    pages = client.get("/api/pages").json()
    page_id = pages[0]["id"]

    # Bad variant configurations return 422
    assert (
        client.post(
            "/api/experiments",
            json={
                "name": "One Variant",
                "page_id": page_id,
                "flag_key": "lp-qa-one-var",
                "variants": [{"variant_id": "control", "name": "Control", "weight": 100, "is_control": True}],
            },
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/experiments",
            json={
                "name": "Duplicate Variant",
                "page_id": page_id,
                "flag_key": "lp-qa-dup-var",
                "variants": [
                    {"variant_id": "control", "name": "Control", "weight": 50, "is_control": True},
                    {"variant_id": "control", "name": "Dup", "weight": 50, "is_control": False},
                ],
            },
        ).status_code
        == 422
    )

    # Full CRUD lifecycle: create -> duplicate flag_key 409 -> pause -> ship winner -> delete
    created = client.post(
        "/api/experiments",
        json={
            "name": "QA Split Lifecycle",
            "page_id": page_id,
            "flag_key": "lp-qa-lifecycle-test",
            "variants": [
                {"variant_id": "control", "name": "Control", "weight": 50, "is_control": True},
                {"variant_id": "var-b", "name": "Variant B", "weight": 50, "is_control": False},
            ],
        },
    )
    assert created.status_code == 201
    exp = created.json()
    assert "recommendation" in exp

    try:
        dup = client.post(
            "/api/experiments",
            json={
                "name": "Duplicate Flag Key",
                "page_id": page_id,
                "flag_key": "lp-qa-lifecycle-test",
                "variants": [
                    {"variant_id": "control", "name": "Control", "weight": 50, "is_control": True},
                    {"variant_id": "var-b", "name": "Variant B", "weight": 50, "is_control": False},
                ],
            },
        )
        assert dup.status_code == 409

        paused = client.put(f"/api/experiments/{exp['id']}", json={"status": "paused"})
        assert paused.status_code == 200
        assert paused.json()["status"] == "paused"

        bad_update = client.put(f"/api/experiments/{exp['id']}", json={"min_visitors": -10})
        assert bad_update.status_code == 422

        # Verify preserve_traffic keeps visitors & cta_clicks when updating Shopify orders/revenue
        db.upsert_daily_metric(
            exp_id=exp["id"],
            variant_id="control",
            day="2026-12-01",
            visitors=250,
            cta_clicks=60,
            orders=5,
            revenue=450.0,
        )
        db.upsert_daily_metric(
            exp_id=exp["id"],
            variant_id="control",
            day="2026-12-01",
            orders=8,
            revenue=720.0,
            preserve_traffic=True,
        )
        rows = db.get_experiment_daily_metrics(exp["id"])
        assert len(rows) == 1
        assert rows[0]["visitors"] == 250
        assert rows[0]["cta_clicks"] == 60
        assert rows[0]["orders"] == 8
        assert rows[0]["revenue"] == 720.0
    finally:
        del_resp = client.delete(f"/api/experiments/{exp['id']}")
        assert del_resp.status_code == 200


def test_events_rrweb_heatmap_utm_snapshot_settings_validation(client: TestClient):
    # Invalid event_type and out-of-range coords
    assert client.post("/api/events", json={"event_type": "invalid_evt"}).status_code == 422
    assert (
        client.post("/api/events", json={"event_type": "click", "x_pct": 150.0, "y_pct": 10.0}).status_code
        == 422
    )

    # Invalid session_id returns 422; malformed timestamps in rrweb events do not crash with 500
    assert client.post("/api/rrweb", json={"session_id": "!!!", "events": []}).status_code == 422
    rr_ok = client.post(
        "/api/rrweb",
        json={
            "session_id": "sess_qa_malformed_ts",
            "slug": "7-reasons-waterproof-gold",
            "events": [{"type": 4, "timestamp": "bad-ts"}, {"type": 2, "timestamp": None}],
        },
    )
    assert rr_ok.status_code == 200
    client.delete("/api/replays/sess_qa_malformed_ts")

    # Heatmap CSV export returns 404 on unknown page_id
    assert client.get("/api/heatmap/export.csv?page_id=pg_does_not_exist").status_code == 404

    # Snapshot SSRF protection rejects localhost
    assert client.post("/api/snapshots", json={"url": "http://127.0.0.1:8107/api/health"}).status_code == 400

    # UTM builder rejects javascript: scheme
    assert client.post("/api/utm/build", json={"base_url": "javascript:alert(1)"}).status_code == 422

    # Settings validation rejects invalid values without corrupting .env or returning 500
    assert (
        client.put("/api/settings", json={"values": {"RRWEB_SAMPLE_RATE": "not-a-float"}}).status_code
        == 400
    )
    assert (
        client.put("/api/settings", json={"values": {"RRWEB_SAMPLE_RATE": "2.5"}}).status_code
        == 400
    )
    assert (
        client.put("/api/settings", json={"values": {"CONSENT_BANNER_ENABLED": "maybe"}}).status_code
        == 400
    )
    assert (
        client.put("/api/settings", json={"values": {"UMAMI_URL": "not-a-valid-url"}}).status_code
        == 400
    )
    # Health must still be 200 after rejected settings writes
    assert client.get("/api/health").status_code == 200


def test_renderer_resists_xss_and_malformed_blocks(client: TestClient):
    created = client.post(
        "/api/pages",
        json={
            "slug": "qa-xss-guard",
            "title": "QA XSS Guard",
            "status": "published",
            "theme": {"accentColor": "red; } body { display: none;"},
            "puck_data": {
                "root": {"props": {}},
                "content": [
                    {
                        "type": "QuizToOffer",
                        "props": {"options": "It's Safe\nOption \"Two\""},
                    },
                    {
                        "type": "ReviewWall",
                        "props": {"reviews": ["not-a-dict", {"headline": "Good", "quote": "Nice", "author": "A"}]},
                    },
                ],
            },
        },
    )
    assert created.status_code == 201
    page = created.json()
    try:
        r = client.get("/p/qa-xss-guard")
        assert r.status_code == 200
        # Malicious CSS color falls back to safe default
        assert "display: none" not in r.text
        assert "--accent: #d97706;" in r.text
        # Quiz option uses safe data attribute instead of inline JS string interpolation
        assert 'data-quiz-option="It&#x27;s Safe"' in r.text
    finally:
        client.delete(f"/api/pages/{page['id']}")


def test_unpublished_draft_not_served_with_variant_only(client: TestClient):
    created = client.post(
        "/api/pages",
        json={
            "slug": "pytest-private-draft",
            "title": "Private Draft",
            "template_type": "listicle",
            "shopify_url": "https://aurelia-shine.myshopify.com/products/test",
        },
    )
    assert created.status_code == 201
    page = created.json()
    assert page["status"] == "draft"
    try:
        assert client.get("/p/pytest-private-draft").status_code == 404
        assert client.get("/p/pytest-private-draft?variant=control").status_code == 404
        assert client.get("/p/pytest-private-draft?preview=1").status_code == 200
        assert client.get("/p/pytest-private-draft?heatmap_preview=1").status_code == 200
    finally:
        client.delete(f"/api/pages/{page['id']}")
