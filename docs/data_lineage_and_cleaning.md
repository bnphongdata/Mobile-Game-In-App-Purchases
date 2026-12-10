# Data Lineage, Quality Audit & Cleaning Log

**Author:** Bùi Nhất Phong (`bnphongdata`)  
**Source File:** `mobile_game_inapp_purchases.csv` (`3,024` rows × `13` columns, UTF-8)  
**Processed Output:** `data/processed/iap_clean.csv`  
**Audit Output:** `reports/outputs/data_quality_audit.json`

---

## 1. Ingestion & Messy Data Defense

1. **Encoding & Schema Check:** Read strictly as UTF-8; `3,024` unique `UserID` strings verified 100% against UUIDv4 regex (`0` exact duplicate rows).
2. **Date Validation:** `LastPurchaseDate` parsed explicitly with strict `YYYY-MM-DD` (`%Y-%m-%d`). `0` invalid non-null dates; range spans `2025-01-01` through `2025-08-13`.
3. **PII & Privacy Audit:** `UserID` is an anonymous UUIDv4 identifier. Zero direct PII columns (name, email, phone, street address, IP, or payment card digits) exist in the dataset.

---

## 2. Missingness & Anomaly Forensics

| Audit Finding | Affected Rows | % of Dataset | Handling Rule in `pipeline.py` | Rationale |
|---|---|---|---|---|
| **Co-occurring Purchase Null Block** | `136` rows | `4.50%` | Kept in `iap_clean.csv` with `has_purchase_record = False`; excluded from spend sums | All 4 purchase fields (`InAppPurchaseAmount`, `FirstPurchaseDaysAfterInstall`, `PaymentMethod`, `LastPurchaseDate`) are null together, yet `SpendingSegment` is populated (`111` Minnow, `20` Dolphin, `5` Whale). Zero-filling would fabricate `$0` spend for labeled Dolphins/Whales. |
| **Demographic Nulls** | `60` rows per column (`291` rows with `>=1` null) | `1.98%` each (`9.62%` any) | Preserved as `NaN` in tests; labeled `"Missing"` only in `*_clean` reporting columns | Avoids dropping valid spenders; `Country`, `Gender`, `Device`, `GameGenre`, and `Age` each miss exactly `60` entries independently. |
| **Partial End Month (`2025-08`)** | `175` payers | `6.06%` of payers | Flagged `is_partial_month_aug2025 = True`; normalized via `daily_run_rate_usd` | Data stops on `2025-08-13` (13 days). Raw August total (`$15,385.47`) appears ~68% below July (`$47,521.38`), while normalized run-rate (`$1,183.50/day`) is completely normal. |
| **Cross-OS Payment Mismatch** | `383` rows (`214` Android+Apple Pay; `169` iOS+Google Pay) | `12.67%` of all rows | Flagged `is_platform_payment_mismatch = True` | `Chi2 = 1.93, p = 0.926` confirms `Device` and `PaymentMethod` are statistically independent—indicating either web-store cross-checkout or synthetic sampling. |
| **MAD Skew Outliers (`\|M\| > 3.5`)** | `429` payers overall; `0` within-segment | `14.85%` of payers | Flagged `is_mad_outlier_overall`, **retained 100%** | Because 84.25% of payers are Minnows (`$0–$20`), global MAD flags Dolphins & Whales (`>= $42.95`). Within each segment (`Minnow`, `Dolphin`, `Whale`), MAD detects **0 outliers**. |
| **Under-18 Minor Accounts (`Age < 18`)** | `331` users (`318` payers) | `11.17%` of known age | Flagged `is_minor = True` | Generates `$39,472.41` (`13.32%` of revenue), including `9` minor Whales spending `$25,623.04` (max `$4,931.98`). |

---

## 3. Reconciliation Summary

| Cohort | Row Count | Recorded Revenue (USD) |
|---|---:|---:|
| Minnow (`has_purchase_record = True`) | `2,433` | `$24,387.37` |
| Dolphin (`has_purchase_record = True`) | `392` | `$96,288.80` |
| Whale (`has_purchase_record = True`) | `63` | `$175,583.14` |
| **Subtotal: Recorded Payers** | **`2,888`** | **`$296,259.31`** |
| Missing Purchase Telemetry (`has_purchase_record = False`) | `136` (`111` Minnow, `20` Dolphin, `5` Whale) | `N/A (unrecorded)` |
| **Total Dataset Rows** | **`3,024`** | **`$296,259.31`** |
