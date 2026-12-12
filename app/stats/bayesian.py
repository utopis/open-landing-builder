"""Bayesian A/B test analytics (Beta-Binomial Monte Carlo, inspired by bakermoran/BayesABTest)."""

from __future__ import annotations

import math
from typing import Any

import numpy as np


def _beta_pdf(x: np.ndarray, a: float, b: float) -> np.ndarray:
    """Compute Beta(a, b) probability density numerically safely using log-gamma."""
    x_clipped = np.clip(x, 1e-9, 1.0 - 1e-9)
    log_norm = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
    log_pdf = log_norm + (a - 1.0) * np.log(x_clipped) + (b - 1.0) * np.log(1.0 - x_clipped)
    return np.exp(log_pdf)


def analyze_bayesian_experiment(
    variants: list[dict[str, Any]],
    days_running: int = 30,
    min_visitors: int = 1000,
    min_days: int = 14,
    prob_threshold: float = 0.95,
    max_expected_loss: float = 0.001,
    n_draws: int = 25_000,
    seed: int = 42,
    alpha_prior: float = 1.0,
    beta_prior: float = 1.0,
) -> dict[str, Any]:
    """Run Beta-Binomial Monte Carlo Bayesian evaluation across experiment variants.

    Each item in `variants` should include:
      variant_id, name, is_control, visitors, cta_clicks, orders, revenue
    """
    if not variants:
        return {
            "variants": [],
            "posterior_curve": [],
            "recommendation": {
                "action": "keep_running",
                "headline": "No variant data yet",
                "reason": "Add variants and send traffic to begin Bayesian analysis.",
                "winner_variant_id": None,
                "guardrails": [],
            },
        }

    rng = np.random.default_rng(seed)

    # Identify control variant
    control = next((v for v in variants if v.get("is_control")), variants[0])
    ctrl_id = control["variant_id"]

    draws_map: dict[str, np.ndarray] = {}
    params_map: dict[str, tuple[float, float]] = {}

    for v in variants:
        vis = max(0, int(v.get("visitors", 0)))
        conv = max(0, min(vis, int(v.get("orders", 0))))
        a = alpha_prior + conv
        b = beta_prior + max(0, vis - conv)
        params_map[v["variant_id"]] = (a, b)
        draws_map[v["variant_id"]] = rng.beta(a, b, size=n_draws)

    ctrl_draws = draws_map[ctrl_id]
    ctrl_vis = max(1, int(control.get("visitors", 0)))
    ctrl_conv = int(control.get("orders", 0))
    ctrl_cr = ctrl_conv / ctrl_vis if int(control.get("visitors", 0)) > 0 else 0.0
    ctrl_rpv = float(control.get("revenue", 0.0)) / ctrl_vis if int(control.get("visitors", 0)) > 0 else 0.0

    # Find best draw at each Monte Carlo sample for multi-variant expected loss
    all_draw_matrix = np.vstack([draws_map[v["variant_id"]] for v in variants])
    max_draws = np.max(all_draw_matrix, axis=0)

    analyzed: list[dict[str, Any]] = []
    for v in variants:
        vid = v["variant_id"]
        vis = int(v.get("visitors", 0))
        clicks = int(v.get("cta_clicks", 0))
        orders = int(v.get("orders", 0))
        rev = float(v.get("revenue", 0.0))
        cr = (orders / vis) if vis > 0 else 0.0
        ctr = (clicks / vis) if vis > 0 else 0.0
        rpv = (rev / vis) if vis > 0 else 0.0
        aov = (rev / orders) if orders > 0 else 0.0

        samples = draws_map[vid]
        ci_low, ci_high = np.quantile(samples, [0.025, 0.975])
        expected_loss = float(np.mean(np.maximum(max_draws - samples, 0.0)))

        if vid == ctrl_id:
            prob_beat = 0.5
            lift_pct = 0.0
            rpv_lift_pct = 0.0
        else:
            prob_beat = float(np.mean(samples > ctrl_draws))
            lift_pct = ((cr - ctrl_cr) / ctrl_cr * 100.0) if ctrl_cr > 0 else 0.0
            rpv_lift_pct = ((rpv - ctrl_rpv) / ctrl_rpv * 100.0) if ctrl_rpv > 0 else 0.0

        analyzed.append(
            {
                "variant_id": vid,
                "name": v.get("name", vid),
                "is_control": bool(v.get("is_control")),
                "weight": float(v.get("weight", 50.0)),
                "visitors": vis,
                "cta_clicks": clicks,
                "ctr_pct": round(ctr * 100.0, 2),
                "orders": orders,
                "conversion_rate_pct": round(cr * 100.0, 2),
                "revenue": round(rev, 2),
                "aov": round(aov, 2),
                "rpv": round(rpv, 2),
                "relative_lift_pct": round(lift_pct, 2),
                "rpv_lift_pct": round(rpv_lift_pct, 2),
                "prob_to_beat_control_pct": round(prob_beat * 100.0, 2),
                "expected_loss_pct": round(expected_loss * 100.0, 4),
                "ci_95_low_pct": round(float(ci_low) * 100.0, 2),
                "ci_95_high_pct": round(float(ci_high) * 100.0, 2),
                "alpha": params_map[vid][0],
                "beta": params_map[vid][1],
            }
        )

    # Generate posterior density curve points across combined 0.5%..99.5% quantile range
    lows = [float(np.quantile(draws_map[v["variant_id"]], 0.002)) for v in variants]
    highs = [float(np.quantile(draws_map[v["variant_id"]], 0.998)) for v in variants]
    x_min = max(0.0001, min(lows) * 0.85)
    x_max = min(0.9999, max(highs) * 1.15)
    if x_max <= x_min:
        x_min, x_max = 0.005, 0.08
    grid = np.linspace(x_min, x_max, 80)

    density_by_vid = {
        v["variant_id"]: _beta_pdf(grid, *params_map[v["variant_id"]])
        for v in variants
    }
    posterior_curve: list[dict[str, Any]] = []
    for idx, x_val in enumerate(grid):
        point: dict[str, Any] = {"rate_pct": round(float(x_val) * 100.0, 3)}
        for v in variants:
            vid = v["variant_id"]
            point[vid] = round(float(density_by_vid[vid][idx]), 3)
        posterior_curve.append(point)

    # Decision engine with guardrails
    challengers = [v for v in analyzed if not v["is_control"]]
    best_challenger = max(challengers, key=lambda item: item["prob_to_beat_control_pct"]) if challengers else None
    min_vis_observed = min((v["visitors"] for v in analyzed), default=0)

    sample_ok = min_vis_observed >= min_visitors
    days_ok = days_running >= min_days

    action = "keep_running"
    headline = "Keep Running — Collecting Signal"
    reason = "Guardrails or probability threshold not yet satisfied."
    winner_id: str | None = None
    prob_ok = False
    loss_ok = False

    if best_challenger:
        best_prob = best_challenger["prob_to_beat_control_pct"] / 100.0
        best_loss = best_challenger["expected_loss_pct"] / 100.0
        prob_ok = best_prob >= prob_threshold
        loss_ok = best_loss <= max_expected_loss

        if sample_ok and days_ok and prob_ok and loss_ok:
            action = "call_winner"
            winner_id = best_challenger["variant_id"]
            headline = f"Call Winner: {best_challenger['name']}"
            reason = (
                f"{best_challenger['name']} has a {best_challenger['prob_to_beat_control_pct']:.1f}% probability "
                f"to beat control (+{best_challenger['relative_lift_pct']:.1f}% CVR lift, "
                f"${best_challenger['rpv']:.2f} vs ${ctrl_rpv:.2f} RPV) with expected loss "
                f"{best_challenger['expected_loss_pct']:.3f}%. Safe to ship 100% traffic."
            )
        elif sample_ok and days_ok and best_prob <= (1.0 - prob_threshold):
            action = "keep_control"
            winner_id = ctrl_id
            headline = "Keep Control — Stop Losing Variant"
            reason = (
                f"{best_challenger['name']} has only a {best_challenger['prob_to_beat_control_pct']:.1f}% probability "
                f"to beat control ({best_challenger['relative_lift_pct']:.1f}% CVR change). "
                "Route 100% of traffic back to Control and test a fresh angle."
            )
        else:
            missing: list[str] = []
            if not sample_ok:
                missing.append(f"need {min_visitors:,} visitors/variant (min observed: {min_vis_observed:,})")
            if not days_ok:
                missing.append(f"need {min_days} days runtime (currently {days_running}d)")
            if not prob_ok and best_prob > (1.0 - prob_threshold):
                missing.append(
                    f"P(beat control) is {best_challenger['prob_to_beat_control_pct']:.1f}% (threshold ≥ {prob_threshold*100:.0f}%)"
                )
            if not loss_ok and prob_ok:
                missing.append(
                    f"expected loss is {best_challenger['expected_loss_pct']:.3f}% (threshold ≤ {max_expected_loss*100:.2f}%)"
                )
            reason = (
                "Not ready to call: " + "; ".join(missing) + "."
                if missing
                else "Continue collecting data to satisfy all decision guardrails."
            )

    guardrails = [
        {
            "id": "min_visitors",
            "label": f"Min {min_visitors:,} visitors / variant",
            "passed": sample_ok,
            "actual": f"{min_vis_observed:,}",
        },
        {
            "id": "min_days",
            "label": f"Min {min_days} days runtime",
            "passed": days_ok,
            "actual": f"{days_running}d",
        },
        {
            "id": "prob_threshold",
            "label": f"P(beat control) ≥ {prob_threshold*100:.0f}% (or ≤ {(1-prob_threshold)*100:.0f}%)",
            "passed": bool(
                best_challenger
                and (
                    best_challenger["prob_to_beat_control_pct"] >= prob_threshold * 100.0
                    or best_challenger["prob_to_beat_control_pct"] <= (1.0 - prob_threshold) * 100.0
                )
            ),
            "actual": f"{best_challenger['prob_to_beat_control_pct']:.1f}%" if best_challenger else "n/a",
        },
        {
            "id": "expected_loss",
            "label": f"Expected loss ≤ {max_expected_loss*100:.2f}%",
            "passed": loss_ok or action == "keep_control",
            "actual": f"{best_challenger['expected_loss_pct']:.3f}%" if best_challenger else "n/a",
        },
    ]

    return {
        "variants": analyzed,
        "posterior_curve": posterior_curve,
        "recommendation": {
            "action": action,
            "headline": headline,
            "reason": reason,
            "winner_variant_id": winner_id,
            "guardrails": guardrails,
        },
    }
