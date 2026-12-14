"""Independent SQLite cross-validation and sensitivity analysis module.

Author: Bùi Nhất Phong
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

from iap_analytics.stats_helpers import gini_coefficient, mann_whitney_with_effect


def _load_sql_statements(sql_path: Path) -> list[str]:
    text = sql_path.read_text(encoding="utf-8")
    return [stmt.strip() for stmt in text.split(";") if stmt.strip()]


def run_sql_cross_validation(
    raw_csv_path: Path | str = "mobile_game_inapp_purchases.csv",
    sql_dir: Path | str = "sql",
    outputs_dir: Path | str = "reports/outputs",
) -> dict[str, Any]:
    """Recompute headline KPIs & segment sums in SQLite and verify exact parity with Python."""
    raw_df = pd.read_csv(raw_csv_path, encoding="utf-8")
    sql_root = Path(sql_dir)
    out_dir = Path(outputs_dir)

    with (out_dir / "analysis_summary.json").open(encoding="utf-8") as f:
        py_summary = json.load(f)
    seg_csv = pd.read_csv(out_dir / "segment_summary.csv").set_index("SpendingSegment")

    conn = sqlite3.connect(":memory:")
    try:
        raw_df.to_sql("raw_iap", conn, index=False, if_exists="replace")
        for stmt in _load_sql_statements(sql_root / "02_cleaning.sql"):
            conn.execute(stmt)

        stmts = _load_sql_statements(sql_root / "03_analysis.sql")
        kpi_sql = pd.read_sql_query(stmts[0], conn).iloc[0].to_dict()
        seg_sql = pd.read_sql_query(stmts[1], conn).set_index("SpendingSegment")
        monthly_sql = pd.read_sql_query(stmts[2], conn)
    finally:
        conn.close()

    py_kpi = py_summary["kpi_overview"]
    py_minor = py_summary["minor_compliance_risk"]
    discrepancies: list[str] = []

    checks = [
        ("total_players", int(kpi_sql["total_players"]), int(py_kpi["total_players"])),
        ("paying_players", int(kpi_sql["paying_players"]), int(py_kpi["paying_players_with_amount"])),
        ("missing_purchase_records", int(kpi_sql["missing_purchase_records"]), int(py_kpi["missing_purchase_records"])),
        ("total_revenue_usd", float(kpi_sql["total_revenue_usd"]), float(py_kpi["total_revenue_usd"])),
        ("minor_payers", int(kpi_sql["minor_payers"]), int(py_minor["minor_payers"])),
        ("minor_revenue_usd", float(kpi_sql["minor_revenue_usd"]), float(py_minor["minor_revenue_usd"])),
        ("minor_whales", int(kpi_sql["minor_whales"]), int(py_minor["minor_whales"])),
    ]
    for metric, sql_val, py_val in checks:
        if abs(sql_val - py_val) > 1e-6:
            discrepancies.append(f"{metric}: SQL={sql_val} vs Python={py_val}")

    seg_parity: dict[str, dict[str, float | int]] = {}
    for seg in ("Minnow", "Dolphin", "Whale"):
        s_rev = float(seg_sql.loc[seg, "total_revenue_usd"])
        p_rev = float(seg_csv.loc[seg, "total_revenue_usd"])
        s_pay = int(seg_sql.loc[seg, "paying_users"])
        p_pay = int(seg_csv.loc[seg, "paying_users"])
        if abs(s_rev - p_rev) > 1e-6 or s_pay != p_pay:
            discrepancies.append(f"Segment {seg}: SQL=({s_pay}, {s_rev}) vs Python=({p_pay}, {p_rev})")
        seg_parity[seg] = {
            "sql_payers": s_pay,
            "python_payers": p_pay,
            "sql_revenue_usd": s_rev,
            "python_revenue_usd": p_rev,
            "delta_usd": round(s_rev - p_rev, 4),
        }

    if discrepancies:
        raise AssertionError("SQL vs Python parity check failed:\n" + "\n".join(discrepancies))

    return {
        "status": "PASS",
        "engine": f"SQLite {sqlite3.sqlite_version}",
        "discrepancies_count": 0,
        "kpi_parity": {
            "total_players": int(kpi_sql["total_players"]),
            "paying_players": int(kpi_sql["paying_players"]),
            "total_revenue_usd": float(kpi_sql["total_revenue_usd"]),
            "cross_os_mismatch_count": int(kpi_sql["cross_os_mismatch_count"]),
            "months_reconciled": int(len(monthly_sql)),
        },
        "segment_parity": seg_parity,
    }


def _scenario_metrics(sub: pd.DataFrame, label: str, cap_p99: float | None = None) -> dict[str, Any]:
    vals = sub["InAppPurchaseAmount"].to_numpy(dtype=float)
    if cap_p99 is not None:
        vals = np.minimum(vals, cap_p99)
    total_rev = float(vals.sum())
    whale_mask = (sub["SpendingSegment"] == "Whale").to_numpy()
    whale_rev = float(vals[whale_mask].sum())

    ios = vals[(sub["Device"] == "iOS").to_numpy()]
    android = vals[(sub["Device"] == "Android").to_numpy()]
    dev_mwu = mann_whitney_with_effect(ios, android) if (len(ios) > 0 and len(android) > 0) else {}

    known_country = sub[sub["Country"].notna()]
    country_groups = [g.to_numpy() for _, g in known_country.assign(_v=vals[sub["Country"].notna()]).groupby("Country")["_v"]]
    kw_country_p = float(stats.kruskal(*country_groups)[1]) if len(country_groups) >= 2 else 1.0

    return {
        "scenario": label,
        "n_payers": int(len(sub)),
        "total_revenue_usd": round(total_rev, 2),
        "mean_usd": round(float(np.mean(vals)), 2),
        "median_usd": round(float(np.median(vals)), 2),
        "gini": round(gini_coefficient(vals), 4),
        "whale_revenue_share_pct": round(100.0 * whale_rev / total_rev, 2) if total_rev > 0 else 0.0,
        "ios_vs_android_cliffs_delta": dev_mwu.get("cliffs_delta", 0.0),
        "country_kruskal_p": round(kw_country_p, 4),
    }


def run_sensitivity_analysis(
    clean_csv_path: Path | str = "data/processed/iap_clean.csv",
    outputs_dir: Path | str = "reports/outputs",
) -> dict[str, Any]:
    """Evaluate robustness of headline findings across outlier caps, exclusions, and split halves."""
    df = pd.read_csv(clean_csv_path)
    payers = df[df["has_purchase_record"]].copy()
    p99 = float(np.quantile(payers["InAppPurchaseAmount"], 0.99))

    scenarios = [
        _scenario_metrics(payers, "Baseline (Toàn bộ 2.888 người mua)"),
        _scenario_metrics(payers, f"Chặn trần P99 (${p99:,.2f})", cap_p99=p99),
        _scenario_metrics(payers[~payers["is_minor"]].copy(), "Loại nhóm vị thành niên (<18 tuổi)"),
        _scenario_metrics(payers[~payers["is_partial_month_aug2025"]].copy(), "Loại tháng 8 thiếu ngày (Chỉ T1–T7/2025)"),
        _scenario_metrics(payers[~payers["is_platform_payment_mismatch"]].copy(), "Loại 383 dòng lệch kênh OS"),
    ]

    # Split-half stability check (fixed seed = 42)
    shuffled = payers.sample(frac=1.0, random_state=42).reset_index(drop=True)
    mid = len(shuffled) // 2
    half_a = _scenario_metrics(shuffled.iloc[:mid].copy(), "Nửa mẫu A (Split-half 50%)")
    half_b = _scenario_metrics(shuffled.iloc[mid:].copy(), "Nửa mẫu B (Split-half 50%)")
    scenarios.extend([half_a, half_b])

    result = {
        "p99_threshold_usd": round(p99, 2),
        "scenarios": scenarios,
    }
    return result


def run_full_validation(
    raw_csv_path: Path | str = "mobile_game_inapp_purchases.csv",
    clean_csv_path: Path | str = "data/processed/iap_clean.csv",
    sql_dir: Path | str = "sql",
    outputs_dir: Path | str = "reports/outputs",
) -> dict[str, Any]:
    """Run SQL cross-validation and sensitivity suite, persisting validation_summary.json."""
    out_dir = Path(outputs_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    sql_res = run_sql_cross_validation(raw_csv_path, sql_dir, out_dir)
    sens_res = run_sensitivity_analysis(clean_csv_path, out_dir)
    payload = {
        "sql_cross_validation": sql_res,
        "sensitivity_analysis": sens_res,
    }
    with (out_dir / "validation_summary.json").open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    return payload


if __name__ == "__main__":
    summary = run_full_validation()
    print(json.dumps(summary, indent=2, ensure_ascii=False))
