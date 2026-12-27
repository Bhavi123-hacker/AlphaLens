"""Unit and integration tests for post-settlement research automation hook."""

from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pytest
from scripts import daily_settlement_workflow
from workers.nse_market import post_settlement_research
from workers.nse_market.forward_tracker import IDENTITY_EXCLUSIONS


def _build_mv_files(root: Path, sessions: list[str], *, missing_last_for_k0: bool = False) -> tuple[Path, list[dict[str, Any]]]:
    root.mkdir(parents=True, exist_ok=True)
    keys = [f"NSE_EQ|INE{i:08d}1" for i in range(5)] + [sorted(IDENTITY_EXCLUSIONS)[0]]
    histories: dict[str, list[dict[str, Any]]] = {}
    for idx, k in enumerate(keys):
        bars = []
        for s_idx, sess in enumerate(sessions):
            if missing_last_for_k0 and idx == 0 and s_idx == len(sessions) - 1:
                bars.append({"session": sess, "close": None})
            else:
                px = 100.0 + idx + s_idx * 0.5
                bars.append({"session": sess, "open": px, "high": px * 1.01, "low": px * 0.99, "close": px, "volume": 10000})
        histories[k] = bars

    mv_doc = {
        "dataset_id": "test-mv",
        "latest_observed_session": sessions[-1],
        "histories": histories,
    }
    mv_file = root / "mv.json"
    mv_file.write_text(json.dumps(mv_doc), encoding="utf-8")
    (root / "market-view-latest.json").write_text(json.dumps({"path": "mv.json"}), encoding="utf-8")

    identities = [{"provider_key": k} for k in keys]
    (root / "plan.json").write_text(json.dumps({"identities": identities}), encoding="utf-8")
    (root / "plan-latest.json").write_text(json.dumps({"path": "plan.json"}), encoding="utf-8")
    return mv_file, identities


def test_dynamic_completeness_and_incomplete_session_eval_separation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ws = tmp_path / "ws"
    m_root = tmp_path / "market"
    t_dir = ws / "docs" / "ml" / "forward_tracking"
    m_dir = Path(__file__).resolve().parents[2] / "data" / "models"
    x_dir = ws / "docs" / "ml" / "xai_failure_analysis"
    o_dir = ws / "AlphaLens_Final_Delivery" / "14_30Day_Live_Operations"

    # Build 35 trading sessions (enough for feature extraction)
    sessions = [(date(2026, 10, 20) + timedelta(days=i)).isoformat() for i in range(35)]
    _build_mv_files(m_root, sessions, missing_last_for_k0=False)

    # 1. Complete session (5/5 dynamic eligible, 1 excluded) creates immutable snapshot
    r1 = post_settlement_research.run_post_settlement_research(
        ws, session="2026-12-09", market_data_root=m_root, tracking_dir=t_dir, models_dir=m_dir, xai_out_dir=x_dir, ops_dir=o_dir
    )
    assert r1["completeness"]["eligible_count"] == 5
    assert r1["completeness"]["is_complete"] is True
    assert r1["steps"]["snapshot"]["status"] == "CREATED"
    assert r1["steps"]["evaluation"]["status"] == "COMPLETED"
    assert r1["steps"]["xai"]["status"] == "COMPLETED"
    assert (o_dir / "DAY_01_2026-12-09_OPERATIONS_LOG.md").exists()

    # 2. Repeated execution preserves immutable snapshot
    r2 = post_settlement_research.run_post_settlement_research(
        ws, session="2026-12-09", market_data_root=m_root, tracking_dir=t_dir, models_dir=m_dir, xai_out_dir=x_dir, ops_dir=o_dir
    )
    assert r2["steps"]["snapshot"]["status"] == "SKIPPED_IMMUTABLE_EXISTS"

    # 3. New incomplete session (4/5 valid) skips snapshot, but STILL evaluates matured H=1 from prior snapshot!
    sessions2 = sessions + ["2026-11-25"]
    _build_mv_files(m_root, sessions2, missing_last_for_k0=True)
    r3 = post_settlement_research.run_post_settlement_research(
        ws, session="2026-12-10", market_data_root=m_root, tracking_dir=t_dir, models_dir=m_dir, xai_out_dir=x_dir, ops_dir=o_dir
    )
    assert r3["completeness"]["is_complete"] is False
    assert r3["completeness"]["valid_count"] == 4
    assert r3["steps"]["snapshot"]["status"] == "SKIPPED_INCOMPLETE_SESSION"
    assert r3["steps"]["evaluation"]["status"] == "COMPLETED"


