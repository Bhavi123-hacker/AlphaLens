"""Post-settlement diagnostic research hook (isolated from settlement integrity).

Runs strictly after successful daily settlement in non-dry-run mode:
1. Dynamic eligible-universe completeness check (never hardcodes 497).
2. Frozen-model inference + immutable prediction snapshot ONLY on 100% complete new sessions.
3. Independent H=1/5/10/20 forward outcome evaluation across all stored snapshots.
4. Independent XAI & failure diagnosis refresh from stored features and matured outcomes.
5. Idempotent Daily, Weekly (Days 7, 14, 21, 28), and Final 30-Day (2027-01-08) reports.
"""

from __future__ import annotations

import json
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from workers.nse_market.forward_tracker import (
    IDENTITY_EXCLUSIONS,
    create_immutable_snapshot,
    evaluate_snapshots,
)
from workers.nse_market.multi_model_engine import (
    extract_features_and_targets,
    generate_prospective_rankings,
    list_available_models,
    load_model,
)
from workers.nse_market.xai_failure_engine import run_xai_and_failure_analysis

CAMPAIGN_START_DATE = date(2026, 12, 9)
FINAL_REVIEW_DATE = date(2027, 1, 8)


def _is_valid_bar(bar: dict[str, Any] | None) -> bool:
    if not isinstance(bar, dict):
        return False
    try:
        o = float(bar["open"])
        h = float(bar["high"])
        l_val = float(bar["low"])
        c = float(bar["close"])
        v = float(bar["volume"])
    except (KeyError, TypeError, ValueError):
        return False
    return o > 0 and l_val > 0 and c > 0 and l_val <= o <= h and l_val <= c <= h and v >= 0


