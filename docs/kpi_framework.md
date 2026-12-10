# KPI Framework & Single Source of Truth — Mobile Game IAP Analytics

**Author:** Bùi Nhất Phong (`bnphongdata`)  
**Dataset Scope:** `mobile_game_inapp_purchases.csv` (`3,024` player snapshots; `LastPurchaseDate` from `2025-01-01` to `2025-08-13`)

---

## 1. Driver / KPI Tree

```text
Total Recorded IAP Revenue ($296,259.31)
├── Paying Players with Purchase Telemetry (n = 2,888 / 3,024 total rows)
│   ├── Minnow Tier ($0.00–$20.00): 2,433 players (84.25%) × $10.02 mean = $24,387.37 (8.23%)
│   ├── Dolphin Tier ($20.53–$497.91): 392 players (13.57%) × $245.63 mean = $96,288.80 (32.50%)
│   └── Whale Tier ($608.21–$4,964.45): 63 players (2.18%) × $2,787.03 mean = $175,583.14 (59.27%)
└── Missing Purchase Telemetry Block: 136 players (4.50% of 3,024) — excluded from spend sums, tracked in audit
```

---

## 2. Canonical Metric Definitions

| Metric | Numerator / Formula | Denominator / Grain | Exclusions & Guardrails | Verified Value |
|---|---|---|---|---|
| **Total Players** | `COUNT(DISTINCT UserID)` | 1 row = 1 player snapshot | Zero exclusions (`3,024` unique UUIDv4s) | `3,024` |
| **Recorded Payers** | `COUNT(UserID)` where `InAppPurchaseAmount IS NOT NULL` | `has_purchase_record = True` | Excludes `136` missing-telemetry rows (never zero-filled) | `2,888` |
| **Total Recorded IAP Revenue** | `SUM(InAppPurchaseAmount)` | `2,888` recorded payers | Currency assumed USD; excludes `136` null rows | `$296,259.31` |
| **Median Player Spend (P50)** | `PERCENTILE_CONT(0.50)` of `InAppPurchaseAmount` | `2,888` recorded payers | Primary central tendency metric (`Skewness = 7.70`) | `$11.98` (IQR `$11.78`) |
| **Mean Player Spend (ARPPU)** | `SUM(InAppPurchaseAmount) / COUNT(recorded payers)` | `2,888` recorded payers | Must always be paired with Median (`8.56x` skew ratio) | `$102.58` |
| **Gini Concentration Index** | Standard Lorenz Gini across `2,888` payers | `2,888` recorded payers | Measures revenue dependency risk on top tail | `0.8743` |
| **High-Spender Rate** | `COUNT(Dolphin or Whale) / COUNT(recorded payers)` | Subgroup `n >= 30` or Wilson 95% CI | Tested with BH-FDR (`q < 0.05`) across subgroups | `15.75%` (`455 / 2,888`) |
| **Normalized Daily Run-Rate** | `Monthly SUM(InAppPurchaseAmount) / Observed Days in Month` | Observed calendar days (`13` in Aug) | Prevents false alarm on partial end month (`2025-08-13`) | `$1,125.82 – $1,697.78/day` |
| **Minor Compliance Exposure** | `SUM(InAppPurchaseAmount)` where `Age < 18` | `318` payers aged `13–17` | Excludes `60` unknown-age rows from minor denominator | `$39,472.41` (`13.32%`) |