def test_independent_error_isolation_for_xai_and_reports(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ws = tmp_path / "ws"
    m_root = tmp_path / "market"
    t_dir = ws / "docs" / "ml" / "forward_tracking"
    m_dir = Path(__file__).resolve().parents[2] / "data" / "models"
    x_dir = ws / "docs" / "ml" / "xai_failure_analysis"
    o_dir = ws / "AlphaLens_Final_Delivery" / "14_30Day_Live_Operations"
    sessions = [(date(2026, 10, 20) + timedelta(days=i)).isoformat() for i in range(35)]
    _build_mv_files(m_root, sessions)

    monkeypatch.setattr(
        post_settlement_research,
        "run_xai_and_failure_analysis",
        lambda *a, **kw: (_ for _ in ()).throw(RuntimeError("SIMULATED_XAI_FAILURE")),
    )
    r = post_settlement_research.run_post_settlement_research(
        ws, session="2026-12-15", market_data_root=m_root, tracking_dir=t_dir, models_dir=m_dir, xai_out_dir=x_dir, ops_dir=o_dir
    )
    assert r["steps"]["snapshot"]["status"] == "CREATED"
    assert r["steps"]["evaluation"]["status"] == "COMPLETED"
    assert r["steps"]["xai"]["status"] == "FAILED_ISOLATED"
    # Day 7 (2026-12-15 = Day 7 from 2026-12-09) weekly report STILL succeeds despite XAI failure!
    assert r["steps"]["reports"]["status"] == "COMPLETED"
    assert (o_dir / "WEEK_01_2026-12-15_REPORT.md").exists()

    # Final 30-day review on 2027-01-08 + report failure isolation
    r_final = post_settlement_research.run_post_settlement_research(
        ws, session="2027-01-08", market_data_root=m_root, tracking_dir=t_dir, models_dir=m_dir, xai_out_dir=x_dir, ops_dir=o_dir
    )
    assert (o_dir / "FINAL_30DAY_2027-01-08_REVIEW_REPORT.md").exists()

    monkeypatch.setattr(
        post_settlement_research,
        "_generate_operations_reports",
        lambda *a, **kw: (_ for _ in ()).throw(OSError("DISK_WRITE_ERR")),
    )
    r_rep_fail = post_settlement_research.run_post_settlement_research(
        ws, session="2026-12-16", market_data_root=m_root, tracking_dir=t_dir, models_dir=m_dir, xai_out_dir=x_dir, ops_dir=o_dir
    )
    assert r_rep_fail["steps"]["reports"]["status"] == "FAILED_ISOLATED"
    assert r_rep_fail["steps"]["evaluation"]["status"] == "COMPLETED"


def test_settlement_succeeds_even_if_post_settlement_hook_raises(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ws = tmp_path / "ws"
    (ws / "docs" / "ml").mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(daily_settlement_workflow, "check_disk_reserve", lambda *a, **kw: {"passed": True, "free_gib": 50.0})
    monkeypatch.setattr(
        daily_settlement_workflow,
        "check_market_calendar",
        lambda *a, **kw: {"is_trading_day": True, "session": "2026-12-09", "status": "VALID"},
    )
    monkeypatch.setattr(
        daily_settlement_workflow,
        "verify_authoritative_market_data",
        lambda *a, **kw: {"available": True, "data_ready": True, "status": "COMPLETE", "session": "2026-12-09"},
    )
    monkeypatch.setattr(
        daily_settlement_workflow,
        "run_outcome_settlement",
        lambda: {"newly_settled": 0, "quarantine_status": {"quarantine_active": False}},
    )
    monkeypatch.setattr(
        daily_settlement_workflow,
        "evaluate_independent_acceptance",
        lambda s: {"status": "FORWARD_OUTCOME_PENDING", "acceptance_granted": False},
    )
    monkeypatch.setattr(
        post_settlement_research,
        "run_post_settlement_research",
        lambda *a, **kw: (_ for _ in ()).throw(RuntimeError("HOOK_CRASHED")),
    )

    receipt = daily_settlement_workflow.execute_daily_settlement(
        as_of_session="2026-12-09", dry_run=False, no_write=False, workspace_root=ws
    )
    assert receipt["status"] == "SETTLEMENT_SUCCESS"
    assert receipt["settlement_performed"] is True
    assert receipt["post_settlement_research"]["status"] == "DIAGNOSTIC_ERROR_ISOLATED"
    assert (ws / "docs" / "ml" / "daily_settlement_receipt_2026-12-09.json").exists()
