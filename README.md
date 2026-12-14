# Mobile Game In-App Purchases (IAP) — Revenue Concentration, Statistical Forensics & Telemetry Audit (Python + SciPy)

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![Stack: Pandas · SciPy · Scikit-Learn](https://img.shields.io/badge/Stack-Pandas%20%7C%20SciPy%20%7C%20Scikit--Learn-1B365D)](src/iap_analytics/pipeline.py)
[![QA: Pytest](https://img.shields.io/badge/QA-Pytest-0A9EDC?logo=pytest&logoColor=white)](tests/test_pipeline.py)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Author: Bùi Nhất Phong](https://img.shields.io/badge/Author-B%C3%B9i%20Nh%E1%BA%A5t%20Phong-0072B2)](https://github.com/bnphongdata)

> **Tóm tắt:** Nghiên cứu phân tích doanh thu In-App Purchases (IAP), kiểm định thống kê phi tham số, đối chiếu SQL độc lập và kiểm toán dữ liệu trên **3,024 người chơi game di động** (`2,888` người chơi có giao dịch với tổng doanh thu **$296,259.31** từ `2025-01-01` đến `2025-08-13`). Kết quả cho thấy mức độ tập trung cực đoan vào nhóm Whale (**Gini = 0.8743**; **2.18%** Whale tạo **59.27%** doanh thu), chứng minh nhân khẩu học tĩnh và tổng thời lượng chơi (`p = 0.7759`) không dự đoán được nhóm chi cao (`ROC-AUC = 0.50–0.51`), đồng thời cảnh báo **$39,472.41** chi tiêu từ nhóm vị thành niên (`13–17` tuổi), tháng 8 chưa đủ kỳ (`13` ngày) và `383` giao dịch lệch kênh thanh toán theo hệ điều hành. Tác giả: **Bùi Nhất Phong** (`bnphongdata`).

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
| **Median Playtime Across Tiers** | `186.7m` / `186.4m` / `172.0m` | Whales do not play longer (`Kruskal p = 0.7759`; `Spearman rho = -0.0093`) |
| **5-Fold CV High-Spender ROC-AUC** | `0.5119` (Logit) / `0.4955` (RF) | Static demographics & session totals carry no out-of-sample predictive lift |
| **Under-18 Minor Exposure (`13–17`)** | `$39,472.41` (`13.32%`) | `318` minor payers, including `9` minor Whales spending `$25,623.04` (max `$4,931.98`) |

---

## Architecture & Analytical Workflow

Because this dataset is a compact `355 KB` single-table snapshot (`3,024` rows), the analytics stack combines **SQL (`sqlite3`)** and **Python (`Pandas · SciPy · Scikit-Learn`)** with independent cross-validation (`0` discrepancies), a 7-scenario sensitivity suite, 200-DPI executive visuals, a 3-page Star Schema Power BI `.pbip` dashboard, and automated `pytest` checks.

```mermaid
flowchart LR
    A["Raw CSV<br/>(3,024 rows × 13 cols)"] --> B["Ingestion & Audit<br/>(UUIDv4, YYYY-MM-DD, Null Blocks)"]
    B --> C["Clean Dataset<br/>data/processed/iap_clean.csv"]
    C --> D["SQL + Python Analysis<br/>(Median/IQR, Gini, MWU, BH-FDR, 5-Fold CV)"]
    D --> E["Cross-Check & Sensitivity<br/>(SQLite Parity & 7 Scenarios)"]
    E --> F["200-DPI Visuals & Power BI<br/>reports/figures/*.png + MobileGameIAP.pbip"]
    E --> G["Executive DOCX (VI)<br/>reports/Mobile_Game_IAP_Analysis_VI.docx"]
    E --> H["Automated QA<br/>tests/test_pipeline.py"]
```

---

## Data Quality & Reconciliation Audit

Full audit rules and lineage are documented in [data_lineage_and_cleaning.md](docs/data_lineage_and_cleaning.md) and [kpi_framework.md](docs/kpi_framework.md).

| Cohort / Segment | Users (`n`) | % of Payers | Recorded Revenue (USD) | % of Revenue | Median (USD) | Range (USD) |
|---|---:|---:|---:|---:|---:|---|
| **Minnow** (`has_purchase_record = True`) | `2,433` | `84.25%` | `$24,387.37` | `8.23%` | `$10.09` | `$0.00 – $20.00` |
| **Dolphin** (`has_purchase_record = True`) | `392` | `13.57%` | `$96,288.80` | `32.50%` | `$244.59` | `$20.53 – $497.91` |
| **Whale** (`has_purchase_record = True`) | `63` | `2.18%` | `$175,583.14` | `59.27%` | `$2,620.84` | `$608.21 – $4,964.45` |
| **Subtotal: Recorded Payers** | **`2,888`** | **`100.00%`** | **`$296,259.31`** | **`100.00%`** | **`$11.98`** | **`$0.00 – $4,964.45`** |
| **Missing Purchase Block** (`4` cols null together) | `136` | — | `N/A (excluded)` | — | — | `111 Minnow, 20 Dolphin, 5 Whale` |
| **Total Player Records** | **`3,024`** | — | **`$296,259.31`** | — | — | — |

---

## Key Analytical Findings

1. **Extreme Whale Dependency (`Gini = 0.8743`):** Just `2.18%` of payers (`63` Whales) generate `59.27%` of revenue, while `84.25%` (`2,433` Minnows) generate only `8.23%`. Top `2%` (`58` users) hold `58.00%` (`$171,822.49`).
2. **Apparent Country & Genre Winners Are Small-Sample Whale Noise:** **Kruskal-Wallis** (`p = 0.1126` Country; `p = 0.7391` Genre) and **Benjamini-Hochberg FDR** (`0/27` countries, `min q = 0.3108`; `0/15` genres, `min q = 0.2110`) confirm medians stay flat (`$10–$15`) everywhere. Even `India` (`2.2×` sample size, `234` payers = `$34,204.13`) has an indistinguishable High-Spender rate (`17.52%` vs. `15.77%`, Fisher `p = 0.5134`).
3. **Device Gap Is Negligible (`iOS` vs. `Android`):** Mann-Whitney yields `p = 0.0496`, but **Cliff's Delta = `0.0433` (negligible)**, median difference is `+$1.27` (`95% CI: [$0.35, $2.16]`), and the mean difference bootstrap 95% CI (`[-$17.82, +$51.04]`) crosses zero.
4. **Playtime & Static Demographics Do Not Predict Spend:** Total playtime (`SessionCount × AverageSessionLength`) is uniform across Minnow (`186.7m`), Dolphin (`186.4m`), and Whale (`172.0m`, `p = 0.7759`). Over `54%` (`1,570 / 2,888`) first purchase on Days `15–30`, yet High-Spender share remains flat (`12.0%–17.9%`). 5-fold CV `ROC-AUC` is `0.5119` (Logit) and `0.4955` (RF); Ridge `R² = -0.0329`.
5. **Three Data & Compliance Flags:** `2025-08` is a 13-day partial month (`$1,183.50/day` normal run-rate); `383` rows exhibit cross-OS payment leakage (`214` Apple Pay on Android, `169` Google Pay on iOS, `Chi2 p = 0.926`); and `318` minor payers aged `13–17` generate `$39,472.41` (`13.32%`), including `9` minor Whales (`$25,623.04`).

<details>
<summary>Method-Fit Discipline: Explicitly Skipped Methods</summary>

- **Kitagawa Mix-Shift Decomposition:** Skipped — no meaningful aggregate rate gap across balanced subgroups (`p > 0.13` across segment proportions).
- **STL / ACF Time-Series:** Skipped — only `7` complete monthly buckets of `LastPurchaseDate` (`Jan–Jul 2025`), below the `12–24` period minimum.
- **BG/NBD + Gamma-Gamma CLV / Survival:** Skipped — cross-sectional player snapshot without repeat-order transaction logs.
- **K-Means Clustering:** Skipped — `SpendingSegment` already partitions bounded, non-overlapping spend tiers (`Minnow $0–20`, `Dolphin $20.53–497.91`, `Whale $608.21–4,964.45`).

</details>

---

## Visual Analytics Gallery

| Revenue Concentration & Lorenz Curve | Skewed Spend Distribution & Tier Ranges |
|---|---|
| ![Pareto revenue concentration and Lorenz curve showing 2.2% Whales generating 59.3% of mobile game IAP revenue with Gini 0.874](reports/figures/01_revenue_pareto_concentration.png) | ![Log-scale IAP spend histogram showing Mean $102.58 vs Median $11.98 and clean Minnow Dolphin Whale spend bounds](reports/figures/02_spend_distribution_skew_by_tier.png) |

| Country & Genre Mean Trap vs. Flat Medians | Monthly Revenue vs. Daily Run-Rate (Partial Aug) |
|---|---|
| ![Top 10 countries and game genres comparing Whale-inflated mean spend against flat medians with zero BH-FDR significant groups](reports/figures/03_country_genre_mean_vs_median_trap.png) | ![Monthly revenue bars from Jan to Aug 2025 with hatched 13-day August partial month and steady daily run-rate line](reports/figures/04_monthly_runrate_and_partial_aug.png) |

| Telemetry Cross-OS Leakage & Minor Compliance Risk | Playtime Equality & Conversion Day Timing |
|---|---|
| ![Device vs PaymentMethod heatmap exposing 214 Apple Pay on Android and 169 Google Pay on iOS alongside $39,472 under-18 minor spend](reports/figures/05_telemetry_audit_and_minor_risk.png) | ![Total playtime boxplot across tiers showing equal median hours and bar chart showing 54% of payers convert in Days 15 to 30](reports/figures/06_playtime_and_conversion_timing.png) |

---

## Deliverables & Documentation

- **Power BI Project (`.pbip` + Star Schema TMDL + 3-Page Bento Report):** [MobileGameIAP.pbip](bi/powerbi_project/MobileGameIAP.pbip)
- **Vietnamese Executive Report (`.docx`):** [Mobile_Game_IAP_Analysis_VI.docx](reports/Mobile_Game_IAP_Analysis_VI.docx)
- **SQL Exploration, Cleaning & Analysis:** [01_exploration.sql](sql/01_exploration.sql), [02_cleaning.sql](sql/02_cleaning.sql), [03_analysis.sql](sql/03_analysis.sql)
- **Business & Data Documentation:** [business_requirements.md](docs/business_requirements.md), [data_dictionary.md](docs/data_dictionary.md), [eda_report.md](docs/eda_report.md), [data_lineage_and_cleaning.md](docs/data_lineage_and_cleaning.md), [kpi_framework.md](docs/kpi_framework.md), [validation_and_sensitivity.md](docs/validation_and_sensitivity.md), [dashboard_documentation.md](docs/dashboard_documentation.md)
- **Machine-Readable Audit & Summaries:** [analysis_summary.json](reports/outputs/analysis_summary.json), [validation_summary.json](reports/outputs/validation_summary.json), [data_quality_audit.json](reports/outputs/data_quality_audit.json), [segment_summary.csv](reports/outputs/segment_summary.csv), [first_purchase_timing.csv](reports/outputs/first_purchase_timing.csv)

---

## Repository Structure

```text
Mobile Game In-App Purchases/
├── .github/workflows/ci.yml
├── bi/
│   └── powerbi_project/
│       ├── data/                                   # Gold Star Schema CSVs (en-US UTF-8)
│       ├── MobileGameIAP.pbip                      # Power BI Desktop entry point
│       ├── MobileGameIAP.SemanticModel/            # Star Schema TMDL semantic model
│       └── MobileGameIAP.Report/                   # 3-page Bento PBIR report & CanvasBg SVGs
├── data/
│   └── processed/
│       └── iap_clean.csv
├── docs/
│   ├── business_requirements.md
│   ├── dashboard_documentation.md
│   ├── data_dictionary.md
│   ├── data_lineage_and_cleaning.md
│   ├── eda_report.md
│   ├── kpi_framework.md
│   └── validation_and_sensitivity.md
├── reports/
│   ├── figures/
│   │   ├── 01_revenue_pareto_concentration.png
│   │   ├── 02_spend_distribution_skew_by_tier.png
│   │   ├── 03_country_genre_mean_vs_median_trap.png
│   │   ├── 04_monthly_runrate_and_partial_aug.png
│   │   ├── 05_telemetry_audit_and_minor_risk.png
│   │   └── 06_playtime_and_conversion_timing.png
│   ├── outputs/
│   │   ├── analysis_summary.json
│   │   ├── country_breakdown.csv
│   │   ├── data_quality_audit.json
│   │   ├── first_purchase_timing.csv
│   │   ├── gamegenre_breakdown.csv
│   │   ├── monthly_runrate.csv
│   │   ├── segment_summary.csv
│   │   └── validation_summary.json
│   └── Mobile_Game_IAP_Analysis_VI.docx
├── sql/
│   ├── 01_exploration.sql
│   ├── 02_cleaning.sql
│   └── 03_analysis.sql
├── src/
│   └── iap_analytics/
│       ├── __init__.py
│       ├── charts.py
│       ├── pbi_build_report.py
│       ├── pbi_export_data.py
│       ├── pipeline.py
│       ├── report_vi.py
│       ├── stats_helpers.py
│       └── validation.py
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
# 1. Run cleaning, statistical forensics, and reconciliation pipeline
$env:PYTHONPATH = "src"
python -m iap_analytics.pipeline

# 2. Run independent SQL cross-validation and 7-scenario sensitivity suite
python -m iap_analytics.validation

# 3. Regenerate all 6 executive 200-DPI charts & Power BI .pbip report
python -m iap_analytics.charts
python -m iap_analytics.pbi_build_report

# 4. Rebuild Vietnamese executive DOCX report
python -m iap_analytics.report_vi

# 5. Run automated reconciliation, SQL parity & statistical tests
python -m pytest -v
```

---

## Author & License

- **Author:** Bùi Nhất Phong (`bnphongdata`)
- **Dataset:** `mobile_game_inapp_purchases.csv` (`3,024` player records, `2025-01-01` – `2025-08-13`)
- **License:** Released under the [MIT License](LICENSE).
