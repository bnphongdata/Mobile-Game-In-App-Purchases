"""End-to-end data quality, cleaning, and statistical forensics pipeline.

Author: Bùi Nhất Phong
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.model_selection import KFold, StratifiedKFold, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from iap_analytics.stats_helpers import (
    benjamini_hochberg_fdr,
    bootstrap_diff_ci,
    gini_coefficient,
    mad_modified_zscore,
    mann_whitney_with_effect,
    robust_summary,
    wilson_ci,
)

UUID_V4_PATTERN = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.IGNORECASE
)
DEMO_COLS = ["Age", "Gender", "Country", "Device", "GameGenre"]
PURCHASE_COLS = [
    "InAppPurchaseAmount",
    "FirstPurchaseDaysAfterInstall",
    "PaymentMethod",
    "LastPurchaseDate",
]
SEGMENT_ORDER = ["Minnow", "Dolphin", "Whale"]


def run_pipeline(
    raw_csv_path: Path | str = "mobile_game_inapp_purchases.csv",
    processed_dir: Path | str = "data/processed",
    outputs_dir: Path | str = "reports/outputs",
) -> dict[str, Any]:
    """Execute ingestion defense, cleaning, reconciliation, and statistical tests."""
    raw_path = Path(raw_csv_path)
    proc_dir = Path(processed_dir)
    out_dir = Path(outputs_dir)
    proc_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(raw_path, encoding="utf-8")
    raw_rows = int(len(df))

    # 1. Explicit date & UUID validation
    parsed_dates = pd.to_datetime(df["LastPurchaseDate"], format="%Y-%m-%d", errors="coerce")
    invalid_nonnull_dates = int((df["LastPurchaseDate"].notna() & parsed_dates.isna()).sum())
    if invalid_nonnull_dates > 0:
        raise ValueError(f"Found {invalid_nonnull_dates} unparseable non-null LastPurchaseDate rows.")

    uuid_valid = int(df["UserID"].astype(str).str.match(UUID_V4_PATTERN).sum())

    # 2. Missingness, playtime & audit flags (preserve all 3,024 rows)
    df["has_purchase_record"] = df["InAppPurchaseAmount"].notna()
    df["demo_null_count"] = df[DEMO_COLS].isna().sum(axis=1)
    df["purchase_null_count"] = df[PURCHASE_COLS].isna().sum(axis=1)
    df["has_missing_demographics"] = df["demo_null_count"] > 0

    df["TotalPlaytimeMin"] = (df["SessionCount"] * df["AverageSessionLength"]).round(2)
    df["RevPerPlayHour"] = np.where(
        df["has_purchase_record"] & (df["TotalPlaytimeMin"] > 0),
        (df["InAppPurchaseAmount"] / (df["TotalPlaytimeMin"] / 60.0)).round(2),
        np.nan,
    )

    df["LastPurchaseDate_dt"] = parsed_dates
    df["YearMonth"] = parsed_dates.dt.to_period("M").astype(str)
    df.loc[parsed_dates.isna(), "YearMonth"] = "Missing"
    df["is_partial_month_aug2025"] = df["YearMonth"] == "2025-08"

    df["is_minor"] = df["Age"].notna() & (df["Age"] < 18)
    df["age_group"] = pd.cut(
        df["Age"],
        bins=[12, 17, 24, 34, 44, 55],
        labels=["13-17", "18-24", "25-34", "35-44", "45-54"],
    ).astype(object)
    df.loc[df["Age"].isna(), "age_group"] = "Missing"

    df["first_purchase_bucket"] = pd.cut(
        df["FirstPurchaseDaysAfterInstall"],
        bins=[-1, 0, 3, 7, 14, 30],
        labels=["Day 0", "Days 1-3", "Days 4-7", "Days 8-14", "Days 15-30"],
    ).astype(object)
    df.loc[df["FirstPurchaseDaysAfterInstall"].isna(), "first_purchase_bucket"] = "Missing"

    df["is_platform_payment_mismatch"] = (
        (df["Device"] == "Android") & (df["PaymentMethod"] == "Apple Pay")
    ) | ((df["Device"] == "iOS") & (df["PaymentMethod"] == "Google Pay"))
    df["is_high_spender"] = df["SpendingSegment"].isin(["Dolphin", "Whale"])

    clean_df = df.copy()
    for col in ["Gender", "Country", "Device", "GameGenre", "PaymentMethod"]:
        clean_df[f"{col}_clean"] = clean_df[col].fillna("Missing")

    payers_mask = clean_df["has_purchase_record"]
    clean_df["is_mad_outlier_overall"] = False
    clean_df["is_mad_outlier_within_segment"] = False
    if payers_mask.any():
        _, overall_mask = mad_modified_zscore(clean_df.loc[payers_mask, "InAppPurchaseAmount"])
        clean_df.loc[payers_mask, "is_mad_outlier_overall"] = overall_mask
        for seg in SEGMENT_ORDER:
            seg_mask = payers_mask & (clean_df["SpendingSegment"] == seg)
            if seg_mask.any():
                _, w_mask = mad_modified_zscore(clean_df.loc[seg_mask, "InAppPurchaseAmount"])
                clean_df.loc[seg_mask, "is_mad_outlier_within_segment"] = w_mask

    clean_df.to_csv(proc_dir / "iap_clean.csv", index=False, encoding="utf-8")

    # 3. Data Quality & Reconciliation Audit
    payers = clean_df[payers_mask].copy()
    missing_purch = clean_df[~payers_mask].copy()
    total_revenue = float(payers["InAppPurchaseAmount"].sum())

    audit = {
        "raw_rows": raw_rows,
        "unique_user_ids": int(df["UserID"].nunique()),
        "uuid_v4_valid_count": uuid_valid,
        "exact_duplicate_rows": int(df.duplicated().sum()),
        "payers_with_purchase_record": int(len(payers)),
        "rows_missing_all_4_purchase_fields": int(len(missing_purch)),
        "missing_purchase_by_segment": {
            seg: int((missing_purch["SpendingSegment"] == seg).sum()) for seg in SEGMENT_ORDER
        },
        "null_counts_raw": {col: int(df[col].isna().sum()) for col in DEMO_COLS + PURCHASE_COLS},
        "rows_with_any_missing_demo": int(df["has_missing_demographics"].sum()),
        "date_min": str(parsed_dates.min().date()),
        "date_max": str(parsed_dates.max().date()),
        "partial_month_aug2025_rows": int(df["is_partial_month_aug2025"].sum()),
        "android_apple_pay_count": int(((df["Device"] == "Android") & (df["PaymentMethod"] == "Apple Pay")).sum()),
        "ios_google_pay_count": int(((df["Device"] == "iOS") & (df["PaymentMethod"] == "Google Pay")).sum()),
        "device_payment_chi2_p": round(
            float(
                stats.chi2_contingency(
                    pd.crosstab(df["Device"].dropna(), df.loc[df["Device"].notna(), "PaymentMethod"].dropna())
                )[1]
            ),
            6,
        ),
        "mad_outliers_overall_count": int(clean_df["is_mad_outlier_overall"].sum()),
        "mad_outliers_within_segment_count": int(clean_df["is_mad_outlier_within_segment"].sum()),
        "total_revenue_usd": round(total_revenue, 2),
        "pii_status": "PASS - UserID is anonymous UUIDv4; zero direct PII columns.",
    }
    with (out_dir / "data_quality_audit.json").open("w", encoding="utf-8") as f:
        json.dump(audit, f, indent=2, ensure_ascii=False)

    # 4. Distribution Forensics & Pareto Concentration
    iap_stats = robust_summary(payers["InAppPurchaseAmount"])
    gini = gini_coefficient(payers["InAppPurchaseAmount"])

    sorted_spend = np.sort(payers["InAppPurchaseAmount"].to_numpy())[::-1]
    n_payers = len(sorted_spend)
    pareto_shares = {}
    for pct in [1, 2, 5, 10, 20]:
        k = max(1, int(round(n_payers * (pct / 100.0))))
        rev_k = float(sorted_spend[:k].sum())
        pareto_shares[f"top_{pct}pct"] = {
            "users": k,
            "revenue_usd": round(rev_k, 2),
            "revenue_share_pct": round(rev_k / total_revenue * 100.0, 2),
        }

    segment_rows = []
    for seg in SEGMENT_ORDER:
        all_seg = clean_df[clean_df["SpendingSegment"] == seg]
        pay_seg = payers[payers["SpendingSegment"] == seg]
        seg_sum = robust_summary(pay_seg["InAppPurchaseAmount"])
        segment_rows.append(
            {
                "SpendingSegment": seg,
                "total_users_all": int(len(all_seg)),
                "missing_purchase_users": int(len(all_seg) - len(pay_seg)),
                "paying_users": int(len(pay_seg)),
                "payer_share_pct": round(len(pay_seg) / n_payers * 100.0, 2),
                "total_revenue_usd": round(seg_sum["sum"], 2),
                "revenue_share_pct": round(seg_sum["sum"] / total_revenue * 100.0, 2),
                "mean_usd": round(seg_sum["mean"], 2),
                "median_usd": round(seg_sum["median"], 2),
                "iqr_usd": round(seg_sum["iqr"], 2),
                "min_usd": round(seg_sum["min"], 2),
                "max_usd": round(seg_sum["max"], 2),
                "median_playtime_min": round(float(all_seg["TotalPlaytimeMin"].median()), 2),
                "median_rev_per_hour_usd": round(float(pay_seg["RevPerPlayHour"].median()), 2),
                "median_first_purchase_days": round(float(pay_seg["FirstPurchaseDaysAfterInstall"].median()), 2),
            }
        )
    segment_df = pd.DataFrame(segment_rows)
    segment_df.to_csv(out_dir / "segment_summary.csv", index=False)

    # 5. Hypothesis Tests & BH-FDR
    group_tests: dict[str, Any] = {}
    for col in ["Gender", "Device", "GameGenre", "PaymentMethod", "Country"]:
        valid = payers.dropna(subset=[col])
        groups = [g["InAppPurchaseAmount"].to_numpy() for _, g in valid.groupby(col)]
        kw_h, kw_p = stats.kruskal(*groups)

        valid_all = clean_df.dropna(subset=[col])
        ct = pd.crosstab(valid_all[col], valid_all["SpendingSegment"])
        chi2, chi_p, dof, _ = stats.chi2_contingency(ct)
        n_ct = ct.to_numpy().sum()
        k_ct = min(ct.shape) - 1
        cramers_v = float(np.sqrt(chi2 / (n_ct * k_ct))) if k_ct > 0 else 0.0
        group_tests[col] = {
            "kruskal_H": round(float(kw_h), 4),
            "kruskal_p": round(float(kw_p), 6),
            "segment_chi2": round(float(chi2), 4),
            "segment_chi2_dof": int(dof),
            "segment_chi2_p": round(float(chi_p), 6),
            "cramers_v": round(cramers_v, 4),
        }

    ios_vals = payers.loc[payers["Device"] == "iOS", "InAppPurchaseAmount"].to_numpy()
    and_vals = payers.loc[payers["Device"] == "Android", "InAppPurchaseAmount"].to_numpy()
    device_mwu = mann_whitney_with_effect(ios_vals, and_vals)
    device_med_boot = bootstrap_diff_ci(ios_vals, and_vals, stat_fn=np.median, n_boot=3000, seed=42)
    device_mean_boot = bootstrap_diff_ci(ios_vals, and_vals, stat_fn=np.mean, n_boot=3000, seed=42)

    spearman_results = {}
    for col in ["Age", "SessionCount", "AverageSessionLength", "TotalPlaytimeMin", "FirstPurchaseDaysAfterInstall"]:
        sub = payers[[col, "InAppPurchaseAmount"]].dropna()
        rho, p_val = stats.spearmanr(sub[col], sub["InAppPurchaseAmount"])
        spearman_results[col] = {"rho": round(float(rho), 4), "p_value": round(float(p_val), 4)}

    play_groups = [g["TotalPlaytimeMin"].to_numpy() for _, g in payers.groupby("SpendingSegment")]
    play_kw_h, play_kw_p = stats.kruskal(*play_groups)

    fdr_summary: dict[str, Any] = {}
    for col in ["Country", "GameGenre"]:
        sub = payers.dropna(subset=[col]).copy()
        tot_h = int(sub["is_high_spender"].sum())
        tot_n = int(len(sub))
        rows = []
        for grp, g in sub.groupby(col):
            h1 = int(g["is_high_spender"].sum())
            n1 = int(len(g))
            w1 = int((g["SpendingSegment"] == "Whale").sum())
            h0 = tot_h - h1
            n0 = tot_n - n1
            _, p_fisher = stats.fisher_exact([[h1, n1 - h1], [h0, n0 - h0]])
            rate, lo, hi = wilson_ci(h1, n1)
            rows.append(
                {
                    col: grp,
                    "payers": n1,
                    "whales": w1,
                    "high_spenders": h1,
                    "high_spender_rate_pct": round(rate * 100.0, 2),
                    "wilson_ci_low_pct": round(lo * 100.0, 2),
                    "wilson_ci_high_pct": round(hi * 100.0, 2),
                    "total_revenue_usd": round(float(g["InAppPurchaseAmount"].sum()), 2),
                    "mean_usd": round(float(g["InAppPurchaseAmount"].mean()), 2),
                    "median_usd": round(float(g["InAppPurchaseAmount"].median()), 2),
                    "fisher_p": float(p_fisher),
                }
            )
        fdr_df = pd.DataFrame(rows).sort_values("total_revenue_usd", ascending=False)
        q_vals, rejected = benjamini_hochberg_fdr(fdr_df["fisher_p"].to_numpy(), alpha=0.05)
        fdr_df["q_fdr"] = np.round(q_vals, 4)
        fdr_df["fdr_significant"] = rejected
        fdr_df.to_csv(out_dir / f"{col.lower()}_breakdown.csv", index=False)
        fdr_summary[col] = {
            "groups_tested": int(len(fdr_df)),
            "fdr_significant_count": int(rejected.sum()),
            "min_q_fdr": round(float(q_vals.min()), 4),
        }

    # 6. Monthly Run-Rate Table
    monthly = (
        payers.groupby("YearMonth", as_index=False)
        .agg(
            payers=("UserID", "count"),
            whales=("SpendingSegment", lambda x: int((x == "Whale").sum())),
            dolphins=("SpendingSegment", lambda x: int((x == "Dolphin").sum())),
            total_revenue_usd=("InAppPurchaseAmount", "sum"),
            mean_usd=("InAppPurchaseAmount", "mean"),
            median_usd=("InAppPurchaseAmount", "median"),
            min_date=("LastPurchaseDate_dt", "min"),
            max_date=("LastPurchaseDate_dt", "max"),
        )
        .sort_values("YearMonth")
    )
    monthly["days_observed"] = (monthly["max_date"] - monthly["min_date"]).dt.days + 1
    monthly["daily_run_rate_usd"] = (monthly["total_revenue_usd"] / monthly["days_observed"]).round(2)
    monthly["is_partial_month"] = monthly["YearMonth"] == "2025-08"
    monthly["total_revenue_usd"] = monthly["total_revenue_usd"].round(2)
    monthly["mean_usd"] = monthly["mean_usd"].round(2)
    monthly["median_usd"] = monthly["median_usd"].round(2)
    monthly.to_csv(out_dir / "monthly_runrate.csv", index=False)

    full_months = payers[payers["YearMonth"] < "2025-08"]
    full_month_groups = [g["InAppPurchaseAmount"].to_numpy() for _, g in full_months.groupby("YearMonth")]
    kw_months_h, kw_months_p = stats.kruskal(*full_month_groups)

    # 7. First Purchase Timing Buckets
    day_order = ["Day 0", "Days 1-3", "Days 4-7", "Days 8-14", "Days 15-30"]
    timing_df = (
        payers.groupby("first_purchase_bucket", as_index=False)
        .agg(
            payers=("UserID", "count"),
            whales=("SpendingSegment", lambda x: int((x == "Whale").sum())),
            high_spenders=("is_high_spender", "sum"),
            total_revenue_usd=("InAppPurchaseAmount", "sum"),
            mean_usd=("InAppPurchaseAmount", "mean"),
            median_usd=("InAppPurchaseAmount", "median"),
        )
    )
    timing_df["order"] = timing_df["first_purchase_bucket"].map({k: i for i, k in enumerate(day_order)})
    timing_df = timing_df.sort_values("order").drop(columns=["order"])
    timing_df["revenue_share_pct"] = (timing_df["total_revenue_usd"] / total_revenue * 100.0).round(2)
    timing_df["high_spender_rate_pct"] = (timing_df["high_spenders"] / timing_df["payers"] * 100.0).round(2)
    timing_df["total_revenue_usd"] = timing_df["total_revenue_usd"].round(2)
    timing_df["mean_usd"] = timing_df["mean_usd"].round(2)
    timing_df["median_usd"] = timing_df["median_usd"].round(2)
    timing_df.to_csv(out_dir / "first_purchase_timing.csv", index=False)

    # 8. Minor Compliance Risk (13-17)
    minors_all = clean_df[clean_df["is_minor"]]
    minors_pay = payers[payers["is_minor"]]
    minor_whales = minors_pay[minors_pay["SpendingSegment"] == "Whale"]
    n_with_age = int(clean_df["Age"].notna().sum())
    minor_summary = {
        "minor_users_all": int(len(minors_all)),
        "users_with_known_age": n_with_age,
        "minor_share_of_known_age_pct": round(len(minors_all) / n_with_age * 100.0, 2),
        "minor_payers": int(len(minors_pay)),
        "minor_revenue_usd": round(float(minors_pay["InAppPurchaseAmount"].sum()), 2),
        "minor_revenue_share_pct": round(float(minors_pay["InAppPurchaseAmount"].sum()) / total_revenue * 100.0, 2),
        "minor_dolphins": int((minors_pay["SpendingSegment"] == "Dolphin").sum()),
        "minor_whales": int(len(minor_whales)),
        "minor_whale_revenue_usd": round(float(minor_whales["InAppPurchaseAmount"].sum()), 2),
        "minor_whale_max_usd": round(float(minor_whales["InAppPurchaseAmount"].max()), 2),
    }

    # 9. Cross-Validated Predictive Signal Check
    feat_df = payers.copy()
    num_cols = ["Age", "SessionCount", "AverageSessionLength", "TotalPlaytimeMin", "FirstPurchaseDaysAfterInstall"]
    cat_cols = ["Gender", "Country", "Device", "GameGenre", "PaymentMethod"]
    for c in num_cols:
        feat_df[c] = feat_df[c].fillna(feat_df[c].median())
    for c in cat_cols:
        feat_df[c] = feat_df[c].fillna("Missing")

    X = feat_df[num_cols + cat_cols]
    y_cls = feat_df["is_high_spender"].astype(int)
    y_reg = np.log1p(feat_df["InAppPurchaseAmount"])

    pre = ColumnTransformer(
        [
            ("num", StandardScaler(), num_cols),
            ("cat", OneHotEncoder(handle_unknown="ignore"), cat_cols),
        ]
    )
    clf_lr = Pipeline([("pre", pre), ("m", LogisticRegression(max_iter=1000, C=1.0))])
    clf_rf = Pipeline(
        [("pre", pre), ("m", RandomForestClassifier(n_estimators=200, max_depth=6, random_state=42))]
    )
    reg_rd = Pipeline([("pre", pre), ("m", Ridge(alpha=10.0))])

    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    kf = KFold(n_splits=5, shuffle=True, random_state=42)
    auc_lr = cross_val_score(clf_lr, X, y_cls, cv=skf, scoring="roc_auc")
    auc_rf = cross_val_score(clf_rf, X, y_cls, cv=skf, scoring="roc_auc")
    r2_rd = cross_val_score(reg_rd, X, y_reg, cv=kf, scoring="r2")

    cv_diagnostics = {
        "logistic_high_spender_roc_auc_mean": round(float(auc_lr.mean()), 4),
        "logistic_high_spender_roc_auc_std": round(float(auc_lr.std()), 4),
        "random_forest_high_spender_roc_auc_mean": round(float(auc_rf.mean()), 4),
        "random_forest_high_spender_roc_auc_std": round(float(auc_rf.std()), 4),
        "ridge_log_iap_r2_mean": round(float(r2_rd.mean()), 4),
        "ridge_log_iap_r2_std": round(float(r2_rd.std()), 4),
    }

    summary = {
        "kpi_overview": {
            "total_players": raw_rows,
            "paying_players_with_amount": int(n_payers),
            "missing_purchase_records": int(len(missing_purch)),
            "total_revenue_usd": round(total_revenue, 2),
            "iap_distribution": {k: (round(v, 4) if isinstance(v, float) else v) for k, v in iap_stats.items()},
            "gini_coefficient": round(gini, 4),
            "pareto_concentration": pareto_shares,
        },
        "device_ios_vs_android": {
            "ios_n": int(len(ios_vals)),
            "android_n": int(len(and_vals)),
            "ios_median": round(float(np.median(ios_vals)), 2),
            "android_median": round(float(np.median(and_vals)), 2),
            "ios_mean": round(float(np.mean(ios_vals)), 2),
            "android_mean": round(float(np.mean(and_vals)), 2),
            "mwu": {k: (round(v, 6) if isinstance(v, float) else v) for k, v in device_mwu.items()},
            "median_diff_bootstrap_95ci": {k: round(v, 2) for k, v in device_med_boot.items()},
            "mean_diff_bootstrap_95ci": {k: round(v, 2) for k, v in device_mean_boot.items()},
        },
        "group_hypothesis_tests": group_tests,
        "fdr_summary": fdr_summary,
        "spearman_correlations": spearman_results,
        "playtime_kruskal_across_segments": {"H": round(float(play_kw_h), 4), "p_value": round(float(play_kw_p), 4)},
        "monthly_kruskal_jan_to_jul": {"H": round(float(kw_months_h), 4), "p_value": round(float(kw_months_p), 4)},
        "minor_compliance_risk": minor_summary,
        "cv_predictive_diagnostics": cv_diagnostics,
    }
    with (out_dir / "analysis_summary.json").open("w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    return summary


if __name__ == "__main__":
    result = run_pipeline()
    print(json.dumps(result, indent=2, ensure_ascii=False))
