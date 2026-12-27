"""Daily Forward Recommendation Performance Tracker (Diagnostic Layer).

Records immutable per-session prediction snapshots for H=1, 5, 10, 20 and
evaluates realized forward performance using authentic NSE observations,
exact trading-session calendar alignment, IndianEquityCostEngine transaction
costs, and equal-weighted NSE universe benchmarking.

Never modifies existing ML model artifacts, thresholds, or the 601
quarantined legacy outcome records.
"""

from __future__ import annotations

import json
import statistics
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from workers.nse_market.order_cost_model import IndianEquityCostEngine

HORIZONS = (1, 5, 10, 20)
TOP_K_BUCKETS = (5, 10, 15)
IDENTITY_EXCLUSIONS = frozenset(
    {
        "NSE_EQ|INE00HZ01011",
        "NSE_EQ|INE00M901018",
        "NSE_EQ|INE0CJD01029",
    }
)


def _extract_price(bar: dict[str, Any] | None) -> tuple[float | None, str]:
    """Return (price, corporate_action_basis) using adjusted_close when valid, else authentic close."""
    if not isinstance(bar, dict):
        return None, "MISSING_BAR"
    adj = bar.get("adjusted_close")
    if adj is not None:
        try:
            adj_f = float(adj)
            if adj_f > 0:
                return adj_f, "ADJUSTED_CLOSE"
        except (TypeError, ValueError):
            pass
    close = bar.get("close")
    if close is not None:
        try:
            close_f = float(close)
            if close_f > 0:
                return close_f, "UNADJUSTED_CLOSE"
        except (TypeError, ValueError):
            pass
    return None, "MISSING_OR_INVALID_CLOSE"


