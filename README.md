# Mobile Game In-App Purchases (IAP) — Revenue Concentration, Statistical Rigor & Telemetry Audit (Python + SciPy)

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![Stack: Pandas · SciPy · Scikit-Learn](https://img.shields.io/badge/Stack-Pandas%20%7C%20SciPy%20%7C%20Scikit--Learn-1B365D)](src/iap_analytics/pipeline.py)
[![QA: Pytest](https://img.shields.io/badge/QA-Pytest-0A9EDC?logo=pytest&logoColor=white)](tests/test_pipeline.py)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Author: Bùi Nhất Phong](https://img.shields.io/badge/Author-B%C3%B9i%20Nh%E1%BA%A5t%20Phong-0072B2)](https://github.com/bnphongdata)

> **TL;DR:** End-to-end statistical forensics and telemetry audit across **3,024 mobile game players** (`2,888` recorded payers totaling **$296,259.31** from `2025-01-01` to `2025-08-13`). Built with Python, SciPy, and Scikit-Learn, the analysis exposes severe Whale concentration (**Gini = 0.8743**; **2.18%** Whales generate **59.27%** of revenue), proves via **Benjamini-Hochberg FDR** (`0/27` countries, `0/15` genres significant) and **5-fold CV** (`ROC-AUC = 0.49–0.51`) that static demographics do not predict spend tiers, and flags **$39,472.41** in under-18 minor spend alongside a partial-month artifact and cross-OS payment leakage. Authored by **Bùi Nhất Phong** (`bnphongdata`).

---

## Table of Contents

- [Executive Summary & Key Metrics](#executive-summary--key-metrics)
- [Architecture & Analytical Workflow](#architecture--analytical-workflow)
- [Data Quality & Reconciliation Audit](#data-quality--reconciliation-audit)
- [Key Analytical Findings](#key-analytical-findings)
- [Visual Analytics Gallery](#visual-analytics-gallery)
- [Deliverables & Documentation](#deliverables--documentation)
- [Repository Structure](#repository-structure)
- [Quickstart & Reproduction](#quickstart--reproduction)
- [Author & License](#author--license)

---

## Executive Summary & Key Metrics

| KPI / Diagnostic Metric | Verified Value | Business & Analytical Meaning |
|---|---:|---|
| **Total Player Records** | `3,024` | `2,888` with recorded purchase telemetry + `136` missing all 4 purchase fields |
| **Total Recorded IAP Revenue** | `$296,259.31` | Sum over `2,888` recorded payers (never zero-filling `136` missing-telemetry rows) |
| **Median vs. Mean Spend** | `$11.98` vs. `$102.58` | Mean overstates typical player spend by `8.56×` (`Skewness = 7.70`, `IQR = $11.78`) |
| **5% Winsorized Mean** | `$48.16` | Robust central metric trimming top/bottom 5% extremes |
| **Gini Concentration Index** | `0.8743` | Top `1%` (`29` users) hold `39.09%`; Top `10%` (`289` users) hold `85.56%` of revenue |
| **Whale Revenue Share** | `59.27%` (`$175,583.14`) | Driven by just `63` Whales (`2.18%` of payers; median `$2,620.84`, max `$4,964.45`) |
| **BH-FDR Significant Countries / Genres** | `0 / 27` & `0 / 15` | Apparent mean leaders (`Afghanistan $228`, `Racing $160`) are small-sample Whale noise |
| **5-Fold CV High-Spender ROC-AUC** | `0.5136` (Logit) / `0.4910` (RF) | Static demographics & session totals carry no out-of-sample predictive lift |
| **Under-18 Minor Exposure (`13–17`)** | `$39,472.41` (`13.32%`) | `318` minor payers, including `9` minor Whales spending `$25,623.04` (max `$4,931.98`) |

---

## Architecture & Analytical Workflow

Because this dataset is a compact `355 KB` single-table snapshot (`3,024` rows), an adaptive **Tier A Lightweight Pipeline** was selected—avoiding unnecessary distributed lakehouse or BI semantic-layer bloat while preserving full statistical rigor and automated reconciliation tests.

```mermaid
flowchart LR
    A["Raw CSV<br/>(3,024 rows × 13 cols)"] --> B["Ingestion & Audit<br/>(UUIDv4, YYYY-MM-DD, Null Blocks)"]
    B --> C["Clean Dataset<br/>data/processed/iap_clean.csv"]
    C --> D["Statistical Forensics<br/>(Median/IQR, Gini, MWU, BH-FDR, 5-Fold CV)"]
    D --> E["Verified Outputs<br/>reports/outputs/*.json & *.csv"]
    E --> F["200-DPI Visuals<br/>reports/figures/*.png"]
    E --> G["Executive DOCX (VI)<br/>reports/Mobile_Game_IAP_Analysis_VI.docx"]
    E --> H["Pytest Quality Gates<br/>tests/test_pipeline.py"]
```

| Layer | Technology | Rationale |
|---|---|---|
| **Data & Modeling** | `pandas`, `numpy`, `scikit-learn` | Fast, deterministic in-memory processing and 5-fold CV signal verification |
| **Statistics** | `scipy.stats` + custom `stats_helpers.py` | Non-parametric tests (`Kruskal-Wallis`, `Mann-Whitney U`, `Cliff's Delta`), `Wilson 95% CI`, `Bootstrap`, `BH-FDR` |
| **Visualization** | `matplotlib` (200 DPI) | Colorblind-safe Navy/Slate/Teal/Amber/Crimson grammar with action titles and direct labels |
| **Executive Delivery** | `python-docx` + Markdown | Clean Vietnamese executive report plus structured documentation (`docs/`) |
| **Automated QA** | `pytest` | Enforces exact revenue reconciliation, segment boundaries, and pipeline idempotency |

---

## Data Quality & Reconciliation Audit

Full audit rules and SQL/Python lineage are documented in [data_lineage_and_cleaning.md](docs/data_lineage_and_cleaning.md) and [kpi_framework.md](docs/kpi_framework.md).

| Cohort / Segment | Users (`n`) | % of Payers | Recorded Revenue (USD) | % of Revenue | Median (USD) | Range (USD) |
|---|---:|---:|---:|---:|---:|---|
| **Minnow** (`has_purchase_record = True`) | `2,433` | `84.25%` | `$24,387.37` | `8.23%` | `$10.09` | `$0.00 – $20.00` |
| **Dolphin** (`has_purchase_record = True`) | `392` | `13.57%` | `$96,288.80` | `32.50%` | `$244.59` | `$20.53 – $497.91` |
| **Whale** (`has_purchase_record = True`) | `63` | `2.18%` | `$175,583.14` | `59.27%` | `$2,620.84` | `$608.21 – $4,964.45` |
| **Subtotal: Recorded Payers** | **`2,888`** | **`100.00%`** | **`$296,259.31`** | **`100.00%`** | **`$11.98`** | **`$0.00 – $4,964.45`** |
| **Missing Purchase Block** (`4` cols null together) | `136` | — | `N/A (excluded)` | — | — | `111 Minnow, 20 Dolphin, 5 Whale` |
| **Total Player Records** | **`3,024`** | — | **`$296,259.31`** | — | — | — |

Key forensic flags identified before modeling:
1. **Partial End Month (`2025-08`):** Observations end on `2025-08-13` (13 days). Raw August revenue drops to `$15,385.47` vs. July's `$47,521.38`, yet normalized daily run-rate (`$1,183.50/day`) aligns with the Jan–Jul baseline (`$1,125.82 – $1,697.78/day`, Kruskal `p = 0.578`).
2. **Cross-OS Payment Telemetry Leakage:** `214` Android users record `Apple Pay` and `169` iOS users record `Google Pay` (`Chi2 = 1.93, p = 0.926`), confirming statistical independence between `Device` and `PaymentMethod`.
3. **Co-occurring Null Block:** `136` rows (`4.50%`) miss all 4 purchase columns simultaneously while retaining `SpendingSegment` labels.

---

## Key Analytical Findings

1. **Extreme Whale Dependency (`Gini = 0.8743`):** Just `2.18%` of payers (`63` Whales) generate `59.27%` of revenue, while `84.25%` (`2,433` Minnows) generate only `8.23%`. Any retention slippage among the top `2%` (`58` users = `58.00%` of revenue) directly threatens monthly cash flow.
2. **Apparent Country & Genre Winners Are Small-Sample Noise:** Although `Afghanistan` (`$227.54` mean) and `Racing` (`$160.24` mean) top naive rankings, **Kruskal-Wallis** (`p = 0.113` and `p = 0.739`) and **Benjamini-Hochberg FDR** (`0/27` countries significant, `min q = 0.311`; `0/15` genres significant, `min q = 0.211`) prove medians remain flat (`$10–$15`) everywhere—mean spikes reflect 2–8 lucky Whales.
3. **Device Gap Is Negligible (`iOS` vs. `Android`):** While Mann-Whitney yields borderline `p = 0.0496`, **Cliff's Delta = `0.0433` (negligible)**, median difference is just `+$1.27` (`95% CI: [$0.35, $2.16]`), and the bootstrap 95% CI for mean difference (`[-$17.82, +$51.04]`) crosses zero.
4. **Static Demographics & Session Totals Cannot Predict Spenders:** Spearman correlations with `InAppPurchaseAmount` are near zero for `Age` (`-0.006`), `SessionCount` (`+0.007`), `AverageSessionLength` (`-0.009`), and `FirstPurchaseDaysAfterInstall` (`+0.009`). Out-of-fold 5-fold CV `ROC-AUC` is `0.5136` (Logistic Regression) and `0.4910` (Random Forest), while Ridge `R² = -0.0318`. Granular in-game event telemetry is required to predict Whale conversion.
5. **Under-18 Compliance & Chargeback Exposure:** `318` payers aged `13–17` account for `$39,472.41` (`13.32%` of total revenue), including `9` minor Whales spending `$25,623.04` via Credit Card, Debit Card, PayPal, and Carrier Billing.

<details>
<summary>Detailed Statistical Test Summary & Method-Fit Exclusions</summary>

| Test / Diagnostic | Scope | Statistic | p-value / Effect | Decision |
|---|---|---|---|---|
| Kruskal-Wallis (`Spend ~ Country`) | `27` countries | `H = 34.96` | `p = 0.1126` | No significant country effect |
| Kruskal-Wallis (`Spend ~ GameGenre`) | `15` genres | `H = 10.31` | `p = 0.7391` | No significant genre effect |
| Kruskal-Wallis (`Spend ~ Gender`) | `3` genders | `H = 0.75` | `p = 0.6887` | No significant gender effect |
| Kruskal-Wallis (`Spend ~ PaymentMethod`) | `7` methods | `H = 3.35` | `p = 0.7644` | No significant payment effect |
| Mann-Whitney U (`iOS` vs `Android`) | `1,166` vs `1,666` | `U = 1,013,331.5` | `p = 0.0496`, `δ = 0.043` | Negligible practical effect |
| Kruskal-Wallis (`Jan–Jul 2025` full months) | `7` months | `H = 4.74` | `p = 0.5776` | Stable monthly spend distribution |

*Explicitly Skipped Methods (Method-Fit Discipline):* **Kitagawa Mix-Shift** (no meaningful aggregate rate gap across balanced subgroups), **STL / ACF Time-Series** (only 7 complete monthly snapshots of `LastPurchaseDate`, below the 12–24 period minimum), **BG/NBD + Gamma-Gamma CLV** (cross-sectional snapshot without individual repeat-order history), and **K-Means Clustering** (spend tiers already cleanly partition non-overlapping uniform intervals).

</details>

---

## Visual Analytics Gallery

| Revenue Concentration & Lorenz Curve | Skewed Spend Distribution & Tier Ranges |
|---|---|
| ![Pareto revenue concentration and Lorenz curve showing 2.2% Whales generating 59.3% of mobile game IAP revenue with Gini 0.874](reports/figures/01_revenue_pareto_concentration.png) | ![Log-scale IAP spend histogram showing Mean $102.58 vs Median $11.98 and clean Minnow Dolphin Whale spend bounds](reports/figures/02_spend_distribution_skew_by_tier.png) |

| Country & Genre Mean Trap vs. Flat Medians | Monthly Revenue vs. Daily Run-Rate (Partial Aug) |
|---|---|
| ![Top 10 countries and game genres comparing Whale-inflated mean spend against flat medians with zero BH-FDR significant groups](reports/figures/03_country_genre_mean_vs_median_trap.png) | ![Monthly revenue bars from Jan to Aug 2025 with hatched 13-day August partial month and steady daily run-rate line](reports/figures/04_monthly_runrate_and_partial_aug.png) |

| Telemetry Cross-OS Leakage & Minor Compliance Risk | |
|---|---|
| ![Device vs PaymentMethod heatmap exposing 214 Apple Pay on Android and 169 Google Pay on iOS alongside $39,472 under-18 minor spend](reports/figures/05_telemetry_audit_and_minor_risk.png) | **Key Takeaway:** Fix event & payment-channel logging, gate minor high-spend exposure (`9` Whales aged `13–17`), and instrument gameplay progression events before building predictive Whale models. |

---

## Deliverables & Documentation

- **Power BI Project (`.pbip` + TMDL + 3-Page Vietnamese PBIR):** [MobileGameIAP.pbip](bi/powerbi_project/MobileGameIAP.pbip)
- **Vietnamese Executive Report (`.docx`):** [Mobile_Game_IAP_Analysis_VI.docx](reports/Mobile_Game_IAP_Analysis_VI.docx)
- **KPI Framework & Driver Tree:** [kpi_framework.md](docs/kpi_framework.md)
- **Data Lineage & Cleaning Audit:** [data_lineage_and_cleaning.md](docs/data_lineage_and_cleaning.md)
- **Machine-Readable Audit & Summaries:** [analysis_summary.json](reports/outputs/analysis_summary.json), [data_quality_audit.json](reports/outputs/data_quality_audit.json), [segment_summary.csv](reports/outputs/segment_summary.csv)

---

## Repository Structure

```text
Mobile Game In-App Purchases/
├── bi/
│   └── powerbi_project/
│       ├── data/                                   # Gold Star Schema CSVs (en-US UTF-8)
│       ├── MobileGameIAP.pbip                      # Power BI Desktop entry point
│       ├── MobileGameIAP.SemanticModel/            # Official TMDL exported via Power BI MCP
│       └── MobileGameIAP.Report/                   # 3 Desktop Vietnamese pages (1280×720)
├── data/
│   └── processed/
│       └── iap_clean.csv
├── docs/
│   ├── data_lineage_and_cleaning.md
│   └── kpi_framework.md
├── reports/
│   ├── figures/
│   │   ├── 01_revenue_pareto_concentration.png
│   │   ├── 02_spend_distribution_skew_by_tier.png
│   │   ├── 03_country_genre_mean_vs_median_trap.png
│   │   ├── 04_monthly_runrate_and_partial_aug.png
│   │   └── 05_telemetry_audit_and_minor_risk.png
│   ├── outputs/
│   │   ├── analysis_summary.json
│   │   ├── country_breakdown.csv
│   │   ├── data_quality_audit.json
│   │   ├── gamegenre_breakdown.csv
│   │   ├── monthly_runrate.csv
│   │   └── segment_summary.csv
│   └── Mobile_Game_IAP_Analysis_VI.docx
├── src/
│   └── iap_analytics/
│       ├── __init__.py
│       ├── charts.py
│       ├── pipeline.py
│       ├── report_vi.py
│       └── stats_helpers.py
├── tests/
│   └── test_pipeline.py
├── .gitignore
├── LICENSE
├── mobile_game_inapp_purchases.csv
├── pyproject.toml
└── README.md
```

---

## Quickstart & Reproduction

```powershell
# 1. Run full cleaning, statistical forensics, and reconciliation pipeline
$env:PYTHONPATH = "src"
python -m iap_analytics.pipeline

# 2. Regenerate all 5 executive 200-DPI charts
python -m iap_analytics.charts

# 3. Rebuild Vietnamese executive DOCX report & Power BI PBIR
python -m iap_analytics.report_vi
python -m iap_analytics.pbi_build_report

# 4. Run automated reconciliation & statistical tests
python -m pytest -v
```

---

## Author & License

- **Author:** Bùi Nhất Phong (`bnphongdata`)
- **Dataset:** `mobile_game_inapp_purchases.csv` (`3,024` player records, `2025-01-01` – `2025-08-13`)
- **License:** Released under the [MIT License](LICENSE).
