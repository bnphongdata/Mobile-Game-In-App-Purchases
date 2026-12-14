"""Automated data quality, reconciliation, and statistical gate tests.

Author: Bùi Nhất Phong
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from iap_analytics.pbi_build_report import validate_pbip_and_tmdl
from iap_analytics.pipeline import run_pipeline
from iap_analytics.validation import run_full_validation


def test_pipeline_reconciliation_and_outputs(tmp_path: Path) -> None:
    """Verify exact row counts, revenue sums, segment bounds, and statistical gates."""
    proc_dir = tmp_path / "processed"
    out_dir = tmp_path / "outputs"
    summary = run_pipeline(
        raw_csv_path="mobile_game_inapp_purchases.csv",
        processed_dir=proc_dir,
        outputs_dir=out_dir,
    )

    clean_df = pd.read_csv(proc_dir / "iap_clean.csv")
    seg_df = pd.read_csv(out_dir / "segment_summary.csv")
    timing_df = pd.read_csv(out_dir / "first_purchase_timing.csv")
    with (out_dir / "data_quality_audit.json").open(encoding="utf-8") as f:
        audit = json.load(f)

    # Row & ID reconciliation
    assert len(clean_df) == 3024
    assert audit["unique_user_ids"] == 3024
    assert audit["payers_with_purchase_record"] == 2888
    assert audit["rows_missing_all_4_purchase_fields"] == 136
    assert (
        audit["payers_with_purchase_record"] + audit["rows_missing_all_4_purchase_fields"]
        == audit["raw_rows"]
    )

    # Exact revenue reconciliation across segments & timing buckets
    assert round(float(seg_df["total_revenue_usd"].sum()), 2) == 296259.31
    assert round(float(timing_df["total_revenue_usd"].sum()), 2) == 296259.31
    assert int(seg_df["paying_users"].sum()) == 2888
    assert int(timing_df["payers"].sum()) == 2888
    assert summary["kpi_overview"]["total_revenue_usd"] == 296259.31

    # Within-segment zero MAD outliers & non-overlapping tiers
    assert audit["mad_outliers_within_segment_count"] == 0
    minnow_max = seg_df.loc[seg_df["SpendingSegment"] == "Minnow", "max_usd"].iloc[0]
    dolphin_min = seg_df.loc[seg_df["SpendingSegment"] == "Dolphin", "min_usd"].iloc[0]
    dolphin_max = seg_df.loc[seg_df["SpendingSegment"] == "Dolphin", "max_usd"].iloc[0]
    whale_min = seg_df.loc[seg_df["SpendingSegment"] == "Whale", "min_usd"].iloc[0]
    assert minnow_max < dolphin_min
    assert dolphin_max < whale_min

    # Statistical sanity gates
    assert 0.85 < summary["kpi_overview"]["gini_coefficient"] < 0.90
    assert summary["fdr_summary"]["Country"]["fdr_significant_count"] == 0
    assert summary["fdr_summary"]["GameGenre"]["fdr_significant_count"] == 0
    assert summary["playtime_kruskal_across_segments"]["p_value"] > 0.05
    assert summary["minor_compliance_risk"]["minor_whales"] == 9


def test_powerbi_pbip_tmdl_and_star_schema_reconciliation() -> None:
    """Verify Power BI Star Schema CSVs, App-Shell SVGs, PBIR schemas, and TMDL bindings."""
    fact_df = pd.read_csv("bi/powerbi_project/data/fact_player_iap.csv")
    assert len(fact_df) == 3024
    assert int(fact_df["has_purchase_record"].sum()) == 2888
    assert round(float(fact_df["iap_amount_usd"].sum()), 2) == 296259.31

    res_dir = Path("bi/powerbi_project/MobileGameIAP.Report/StaticResources/RegisteredResources")
    for n in (1, 2, 3):
        assert (res_dir / f"CanvasBg_p{n}.svg").exists()

    res = validate_pbip_and_tmdl("bi/powerbi_project")
    assert res["status"] == "PASS"
    assert res["pages"] == 3
    assert res["visuals_validated"] == 52
    assert res["tmdl_bindings_verified"] == 79
    assert res["errors"] == 0


def test_sql_cross_validation_and_sensitivity_gates(tmp_path: Path) -> None:
    """Verify SQLite independent recomputation matches Python and sensitivity holds."""
    val = run_full_validation(outputs_dir="reports/outputs")
    sql_cv = val["sql_cross_validation"]
    assert sql_cv["status"] == "PASS"
    assert sql_cv["discrepancies_count"] == 0
    assert sql_cv["kpi_parity"]["total_revenue_usd"] == 296259.31

    scenarios = val["sensitivity_analysis"]["scenarios"]
    assert len(scenarios) == 7
    for sc in scenarios:
        assert 11.5 <= sc["median_usd"] <= 12.5
        assert sc["gini"] > 0.85
        assert sc["whale_revenue_share_pct"] > 50.0
        assert sc["country_kruskal_p"] > 0.05