def _roundtrip_cost_pct(
    instrument_key: str,
    entry_price: float,
    exit_price: float,
    cost_engine: IndianEquityCostEngine,
    notional_inr: float = 100_000.0,
) -> float:
    """Compute realistic round-trip transaction cost percentage using IndianEquityCostEngine."""
    qty = max(1, int(notional_inr // entry_price))
    buy_cost = cost_engine.calculate_order(instrument_key, "BUY", entry_price, qty, apply_dp_charge=False)
    sell_cost = cost_engine.calculate_order(instrument_key, "SELL", exit_price, qty, apply_dp_charge=True)
    total_cost = buy_cost.total_cost + sell_cost.total_cost
    return (total_cost / (entry_price * qty)) * 100.0


def create_immutable_snapshot(
    results_doc: dict[str, Any],
    market_view_doc: dict[str, Any],
    tracking_dir: Path,
    *,
    model_version: str = "alphalens.multi_model_v1",
    config_version: str = "private-v1-release",
) -> dict[str, Any]:
    """Persist an immutable per-session prediction snapshot. Never overwrites existing snapshots."""
    session = str(results_doc.get("as_of_session") or "")
    if not session:
        raise ValueError("SNAPSHOT_AS_OF_SESSION_REQUIRED")

    snapshots_dir = tracking_dir / "snapshots"
    snapshots_dir.mkdir(parents=True, exist_ok=True)
    snap_path = snapshots_dir / f"{session}.json"
    if snap_path.exists():
        existing = json.loads(snap_path.read_text(encoding="utf-8"))
        existing["immutable_preserved"] = True
        return existing

    histories = market_view_doc.get("histories") or {}
    exclusions = sorted(k for k in IDENTITY_EXCLUSIONS if k in histories)
    eligible_count = sum(1 for k in histories if k not in IDENTITY_EXCLUSIONS)

    rankings = results_doc.get("rankings") or {}
    horizons_payload: dict[str, Any] = {}
    for h in HORIZONS:
        h_key = f"Horizon_{h}"
        bucket = rankings.get(h_key) or {}
        top_20 = [dict(item) for item in (bucket.get("top_20") or []) if isinstance(item, dict)]
        research_top_15 = []
        for idx, item in enumerate(top_20[:15], start=1):
            research_top_15.append(
                {
                    "rank": idx,
                    "instrument_key": item.get("instrument_key"),
                    "symbol": item.get("symbol"),
                    "session": item.get("session") or session,
                    "latest_close": item.get("latest_close"),
                    "direction_probability": item.get("direction_probability"),
                    "net_positive_probability": item.get("net_positive_probability"),
                    "expected_return": item.get("expected_return"),
                    "net_expected_return": item.get("net_expected_return"),
                    "risk_adjusted_net_score": item.get("risk_adjusted_net_score"),
                    "model_agreement": item.get("model_agreement"),
                    "models_agreeing": item.get("models_agreeing"),
                    "recommendation_state": item.get("recommendation_state"),
                    "market_regime": item.get("market_regime"),
                    "roundtrip_cost_bps": item.get("roundtrip_cost_bps"),
                }
            )
        buy_only = [
            row for row in research_top_15 if row.get("recommendation_state") == "BUY CANDIDATE"
        ]
        horizons_payload[h_key] = {
            "horizon_sessions": h,
            "market_regime": bucket.get("market_regime"),
            "research_candidates_top_15": research_top_15,
            "buy_only_candidates": buy_only,
        }

    snapshot = {
        "schema": "alphalens.forward_snapshot.v1",
        "session": session,
        "snapshot_timestamp": datetime.now(UTC).isoformat(),
        "model_version": model_version,
        "config_version": config_version,
        "source_provenance": {
            "dataset_id": market_view_doc.get("dataset_id"),
            "latest_observed_session": market_view_doc.get("latest_observed_session"),
            "eligible_universe_count": eligible_count,
            "exclusions": exclusions,
            "results_generated_at": results_doc.get("generated_at"),
        },
        "horizons": horizons_payload,
        "immutable_preserved": False,
    }
    snap_path.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
    return snapshot


def _portfolio_summary(
    rows: list[dict[str, Any]],
    k: int,
    benchmark_gross_pct: float | None,
    benchmark_net_pct: float | None,
) -> dict[str, Any]:
    """Compute equal-weighted portfolio metrics for Top K without padding unavailable/AVOID."""
    subset = rows[:k]
    valid = [r for r in subset if r.get("status") == "EVALUATED"]
    pending = [r for r in subset if r.get("status") == "PENDING"]
    unavailable = [r for r in subset if r.get("status") == "UNAVAILABLE"]

    if not valid:
        return {
            "top_k": k,
            "selected_count": len(subset),
            "valid_count": 0,
            "pending_count": len(pending),
            "unavailable_count": len(unavailable),
            "avg_gross_return_pct": None,
            "avg_net_return_pct": None,
            "median_net_return_pct": None,
            "hit_rate_pct": None,
            "gross_portfolio_return_pct": None,
            "net_portfolio_return_pct": None,
            "benchmark_gross_return_pct": benchmark_gross_pct,
            "benchmark_net_return_pct": benchmark_net_pct,
            "excess_return_pct": None,
        }

    gross_vals = [float(r["gross_return_pct"]) for r in valid]
    net_vals = [float(r["net_return_pct"]) for r in valid]
    avg_gross = round(sum(gross_vals) / len(gross_vals), 4)
    avg_net = round(sum(net_vals) / len(net_vals), 4)
    med_net = round(float(statistics.median(net_vals)), 4)
    hit_rate = round((sum(1 for v in net_vals if v > 0) / len(net_vals)) * 100.0, 2)
    excess = (
        round(avg_net - benchmark_net_pct, 4)
        if benchmark_net_pct is not None
        else None
    )

    return {
        "top_k": k,
        "selected_count": len(subset),
        "valid_count": len(valid),
        "pending_count": len(pending),
        "unavailable_count": len(unavailable),
        "avg_gross_return_pct": avg_gross,
        "avg_net_return_pct": avg_net,
        "median_net_return_pct": med_net,
        "hit_rate_pct": hit_rate,
        "gross_portfolio_return_pct": avg_gross,
        "net_portfolio_return_pct": avg_net,
        "benchmark_gross_return_pct": benchmark_gross_pct,
        "benchmark_net_return_pct": benchmark_net_pct,
        "excess_return_pct": excess,
    }


def _max_drawdown_pct(sequential_returns_pct: list[float]) -> float | None:
    if len(sequential_returns_pct) < 2:
        return None
    equity = 1.0
    peak = 1.0
    max_dd = 0.0
    for r_pct in sequential_returns_pct:
        equity *= 1.0 + (r_pct / 100.0)
        if equity > peak:
            peak = equity
        dd = (peak - equity) / peak
        if dd > max_dd:
            max_dd = dd
    return round(max_dd * 100.0, 4)


def evaluate_snapshots(
    tracking_dir: Path,
    market_view_doc: dict[str, Any],
    *,
    cost_engine: IndianEquityCostEngine | None = None,
) -> dict[str, Any]:
    """Evaluate all immutable snapshots against authentic NSE observations."""
    ce = cost_engine or IndianEquityCostEngine()
    histories = market_view_doc.get("histories") or {}

    # Build authentic trading calendar and exact (key, session) -> price lookup
    price_map: dict[tuple[str, str], tuple[float, str]] = {}
    session_set: set[str] = set()
    for key, bars in histories.items():
        if key in IDENTITY_EXCLUSIONS or not isinstance(bars, list):
            continue
        for bar in bars:
            sess = bar.get("session")
            px, basis = _extract_price(bar)
            if isinstance(sess, str) and px is not None:
                price_map[(key, sess)] = (px, basis)
                session_set.add(sess)

    sessions = sorted(session_set)
    session_idx = {s: i for i, s in enumerate(sessions)}

    snapshots_dir = tracking_dir / "snapshots"
    snapshot_files = sorted(snapshots_dir.glob("*.json")) if snapshots_dir.exists() else []

    seen_outcomes: set[tuple[str, int, str]] = set()
    by_horizon: dict[str, Any] = {}
    history_series: dict[str, list[dict[str, Any]]] = {f"Horizon_{h}": [] for h in HORIZONS}

    for h in HORIZONS:
        h_key = f"Horizon_{h}"
        horizon_snapshots: list[dict[str, Any]] = []

        for sp in snapshot_files:
            snap = json.loads(sp.read_text(encoding="utf-8"))
            sig_sess = str(snap.get("session") or "")
            h_bucket = (snap.get("horizons") or {}).get(h_key) or {}
            res_cands = list(h_bucket.get("research_candidates_top_15") or [])
            buy_cands = list(h_bucket.get("buy_only_candidates") or [])

            entry_i = session_idx.get(sig_sess)
            exit_sess: str | None = None
            if entry_i is not None and (entry_i + h) < len(sessions):
                exit_sess = sessions[entry_i + h]

            # Benchmark: equal-weighted eligible NSE universe over exact same (sig_sess, exit_sess)
            bench_gross_pct: float | None = None
            bench_net_pct: float | None = None
            bench_n = 0
            if exit_sess is not None:
                b_gross: list[float] = []
                b_net: list[float] = []
                for key in histories:
                    if key in IDENTITY_EXCLUSIONS:
                        continue
                    ent = price_map.get((key, sig_sess))
                    ext = price_map.get((key, exit_sess))
                    if ent is None or ext is None:
                        continue
                    g_pct = ((ext[0] - ent[0]) / ent[0]) * 100.0
                    c_pct = _roundtrip_cost_pct(key, ent[0], ext[0], ce)
                    b_gross.append(g_pct)
                    b_net.append(g_pct - c_pct)
                if b_gross:
                    bench_n = len(b_gross)
                    bench_gross_pct = round(sum(b_gross) / bench_n, 4)
                    bench_net_pct = round(sum(b_net) / bench_n, 4)

            def _eval_list(cands: list[dict[str, Any]]) -> list[dict[str, Any]]:
                out: list[dict[str, Any]] = []
                for c in cands:
                    k = str(c.get("instrument_key") or "")
                    dedup_key = (sig_sess, h, k)
                    is_dup = dedup_key in seen_outcomes
                    seen_outcomes.add(dedup_key)

                    ent = price_map.get((k, sig_sess))
                    ent_px = ent[0] if ent else (float(c["latest_close"]) if c.get("latest_close") else None)
                    basis = ent[1] if ent else "SNAPSHOT_CLOSE"

                    if exit_sess is None:
                        out.append(
                            {
                                **c,
                                "signal_session": sig_sess,
                                "exit_session": None,
                                "entry_close": ent_px,
                                "exit_close": None,
                                "gross_return_pct": None,
                                "net_return_pct": None,
                                "transaction_cost_pct": None,
                                "is_positive": None,
                                "outperformed_benchmark": None,
                                "corporate_action_basis": basis,
                                "status": "PENDING",
                                "reason": "AWAITING_FUTURE_TRADING_SESSIONS",
                                "duplicate_prevented": is_dup,
                            }
                        )
                        continue

                    ext = price_map.get((k, exit_sess))
                    if ent_px is None or ent_px <= 0 or ext is None or ext[0] <= 0:
                        out.append(
                            {
                                **c,
                                "signal_session": sig_sess,
                                "exit_session": exit_sess,
                                "entry_close": ent_px,
                                "exit_close": None,
                                "gross_return_pct": None,
                                "net_return_pct": None,
                                "transaction_cost_pct": None,
                                "is_positive": None,
                                "outperformed_benchmark": None,
                                "corporate_action_basis": basis,
                                "status": "UNAVAILABLE",
                                "reason": "MISSING_ENTRY_OR_EXIT_OBSERVATION",
                                "duplicate_prevented": is_dup,
                            }
                        )
                        continue

                    ext_px = ext[0]
                    gross_pct = ((ext_px - ent_px) / ent_px) * 100.0
                    cost_pct = _roundtrip_cost_pct(k, ent_px, ext_px, ce)
                    net_pct = gross_pct - cost_pct
                    out.append(
                        {
                            **c,
                            "signal_session": sig_sess,
                            "exit_session": exit_sess,
                            "entry_close": round(ent_px, 4),
                            "exit_close": round(ext_px, 4),
                            "gross_return_pct": round(gross_pct, 4),
                            "net_return_pct": round(net_pct, 4),
                            "transaction_cost_pct": round(cost_pct, 4),
                            "is_positive": net_pct > 0,
                            "outperformed_benchmark": (
                                net_pct > bench_net_pct if bench_net_pct is not None else None
                            ),
                            "corporate_action_basis": ext[1],
                            "status": "EVALUATED",
                            "reason": None,
                            "duplicate_prevented": is_dup,
                        }
                    )
                return out

            # Evaluate research candidates first, then reuse evaluated outcomes for BUY_ONLY
            eval_res = _eval_list(res_cands)
            eval_by_key = {r["instrument_key"]: r for r in eval_res}
            eval_buy = [
                eval_by_key[c["instrument_key"]]
                for c in buy_cands
                if c.get("instrument_key") in eval_by_key
            ]

            res_portfolios = {
                f"top_{k}": _portfolio_summary(eval_res, k, bench_gross_pct, bench_net_pct)
                for k in TOP_K_BUCKETS
            }
            buy_portfolios = {
                f"top_{k}": _portfolio_summary(eval_buy, k, bench_gross_pct, bench_net_pct)
                for k in TOP_K_BUCKETS
            }

            snap_eval = {
                "signal_session": sig_sess,
                "exit_session": exit_sess,
                "benchmark": {
                    "name": "NSE_ELIGIBLE_UNIVERSE_EQUAL_WEIGHT",
                    "universe_count": bench_n,
                    "gross_return_pct": bench_gross_pct,
                    "net_return_pct": bench_net_pct,
                },
                "research_candidates": {
                    "portfolios": res_portfolios,
                    "outcomes": eval_res,
                },
                "buy_only": {
                    "portfolios": buy_portfolios,
                    "outcomes": eval_buy,
                },
            }
            horizon_snapshots.append(snap_eval)
            if exit_sess is not None:
                t5 = res_portfolios["top_5"]["net_portfolio_return_pct"]
                t10 = res_portfolios["top_10"]["net_portfolio_return_pct"]
                t15 = res_portfolios["top_15"]["net_portfolio_return_pct"]
                history_series[h_key].append(
                    {
                        "signal_session": sig_sess,
                        "exit_session": exit_sess,
                        "top_5_net_pct": t5,
                        "top_10_net_pct": t10,
                        "top_15_net_pct": t15,
                        "benchmark_net_pct": bench_net_pct,
                    }
                )

        # Attach max drawdown per Top K when sequential history >= 2 sessions exists
        seq_t5 = [x["top_5_net_pct"] for x in history_series[h_key] if x["top_5_net_pct"] is not None]
        seq_t10 = [x["top_10_net_pct"] for x in history_series[h_key] if x["top_10_net_pct"] is not None]
        seq_t15 = [x["top_15_net_pct"] for x in history_series[h_key] if x["top_15_net_pct"] is not None]

        latest_eval = (
            next((s for s in reversed(horizon_snapshots) if s["exit_session"] is not None), None)
            or (horizon_snapshots[-1] if horizon_snapshots else None)
        )
        by_horizon[h_key] = {
            "horizon_sessions": h,
            "snapshots_count": len(horizon_snapshots),
            "evaluated_sessions_count": sum(1 for s in horizon_snapshots if s["exit_session"] is not None),
            "latest_evaluation": latest_eval,
            "sequential_history": history_series[h_key],
            "max_drawdown_pct": {
                "top_5": _max_drawdown_pct(seq_t5),
                "top_10": _max_drawdown_pct(seq_t10),
                "top_15": _max_drawdown_pct(seq_t15),
            },
        }

    report = {
        "schema": "alphalens.forward_performance_report.v1",
        "generated_at": datetime.now(UTC).isoformat(),
        "latest_observed_session": sessions[-1] if sessions else None,
        "diagnostic_disclaimer": (
            "DIAGNOSTIC FORWARD TRACKER ONLY. Single-day or short-window results do NOT "
            "prove profitability or satisfy 126-date / 1,000-outcome model acceptance."
        ),
        "corporate_action_policy": (
            "Uses authentic Upstox adjusted_close when provided and positive; otherwise "
            "authentic unadjusted close. Missing prices remain PENDING or UNAVAILABLE."
        ),
        "horizons": by_horizon,
    }
    eval_dir = tracking_dir / "evaluations"
    eval_dir.mkdir(parents=True, exist_ok=True)
    (eval_dir / "latest.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
