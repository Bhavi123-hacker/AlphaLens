"""Unit tests for Daily Forward Recommendation Performance Tracker."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from workers.nse_market.forward_tracker import (
    create_immutable_snapshot,
    evaluate_snapshots,
)


def _make_sessions() -> list[str]:
    # 22 non-contiguous trading dates (skips weekends/holidays)
    return [
        "2026-11-02", "2026-11-03", "2026-11-04", "2026-11-05", "2026-11-06",
        "2026-11-09", "2026-11-10", "2026-11-11", "2026-11-12", "2026-11-13",
        "2026-11-16", "2026-11-17", "2026-11-18", "2026-11-19", "2026-11-20",
        "2026-11-23", "2026-11-24", "2026-11-25", "2026-11-26", "2026-11-27",
        "2026-11-30", "2026-12-01",
    ]


def _make_market_view(sessions: list[str], *, n_stocks: int = 16) -> dict[str, Any]:
    histories: dict[str, list[dict[str, Any]]] = {}
    for idx in range(n_stocks):
        key = f"NSE_EQ|INE{idx:08d}1"
        bars = []
        for s_idx, sess in enumerate(sessions):
            px = 100.0 + idx + s_idx * (0.5 if idx < 5 else 0.1)
            bars.append({"session": sess, "close": round(px, 4), "open": round(px, 4), "high": round(px * 1.01, 4), "low": round(px * 0.99, 4), "volume": 10000})
        histories[key] = bars
    return {
        "dataset_id": "test-ds",
        "latest_observed_session": sessions[-1],
        "histories": histories,
    }


def _make_results(signal_session: str, histories: dict[str, Any]) -> dict[str, Any]:
    keys = sorted(histories.keys())
    rankings = {}
    for h in (1, 5, 10, 20):
        top_20 = []
        for rank, k in enumerate(keys[:16], start=1):
            state = "BUY CANDIDATE" if rank <= 2 else ("WATCH" if rank <= 4 else "AVOID")
            top_20.append(
                {
                    "instrument_key": k,
                    "symbol": k.split("|")[-1],
                    "session": signal_session,
                    "horizon_sessions": h,
                    "latest_close": 100.0 + (rank - 1),
                    "recommendation_state": state,
                    "direction_probability": 0.6,
                    "net_positive_probability": 0.58,
                    "expected_return": 0.02,
                    "net_expected_return": 0.015,
                    "risk_adjusted_net_score": 1.0 / rank,
                    "model_agreement": 0.8,
                    "models_agreeing": "4/5",
                    "market_regime": "LOW_VOL_RANGE",
                    "roundtrip_cost_bps": 30.8,
                }
            )
        rankings[f"Horizon_{h}"] = {"top_20": top_20}
    return {
        "as_of_session": signal_session,
        "generated_at": "2026-11-02T12:00:00+00:00",
        "rankings": rankings,
    }


def test_horizon_alignment_top_k_buy_only_costs_and_benchmark(tmp_path: Path) -> None:
    sessions = _make_sessions()
    mv = _make_market_view(sessions)
    res_doc = _make_results("2026-11-02", mv["histories"])
    tracking = tmp_path / "forward_tracking"

    snap = create_immutable_snapshot(res_doc, mv, tracking)
    assert snap["immutable_preserved"] is False
    report = evaluate_snapshots(tracking, mv)

    # H=1 exit is next trading session (2026-11-03), H=5 is 2026-11-09 (skips weekend), H=10 is 2026-11-16, H=20 is 2026-11-30
    assert report["horizons"]["Horizon_1"]["latest_evaluation"]["exit_session"] == "2026-11-03"
    assert report["horizons"]["Horizon_5"]["latest_evaluation"]["exit_session"] == "2026-11-09"
    assert report["horizons"]["Horizon_10"]["latest_evaluation"]["exit_session"] == "2026-11-16"
    assert report["horizons"]["Horizon_20"]["latest_evaluation"]["exit_session"] == "2026-11-30"

    h1 = report["horizons"]["Horizon_1"]["latest_evaluation"]
    # Top 5 / 10 / 15 research candidates vs BUY-only (only 2 BUY candidates, never padded with AVOID)
    assert h1["research_candidates"]["portfolios"]["top_5"]["selected_count"] == 5
    assert h1["research_candidates"]["portfolios"]["top_10"]["selected_count"] == 10
    assert h1["research_candidates"]["portfolios"]["top_15"]["selected_count"] == 15
    assert h1["buy_only"]["portfolios"]["top_5"]["selected_count"] == 2
    assert h1["buy_only"]["portfolios"]["top_15"]["selected_count"] == 2

    # Transaction costs make net_return_pct < gross_return_pct and benchmark matches exact window
    out0 = h1["research_candidates"]["outcomes"][0]
    assert out0["net_return_pct"] < out0["gross_return_pct"]
    assert h1["benchmark"]["universe_count"] == 16
    assert h1["research_candidates"]["portfolios"]["top_5"]["excess_return_pct"] is not None


def test_immutable_snapshot_never_overwritten(tmp_path: Path) -> None:
    sessions = _make_sessions()
    mv = _make_market_view(sessions)
    res1 = _make_results("2026-11-02", mv["histories"])
    tracking = tmp_path / "forward_tracking"

    snap1 = create_immutable_snapshot(res1, mv, tracking)
    assert snap1["immutable_preserved"] is False

    # Mutate results and attempt overwrite for same session
    res2 = _make_results("2026-11-02", mv["histories"])
    res2["rankings"]["Horizon_1"]["top_20"][0]["symbol"] = "TAMPERED"
    snap2 = create_immutable_snapshot(res2, mv, tracking)
    assert snap2["immutable_preserved"] is True
    assert snap2["horizons"]["Horizon_1"]["research_candidates_top_15"][0]["symbol"] != "TAMPERED"


def test_missing_price_corporate_action_and_no_lookahead(tmp_path: Path) -> None:
    # Only 4 sessions -> H=1 matures, H=5/10/20 must stay PENDING (no look-ahead)
    sessions = ["2026-12-04", "2026-12-07", "2026-12-08", "2026-12-09"]
    mv = _make_market_view(sessions, n_stocks=6)
    keys = sorted(mv["histories"].keys())

    # Stock 0 missing exit price on 2026-12-07 -> UNAVAILABLE
    mv["histories"][keys[0]][1]["close"] = None
    # Stock 1 has adjusted_close on 2026-12-07 (e.g. 2:1 split adjustment)
    mv["histories"][keys[1]][1]["adjusted_close"] = 125.0

    res_doc = _make_results("2026-12-04", mv["histories"])
    tracking = tmp_path / "forward_tracking"
    create_immutable_snapshot(res_doc, mv, tracking)
    report = evaluate_snapshots(tracking, mv)

    h1_out = report["horizons"]["Horizon_1"]["latest_evaluation"]["research_candidates"]["outcomes"]
    assert h1_out[0]["status"] == "UNAVAILABLE"
    assert h1_out[0]["reason"] == "MISSING_ENTRY_OR_EXIT_OBSERVATION"
    assert h1_out[1]["corporate_action_basis"] == "ADJUSTED_CLOSE"
    assert h1_out[1]["exit_close"] == 125.0

    # H=5 must remain PENDING (no look-ahead)
    h5_eval = report["horizons"]["Horizon_5"]["latest_evaluation"]
    assert h5_eval["exit_session"] is None
    assert h5_eval["research_candidates"]["outcomes"][0]["status"] == "PENDING"


def test_duplicate_prevention_flags_duplicate_candidate_in_snapshot(tmp_path: Path) -> None:
    sessions = ["2026-12-04", "2026-12-07"]
    mv = _make_market_view(sessions, n_stocks=5)
    res_doc = _make_results("2026-12-04", mv["histories"])
    # Inject duplicate key into top_20
    dup = dict(res_doc["rankings"]["Horizon_1"]["top_20"][0])
    res_doc["rankings"]["Horizon_1"]["top_20"].append(dup)

    tracking = tmp_path / "forward_tracking"
    create_immutable_snapshot(res_doc, mv, tracking)
    report = evaluate_snapshots(tracking, mv)
    h1_out = report["horizons"]["Horizon_1"]["latest_evaluation"]["research_candidates"]["outcomes"]
    assert h1_out[0]["duplicate_prevented"] is False
    assert h1_out[-1]["duplicate_prevented"] is True