def check_session_completeness(
    market_view_doc: dict[str, Any],
    *,
    plan_identities: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Verify 100% valid OHLCV coverage across the dynamic eligible universe."""
    histories = market_view_doc.get("histories") or {}
    target_session = str(market_view_doc.get("latest_observed_session") or "")
    if plan_identities:
        configured = {
            str(item.get("provider_key") or item.get("key") or "")
            for item in plan_identities
            if item.get("provider_key") or item.get("key")
        }
    else:
        configured = set(histories.keys())

    exclusions = sorted(k for k in IDENTITY_EXCLUSIONS if k in configured)
    eligible = sorted(k for k in configured if k not in IDENTITY_EXCLUSIONS)

    valid_count = 0
    missing_keys: list[str] = []
    for k in eligible:
        bars = histories.get(k) or []
        match = next((b for b in reversed(bars) if b.get("session") == target_session), None)
        if _is_valid_bar(match):
            valid_count += 1
        else:
            missing_keys.append(k)

    return {
        "target_session": target_session,
        "configured_count": len(configured),
        "eligible_count": len(eligible),
        "excluded_count": len(exclusions),
        "valid_count": valid_count,
        "missing_count": len(missing_keys),
        "missing_keys": missing_keys[:20],
        "is_complete": bool(target_session) and len(eligible) > 0 and valid_count == len(eligible),
    }


def _generate_operations_reports(
    ops_dir: Path,
    session_str: str,
    completeness: dict[str, Any],
    eval_report: dict[str, Any] | None,
    xai_report: dict[str, Any] | None,
) -> dict[str, Any]:
    ops_dir.mkdir(parents=True, exist_ok=True)
    sess_date = date.fromisoformat(session_str)
    day_num = max(1, (sess_date - CAMPAIGN_START_DATE).days + 1)

    h1_eval = ((eval_report or {}).get("horizons") or {}).get("Horizon_1", {}).get("latest_evaluation") or {}
    h1_top5 = ((h1_eval.get("research_candidates") or {}).get("portfolios") or {}).get("top_5") or {}
    h1_buy5 = ((h1_eval.get("buy_only") or {}).get("portfolios") or {}).get("top_5") or {}

    written: list[str] = []
    daily_path = ops_dir / f"DAY_{day_num:02d}_{session_str}_OPERATIONS_LOG.md"
    daily_md = (
        f"# AlphaLens — 30-Day Live Research Operations: Day {day_num:02d} ({session_str})\n\n"
        f"- **Generated At:** {datetime.now(UTC).isoformat()}\n"
        f"- **Latest Session Completeness:** {completeness.get('valid_count')}/{completeness.get('eligible_count')} "
        f"eligible (`is_complete={completeness.get('is_complete')}`)\n"
        f"- **H=1 Research Top 5 Net:** {h1_top5.get('avg_net_return_pct')}%\n"
        f"- **H=1 BUY-Only Selected:** {h1_buy5.get('selected_count', 0)}\n"
        f"- **XAI Matured Losing:** {(xai_report or {}).get('matured_losing_count', 0)}\n"
    )
    daily_path.write_text(daily_md, encoding="utf-8")
    written.append(str(daily_path))

    if day_num in (7, 14, 21, 28):
        week_num = day_num // 7
        wk_path = ops_dir / f"WEEK_{week_num:02d}_{session_str}_REPORT.md"
        wk_md = (
            f"# AlphaLens — Week {week_num:02d} Live Research Report ({session_str})\n\n"
            f"- **Day:** {day_num} / 30\n"
            f"- **Session Completeness:** {completeness.get('valid_count')}/{completeness.get('eligible_count')}\n"
            f"- **H=1 Research Top 5 Net:** {h1_top5.get('avg_net_return_pct')}%\n"
            f"- **H=1 BUY-Only Selected:** {h1_buy5.get('selected_count', 0)}\n"
            f"- **Forward Acceptance:** 0 / 20 models (126-date / 1,000-outcome gate active).\n"
        )
        wk_path.write_text(wk_md, encoding="utf-8")
        written.append(str(wk_path))

    if sess_date >= FINAL_REVIEW_DATE:
        final_path = ops_dir / f"FINAL_30DAY_{session_str}_REVIEW_REPORT.md"
        final_md = (
            f"# AlphaLens — Final 30-Day Live Research Review ({session_str})\n\n"
            f"- **Campaign Window:** {CAMPAIGN_START_DATE.isoformat()} to {session_str}\n"
            f"- **Latest Completeness:** {completeness.get('valid_count')}/{completeness.get('eligible_count')}\n"
            f"- **H=1 Research Top 5 Net:** {h1_top5.get('avg_net_return_pct')}%\n"
            f"- **H=1 BUY-Only Selected:** {h1_buy5.get('selected_count', 0)}\n"
            f"- **Forward Acceptance:** 0 / 20 models unless 126-date / 1,000-outcome gate satisfied.\n"
        )
        final_path.write_text(final_md, encoding="utf-8")
        written.append(str(final_path))

    return {"status": "COMPLETED", "day_num": day_num, "files_written": written}


def run_post_settlement_research(
    workspace_root: Path,
    *,
    session: str,
    market_data_root: Path | None = None,
    tracking_dir: Path | None = None,
    models_dir: Path | None = None,
    xai_out_dir: Path | None = None,
    ops_dir: Path | None = None,
) -> dict[str, Any]:
    """Execute independent post-settlement snapshot, evaluation, XAI, and reporting steps."""
    m_root = market_data_root or (workspace_root.parent / ".local-data" / "nse-market-expansion")
    t_dir = tracking_dir or (workspace_root / "docs" / "ml" / "forward_tracking")
    m_dir = models_dir or (workspace_root / "data" / "models")
    x_dir = xai_out_dir or (workspace_root / "docs" / "ml" / "xai_failure_analysis")
    o_dir = ops_dir or (workspace_root / "AlphaLens_Final_Delivery" / "14_30Day_Live_Operations")

    mv_ptr = m_root / "market-view-latest.json"
    if not mv_ptr.exists():
        return {"status": "SKIPPED_NO_MARKET_VIEW", "session": session}
    meta = json.loads(mv_ptr.read_text(encoding="utf-8"))
    mv_doc = json.loads((m_root / meta["path"]).read_text(encoding="utf-8"))

    plan_identities = None
    plan_ptr = m_root / "plan-latest.json"
    if plan_ptr.exists():
        p_meta = json.loads(plan_ptr.read_text(encoding="utf-8"))
        plan_identities = json.loads((m_root / p_meta["path"]).read_text(encoding="utf-8")).get("identities")

    completeness = check_session_completeness(mv_doc, plan_identities=plan_identities)
    target_session = completeness["target_session"]

    steps_status: dict[str, Any] = {}

    # 1. Immutable snapshot creation (ONLY on 100% complete new session, frozen models only)
    try:
        snap_path = t_dir / "snapshots" / f"{target_session}.json"
        if not completeness["is_complete"]:
            steps_status["snapshot"] = {
                "status": "SKIPPED_INCOMPLETE_SESSION",
                "valid_count": completeness["valid_count"],
                "eligible_count": completeness["eligible_count"],
            }
        elif snap_path.exists():
            steps_status["snapshot"] = {"status": "SKIPPED_IMMUTABLE_EXISTS", "session": target_session}
        else:
            histories = mv_doc.get("histories") or {}
            samples, feature_names = extract_features_and_targets(histories)
            models = {name: load_model(name, models_dir=m_dir) for name in list_available_models(models_dir=m_dir)}
            rankings = generate_prospective_rankings(
                samples, models, as_of_session=target_session, histories=histories, feature_names=feature_names
            )
            results_path = workspace_root / "docs" / "ml" / "multi_model_execution_results.json"
            res_doc = json.loads(results_path.read_text(encoding="utf-8")) if results_path.exists() else {}
            res_doc["generated_at"] = datetime.now(UTC).isoformat()
            res_doc["as_of_session"] = target_session
            res_doc["rankings"] = rankings
            results_path.parent.mkdir(parents=True, exist_ok=True)
            results_path.write_text(json.dumps(res_doc, indent=2), encoding="utf-8")
            snap = create_immutable_snapshot(res_doc, mv_doc, t_dir)
            steps_status["snapshot"] = {"status": "CREATED", "session": snap["session"]}
    except Exception as exc:
        steps_status["snapshot"] = {"status": "FAILED_ISOLATED", "error": str(exc)}

    # 2. Forward outcome evaluation (runs independently even if snapshot skipped/failed)
    eval_report: dict[str, Any] | None = None
    try:
        eval_report = evaluate_snapshots(t_dir, mv_doc)
        steps_status["evaluation"] = {
            "status": "COMPLETED",
            "latest_observed_session": eval_report.get("latest_observed_session"),
        }
    except Exception as exc:
        steps_status["evaluation"] = {"status": "FAILED_ISOLATED", "error": str(exc)}

    # 3. XAI & failure diagnosis refresh (runs independently)
    xai_report: dict[str, Any] | None = None
    try:
        aiml_path = workspace_root / "AlphaLens_Final_Delivery" / "06_ML_Model_Evaluation" / "aiml_research_metrics_2026-12-08.json"
        xai_report = run_xai_and_failure_analysis(
            t_dir, mv_doc, m_dir, aiml_metrics_path=aiml_path, out_dir=x_dir
        )
        steps_status["xai"] = {
            "status": "COMPLETED",
            "matured_evaluated": xai_report.get("matured_evaluated_count"),
            "matured_losing": xai_report.get("matured_losing_count"),
        }
    except Exception as exc:
        steps_status["xai"] = {"status": "FAILED_ISOLATED", "error": str(exc)}

    # 4. Daily / Weekly / 30-Day operations report generation (runs independently)
    try:
        steps_status["reports"] = _generate_operations_reports(
            o_dir, session, completeness, eval_report, xai_report
        )
    except Exception as exc:
        steps_status["reports"] = {"status": "FAILED_ISOLATED", "error": str(exc)}

    receipt = {
        "schema": "alphalens.post_settlement_research.v1",
        "generated_at": datetime.now(UTC).isoformat(),
        "settlement_session": session,
        "completeness": completeness,
        "steps": steps_status,
    }
    t_dir.mkdir(parents=True, exist_ok=True)
    (t_dir / f"post_settlement_receipt_{session}.json").write_text(
        json.dumps(receipt, indent=2), encoding="utf-8"
    )
    return receipt
