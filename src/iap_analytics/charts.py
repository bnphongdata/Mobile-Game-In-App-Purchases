"""Generate 6 publication-grade 200-DPI PNG figures for Mobile Game IAP analytics.

Author: Bùi Nhất Phong
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd

NAVY = "#1B365D"
SLATE = "#64748B"
LIGHT_SLATE = "#CBD5E1"
TEAL = "#0072B2"
AMBER = "#E69F00"
CRIMSON = "#D55E00"


def _apply_style() -> None:
    plt.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": "#CBD5E1",
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "axes.axisbelow": True,
            "grid.color": "#E2E8F0",
            "grid.linestyle": "--",
            "grid.linewidth": 0.7,
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.titlesize": 11.5,
            "axes.titleweight": "bold",
            "axes.labelsize": 10,
            "text.parse_math": False,
        }
    )


def generate_all_charts(
    clean_csv_path: Path | str = "data/processed/iap_clean.csv",
    outputs_dir: Path | str = "reports/outputs",
    figures_dir: Path | str = "reports/figures",
) -> list[Path]:
    """Build and save all 6 executive PNG charts at 200 DPI."""
    _apply_style()
    out_dir = Path(outputs_dir)
    fig_dir = Path(figures_dir)
    fig_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(clean_csv_path)
    payers = df[df["has_purchase_record"]].copy()
    seg_df = pd.read_csv(out_dir / "segment_summary.csv")
    country_df = pd.read_csv(out_dir / "country_breakdown.csv")
    genre_df = pd.read_csv(out_dir / "gamegenre_breakdown.csv")
    monthly_df = pd.read_csv(out_dir / "monthly_runrate.csv")
    timing_df = pd.read_csv(out_dir / "first_purchase_timing.csv")
    with (out_dir / "analysis_summary.json").open(encoding="utf-8") as f:
        summary = json.load(f)

    saved: list[Path] = []
    segs = ["Minnow", "Dolphin", "Whale"]
    seg_ordered = seg_df.set_index("SpendingSegment").loc[segs].reset_index()

    # 1. Pareto Concentration & Lorenz Curve
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.4), dpi=200)
    fig.suptitle(
        "Whales (2.2% of Payers) Generate 59.3% of Revenue — Severe Concentration Risk (Gini = 0.874)",
        fontsize=13,
        fontweight="bold",
        color=NAVY,
        y=0.98,
    )
    x = np.arange(len(segs))
    w = 0.36
    bars_u = ax1.bar(x - w / 2, seg_ordered["payer_share_pct"], width=w, color=SLATE, label="% of Payers (n = 2,888)")
    bars_r = ax1.bar(x + w / 2, seg_ordered["revenue_share_pct"], width=w, color=CRIMSON, label="% of Revenue ($296,259)")
    ax1.set_xticks(x)
    ax1.set_xticklabels([f"{s}\n(n={n:,})" for s, n in zip(segs, seg_ordered["paying_users"])])
    ax1.set_ylim(0, 100)
    ax1.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax1.set_title("User Share vs. Revenue Share by Tier", pad=10, color=NAVY)
    ax1.legend(frameon=False, loc="upper right")
    for b in bars_u:
        ax1.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.5, f"{b.get_height():.1f}%", ha="center", fontsize=9, color=SLATE, fontweight="bold")
    for b in bars_r:
        ax1.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.5, f"{b.get_height():.1f}%", ha="center", fontsize=9, color=CRIMSON, fontweight="bold")

    vals = np.sort(payers["InAppPurchaseAmount"].to_numpy())
    cum_users = np.insert(np.arange(1, len(vals) + 1) / len(vals) * 100.0, 0, 0.0)
    cum_rev = np.insert(np.cumsum(vals) / vals.sum() * 100.0, 0, 0.0)
    ax2.plot([0, 100], [0, 100], linestyle="--", color=SLATE, linewidth=1.2, label="Perfect Equality")
    ax2.plot(cum_users, cum_rev, color=NAVY, linewidth=2.5, label=f"Lorenz Curve (Gini = {summary['kpi_overview']['gini_coefficient']:.3f})")
    ax2.fill_between(cum_users, cum_rev, cum_users, color=TEAL, alpha=0.12)
    ax2.scatter([80, 90, 98], [7.42, 14.44, 42.0], color=CRIMSON, zorder=5, s=45)
    ax2.annotate("Top 20% hold 92.6% rev", xy=(80, 7.42), xytext=(38, 22), arrowprops={"arrowstyle": "->", "color": CRIMSON}, fontsize=9, color=CRIMSON, fontweight="bold")
    ax2.annotate("Top 10% hold 85.6% rev", xy=(90, 14.44), xytext=(45, 38), arrowprops={"arrowstyle": "->", "color": CRIMSON}, fontsize=9, color=CRIMSON, fontweight="bold")
    ax2.annotate("Top 2% hold 58.0% rev", xy=(98, 42.0), xytext=(52, 58), arrowprops={"arrowstyle": "->", "color": NAVY}, fontsize=9, color=NAVY, fontweight="bold")
    ax2.set_xlabel("Cumulative % of Paying Players (Low → High)")
    ax2.set_ylabel("Cumulative % of Revenue")
    ax2.set_xlim(0, 100)
    ax2.set_ylim(0, 100)
    ax2.set_title("Revenue Lorenz Curve & Pareto Tail", pad=10, color=NAVY)
    ax2.legend(frameon=False, loc="upper left")
    fig.text(0.01, 0.01, "Source: mobile_game_inapp_purchases.csv (n = 2,888 payers; 136 null-purchase rows excluded).", fontsize=8, color=SLATE)
    fig.tight_layout(rect=[0, 0.03, 1, 0.93])
    p1 = fig_dir / "01_revenue_pareto_concentration.png"
    fig.savefig(p1, dpi=200)
    plt.close(fig)
    saved.append(p1)

    # 2. Spend Distribution Skew
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.4), dpi=200)
    fig.suptitle(
        "Mean Spend ($102.58) Overstates Typical Player Spend ($11.98 Median) by 8.6×",
        fontsize=13,
        fontweight="bold",
        color=NAVY,
        y=0.98,
    )
    pos_spend = payers["InAppPurchaseAmount"].clip(lower=0.1)
    bins = np.logspace(np.log10(0.5), np.log10(6000), 42)
    ax1.hist(pos_spend, bins=bins, color=TEAL, alpha=0.82, edgecolor="white", linewidth=0.5)
    ax1.set_xscale("log")
    ax1.xaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    med_v = summary["kpi_overview"]["iap_distribution"]["median"]
    mean_v = summary["kpi_overview"]["iap_distribution"]["mean"]
    win_v = summary["kpi_overview"]["iap_distribution"]["winsorized_mean_5pct"]
    ax1.axvline(med_v, color=NAVY, linestyle="-", linewidth=2.2, label=f"Median: ${med_v:.2f}")
    ax1.axvline(win_v, color=AMBER, linestyle="-.", linewidth=2.0, label=f"5% Winsorized Mean: ${win_v:.2f}")
    ax1.axvline(mean_v, color=CRIMSON, linestyle="--", linewidth=2.2, label=f"Mean: ${mean_v:.2f}")
    ax1.set_xlabel("In-App Purchase Amount (USD, Log Scale)")
    ax1.set_ylabel("Number of Paying Players")
    ax1.set_title("Three Distinct Spend Regimes (Skewness = 7.70)", pad=10, color=NAVY)
    ax1.legend(frameon=False, loc="upper right", fontsize=9)

    tier_data = [payers.loc[payers["SpendingSegment"] == s, "InAppPurchaseAmount"].to_numpy() for s in segs]
    bp = ax2.boxplot(
        tier_data,
        tick_labels=segs,
        patch_artist=True,
        widths=0.45,
        medianprops={"color": "white", "linewidth": 2.2},
        boxprops={"linewidth": 1.2},
    )
    for patch, c in zip(bp["boxes"], [SLATE, TEAL, CRIMSON]):
        patch.set_facecolor(c)
        patch.set_alpha(0.88)
    ax2.set_yscale("log")
    ax2.set_ylim(0.5, 22000)
    ax2.yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    ax2.set_ylabel("In-App Purchase Amount (USD, Log Scale)")
    ax2.set_title("Bounded Spend Tiers (0 Within-Tier MAD Outliers)", pad=10, color=NAVY)
    for idx, row in seg_ordered.iterrows():
        ax2.text(
            idx + 1,
            row["max_usd"] * 1.18,
            f"Med: ${row['median_usd']:,.2f}\nIQR: ${row['iqr_usd']:,.2f}",
            ha="center",
            va="bottom",
            fontsize=8.5,
            color=NAVY,
            fontweight="bold",
        )
    fig.text(0.01, 0.01, "Note: Minnow ($0–$20), Dolphin ($20.53–$497.91), and Whale ($608.21–$4,964.45) form clean non-overlapping ranges.", fontsize=8, color=SLATE)
    fig.tight_layout(rect=[0, 0.03, 1, 0.93])
    p2 = fig_dir / "02_spend_distribution_skew_by_tier.png"
    fig.savefig(p2, dpi=200)
    plt.close(fig)
    saved.append(p2)

    # 3. Country & Genre Mean Trap
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.8), dpi=200)
    fig.suptitle(
        "Apparent Country & Genre Winners Are Small-Sample Whale Noise (BH-FDR: 0 Significant)",
        fontsize=13,
        fontweight="bold",
        color=NAVY,
        y=0.98,
    )
    top_c = country_df.sort_values("mean_usd", ascending=False).head(10).iloc[::-1]
    y_c = np.arange(len(top_c))
    ax1.barh(y_c + 0.18, top_c["mean_usd"], height=0.36, color=AMBER, label="Mean Spend (USD)")
    ax1.barh(y_c - 0.18, top_c["median_usd"], height=0.36, color=NAVY, label="Median Spend (USD)")
    ax1.set_yticks(y_c)
    ax1.set_yticklabels([f"{r['Country']} ({int(r['whales'])}W/{int(r['payers'])})" for _, r in top_c.iterrows()], fontsize=9)
    ax1.set_xlim(0, 275)
    ax1.xaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    ax1.set_title("Top 10 Countries by Mean Spend (Kruskal p = 0.113)", pad=10, color=NAVY)
    ax1.legend(frameon=False, loc="lower right", fontsize=9)
    for idx, (_, r) in enumerate(top_c.iterrows()):
        ax1.text(r["mean_usd"] + 3, idx + 0.18, f"${r['mean_usd']:.0f}", va="center", fontsize=8, color="#9A5B00", fontweight="bold")
        ax1.text(r["median_usd"] + 3, idx - 0.18, f"${r['median_usd']:.1f}", va="center", fontsize=8, color=NAVY)

    top_g = genre_df.sort_values("mean_usd", ascending=False).head(10).iloc[::-1]
    y_g = np.arange(len(top_g))
    ax2.barh(y_g + 0.18, top_g["mean_usd"], height=0.36, color=CRIMSON, label="Mean Spend (USD)")
    ax2.barh(y_g - 0.18, top_g["median_usd"], height=0.36, color=TEAL, label="Median Spend (USD)")
    ax2.set_yticks(y_g)
    ax2.set_yticklabels([f"{r['GameGenre']} ({int(r['whales'])}W/{int(r['payers'])})" for _, r in top_g.iterrows()], fontsize=9)
    ax2.set_xlim(0, 195)
    ax2.xaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    ax2.set_title("Top 10 Genres by Mean Spend (Kruskal p = 0.739)", pad=10, color=NAVY)
    ax2.legend(frameon=False, loc="lower right", fontsize=9)
    for idx, (_, r) in enumerate(top_g.iterrows()):
        ax2.text(r["mean_usd"] + 2.5, idx + 0.18, f"${r['mean_usd']:.0f}", va="center", fontsize=8, color=CRIMSON, fontweight="bold")
        ax2.text(r["median_usd"] + 2.5, idx - 0.18, f"${r['median_usd']:.1f}", va="center", fontsize=8, color=TEAL)
    fig.text(0.01, 0.01, "Labels show (Whales / Payers). BH-FDR across 27 countries (min q = 0.311) & 15 genres (min q = 0.211) finds 0 significant differences.", fontsize=8, color=SLATE)
    fig.tight_layout(rect=[0, 0.03, 1, 0.93])
    p3 = fig_dir / "03_country_genre_mean_vs_median_trap.png"
    fig.savefig(p3, dpi=200)
    plt.close(fig)
    saved.append(p3)

    # 4. Monthly Revenue vs Daily Run-Rate (2-Panel Stacked)
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11.5, 6.2), dpi=200, sharex=True, gridspec_kw={"height_ratios": [1.15, 1.0]})
    fig.suptitle(
        "August Revenue Dip Is a 13-Day Partial-Month Artifact — Daily Run-Rate Holds Steady",
        fontsize=13,
        fontweight="bold",
        color=NAVY,
        y=0.98,
    )
    m_x = np.arange(len(monthly_df))
    bar_colors = [LIGHT_SLATE if p else TEAL for p in monthly_df["is_partial_month"]]
    bars = ax1.bar(m_x, monthly_df["total_revenue_usd"], width=0.55, color=bar_colors, edgecolor="white")
    for b, is_p in zip(bars, monthly_df["is_partial_month"]):
        if is_p:
            b.set_hatch("//")
            b.set_edgecolor(SLATE)
    ax1.set_ylim(0, 62000)
    ax1.yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    ax1.set_ylabel("Monthly Revenue (USD)", color=NAVY, fontweight="bold")
    ax1.set_title("Monthly Total Recorded Revenue (Jan–Aug 2025)", pad=8, color=NAVY)
    for b, (_, r) in zip(bars, monthly_df.iterrows()):
        ax1.text(b.get_x() + b.get_width() / 2, b.get_height() + 1000, f"${r['total_revenue_usd']/1000:.1f}k ({int(r['whales'])}W)", ha="center", va="bottom", fontsize=8.8, color=SLATE if r["is_partial_month"] else NAVY, fontweight="bold")

    ax2.plot(m_x, monthly_df["daily_run_rate_usd"], color=CRIMSON, marker="o", linewidth=2.4, markersize=7)
    ax2.fill_between(m_x, monthly_df["daily_run_rate_usd"], 800, color=CRIMSON, alpha=0.08)
    ax2.set_xticks(m_x)
    ax2.set_xticklabels([f"{ym}\n(13d partial)" if is_p else ym for ym, is_p in zip(monthly_df["YearMonth"], monthly_df["is_partial_month"])], fontsize=9.5)
    ax2.set_ylim(800, 1950)
    ax2.yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}/d"))
    ax2.set_ylabel("Daily Run-Rate", color=CRIMSON, fontweight="bold")
    ax2.set_title("Normalized Daily Revenue Run-Rate ($/day) — Aug Matches Baseline", pad=8, color=NAVY)
    for idx, (_, r) in enumerate(monthly_df.iterrows()):
        ax2.text(idx, r["daily_run_rate_usd"] + 55, f"${r['daily_run_rate_usd']:,.0f}/d", ha="center", va="bottom", fontsize=8.8, color=CRIMSON, fontweight="bold")
    fig.text(0.01, 0.01, "Source: LastPurchaseDate (2025-01-01 to 2025-08-13). Full months Jan–Jul show no significant spend shift (Kruskal H = 4.74, p = 0.578).", fontsize=8, color=SLATE)
    fig.tight_layout(rect=[0, 0.03, 1, 0.94])
    p4 = fig_dir / "04_monthly_runrate_and_partial_aug.png"
    fig.savefig(p4, dpi=200)
    plt.close(fig)
    saved.append(p4)

    # 5. Telemetry Integrity & Minor Exposure
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.4), dpi=200)
    fig.suptitle(
        "Audit Flags: Cross-OS Payment Leakage (p = 0.926) & $39.5k Under-18 Minor Spend",
        fontsize=13,
        fontweight="bold",
        color=NAVY,
        y=0.98,
    )
    ct_dp = pd.crosstab(df["PaymentMethod"].dropna(), df.loc[df["PaymentMethod"].notna(), "Device"].dropna())[["Android", "iOS"]]
    ax1.imshow(ct_dp.to_numpy(), cmap="Blues", aspect="auto")
    ax1.set_xticks([0, 1])
    ax1.set_xticklabels(["Android", "iOS"], fontweight="bold")
    ax1.set_yticks(np.arange(len(ct_dp.index)))
    ax1.set_yticklabels(ct_dp.index, fontsize=9.5)
    ax1.grid(False)
    for i, pm in enumerate(ct_dp.index):
        for j, dev in enumerate(["Android", "iOS"]):
            val = int(ct_dp.loc[pm, dev])
            is_mismatch = (dev == "Android" and pm == "Apple Pay") or (dev == "iOS" and pm == "Google Pay")
            if is_mismatch:
                ax1.text(j, i, f"{val} (!)", ha="center", va="center", color=CRIMSON, fontweight="bold", fontsize=9.5, bbox={"boxstyle": "round,pad=0.22", "facecolor": "#FFF7ED", "edgecolor": CRIMSON, "linewidth": 1.0})
            else:
                ax1.text(j, i, f"{val}", ha="center", va="center", color="white" if val > 210 else NAVY, fontweight="bold", fontsize=10)
    ax1.set_title("Device × Payment Method (Chi2 p = 0.926)", pad=10, color=NAVY)

    age_order = ["13-17", "18-24", "25-34", "35-44", "45-54"]
    age_grp = payers[payers["age_group"].isin(age_order)].groupby("age_group").agg(revenue=("InAppPurchaseAmount", "sum"), whales=("SpendingSegment", lambda x: int((x == "Whale").sum())), payers=("UserID", "count")).reindex(age_order)
    ax_x = np.arange(len(age_order))
    abars = ax2.bar(ax_x, age_grp["revenue"], width=0.52, color=[CRIMSON if ag == "13-17" else TEAL for ag in age_order])
    ax2.set_xticks(ax_x)
    ax2.set_xticklabels([f"{ag}\n(n={int(p)})" for ag, p in zip(age_order, age_grp["payers"])])
    ax2.set_ylim(0, 92000)
    ax2.yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    ax2.set_ylabel("Total Revenue (USD)")
    ax2.set_title("Revenue & Whale Count by Age Group (13–17 Flagged)", pad=10, color=NAVY)
    for b, (ag, r) in zip(abars, age_grp.iterrows()):
        ax2.text(b.get_x() + b.get_width() / 2, b.get_height() + 1400, f"${r['revenue']:,.0f}\n({int(r['whales'])} Whales)", ha="center", va="bottom", fontsize=8.8, color=CRIMSON if ag == "13-17" else NAVY, fontweight="bold")
    fig.text(0.01, 0.01, "Left: (!) marks 214 Apple Pay on Android & 169 Google Pay on iOS. Right: 9 minor Whales (age 13–17) account for $25,623 of the $39,472 minor spend.", fontsize=8, color=SLATE)
    fig.tight_layout(rect=[0, 0.03, 1, 0.93])
    p5 = fig_dir / "05_telemetry_audit_and_minor_risk.png"
    fig.savefig(p5, dpi=200)
    plt.close(fig)
    saved.append(p5)

    # 6. Playtime Equality & First-Purchase Conversion Timing
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.4), dpi=200)
    fig.suptitle(
        "Whales Do Not Play Longer (p = 0.776) & 54% of Payers Convert After Day 14",
        fontsize=13,
        fontweight="bold",
        color=NAVY,
        y=0.98,
    )
    pt_data = [payers.loc[payers["SpendingSegment"] == s, "TotalPlaytimeMin"].to_numpy() for s in segs]
    bp2 = ax1.boxplot(pt_data, tick_labels=segs, patch_artist=True, widths=0.45, medianprops={"color": "white", "linewidth": 2.2})
    for patch, c in zip(bp2["boxes"], [SLATE, TEAL, CRIMSON]):
        patch.set_facecolor(c)
        patch.set_alpha(0.88)
    ax1.set_ylim(0, 650)
    ax1.set_ylabel("Total Playtime (Sessions × Avg Length, Min)")
    ax1.set_title("Playtime Distribution by Tier (Kruskal p = 0.776)", pad=10, color=NAVY)
    for idx, arr_pt in enumerate(pt_data):
        q75 = np.percentile(arr_pt, 75)
        ax1.text(idx + 1, q75 + 22, f"Med: {np.median(arr_pt):.1f}m", ha="center", va="bottom", fontsize=9, color=NAVY, fontweight="bold")

    tx = np.arange(len(timing_df))
    tbars = ax2.bar(tx, timing_df["revenue_share_pct"], width=0.54, color=TEAL)
    ax2.set_xticks(tx)
    ax2.set_xticklabels([f"{b}\n(n={int(n)})" for b, n in zip(timing_df["first_purchase_bucket"], timing_df["payers"])])
    ax2.set_ylim(0, 68)
    ax2.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax2.set_ylabel("Share of Total Revenue (%)")
    ax2.set_title("Revenue Share & High-Spender Rate by Conversion Day", pad=10, color=NAVY)
    for b, (_, r) in zip(tbars, timing_df.iterrows()):
        ax2.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.3, f"{r['revenue_share_pct']:.1f}%\n({r['high_spender_rate_pct']:.1f}% D+W)", ha="center", va="bottom", fontsize=8.5, color=NAVY, fontweight="bold")
    fig.text(0.01, 0.01, "D+W = Dolphin + Whale rate. TotalPlaytimeMin Spearman rho = -0.009 (p = 0.618); FirstPurchaseDays Spearman rho = +0.009 (p = 0.633).", fontsize=8, color=SLATE)
    fig.tight_layout(rect=[0, 0.03, 1, 0.93])
    p6 = fig_dir / "06_playtime_and_conversion_timing.png"
    fig.savefig(p6, dpi=200)
    plt.close(fig)
    saved.append(p6)

    return saved


if __name__ == "__main__":
    for p in generate_all_charts():
        print("Generated:", p)
