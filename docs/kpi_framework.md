# KPI Framework & Single Source of Truth — Mobile Game IAP Analytics

**Author:** Bùi Nhất Phong (`bnphongdata`)  
**Dataset Scope:** `mobile_game_inapp_purchases.csv` (`3,024` player snapshots; `LastPurchaseDate` from `2025-01-01` to `2025-08-13`)

---

## 1. Driver / KPI Tree

```text
Total Recorded IAP Revenue ($296,259.31)
├── Recorded Payers (n = 2,888 / 3,024 total rows)
│   ├── Minnow ($0.00–$20.00): 2,433 payers (84.25%) × $10.02 mean = $24,387.37 (8.23%)
│   ├── Dolphin ($20.53–$497.91): 392 payers (13.57%) × $245.63 mean = $96,288.80 (32.50%)
│   └── Whale ($608.21–$4,964.45): 63 payers (2.18%) × $2,787.03 mean = $175,583.14 (59.27%)
└── Missing Purchase Telemetry Block: 136 rows (4.50%) — excluded from spend sums, audited separately
```

---

## 2. Canonical Metric Definitions

| Metric | Formula | Grain / Denominator | Exclusions & Guardrails | Verified Value |
|---|---|---|---|---|
| **Total Players** | `COUNT(DISTINCT UserID)` | 1 row = 1 player | `0` duplicates (`3,024` UUIDv4s) | `3,024` |
| **Recorded Payers** | `COUNT(UserID)` where `InAppPurchaseAmount IS NOT NULL` | `has_purchase_record = True` | Excludes `136` null-purchase rows | `2,888` |
| **Total IAP Revenue** | `SUM(InAppPurchaseAmount)` | `2,888` recorded payers | Currency USD; never zero-fill nulls | `$296,259.31` |
| **Median Spend (P50)** | `PERCENTILE_CONT(0.50)` | `2,888` recorded payers | Primary central metric (`Skew = 7.70`) | `$11.98` (IQR `$11.78`) |
| **Mean Spend (ARPPU)** | `SUM(InAppPurchaseAmount) / COUNT(recorded payers)` | `2,888` recorded payers | Always pair with Median (`8.56×` ratio) | `$102.58` |
| **Gini Index** | Lorenz Gini across `2,888` payers | `2,888` recorded payers | Concentration dependency risk | `0.8743` |
| **Total Playtime (Min)** | `SessionCount × AverageSessionLength` | `3,024` players | Tested against spend tiers (`p = 0.776`) | `186.38` min median |
| **Daily Run-Rate** | `Monthly Revenue / Observed Days in Month` | Observed days (`13` in Aug) | Prevents false alarm on `2025-08-13` cutoff | `$1,125.82 – $1,697.78/day` |
| **Minor Exposure (13–17)** | `SUM(InAppPurchaseAmount)` where `Age < 18` | `318` minor payers | Excludes `60` unknown-age rows | `$39,472.41` (`13.32%`) |
