# Data Lineage, Quality Audit & Cleaning Log

**Author:** Bùi Nhất Phong (`bnphongdata`)  
**Raw Input:** `mobile_game_inapp_purchases.csv` (`3,024` rows × `13` columns, UTF-8)  
**Clean Output:** `data/processed/iap_clean.csv`  
**Audit JSON:** `reports/outputs/data_quality_audit.json`

---

## 1. Ingestion Defense & PII Audit

1. **Encoding & Identifiers:** Parsed as strict UTF-8; `3,024` unique `UserID` strings verified 100% against UUIDv4 pattern (`0` duplicate rows).
2. **Date Validation:** `LastPurchaseDate` parsed strictly with `%Y-%m-%d` (`2025-01-01` to `2025-08-13`), `0` unparseable non-null dates.
3. **PII Compliance:** `UserID` is an anonymous UUIDv4; zero direct PII fields (name, email, phone, address, card number) exist.

---

## 2. Anomaly Forensics & Cleaning Rules

| Finding | Rows Affected | % | Pipeline Rule | Rationale |
|---|---:|---:|---|---|
| **Co-occurring Purchase Null Block** | `136` | `4.50%` | Retained with `has_purchase_record = False`; excluded from revenue sums | All 4 purchase fields are missing together while `SpendingSegment` is populated (`111` Minnow, `20` Dolphin, `5` Whale). Zero-filling would fabricate `$0` spend for labeled Dolphins/Whales. |
| **Demographic Nulls** | `60` / col (`291` rows `>=1`) | `1.98%` / col | Preserved as `NaN` in tests; `"Missing"` in `*_clean` columns | Avoids dropping valid payers across unrelated missing demographic fields. |
| **Partial End Month (`2025-08`)** | `175` payers | `6.06%` payers | Flagged `is_partial_month_aug2025 = True`; normalized by days (`13`) | Raw August revenue (`$15,385.47`) reflects a 13-day cutoff (`2025-08-13`), while daily run-rate (`$1,183.50/day`) matches Jan–Jul. |
| **Cross-OS Payment Leakage** | `383` (`214` Android+Apple Pay; `169` iOS+Google Pay) | `12.67%` | Flagged `is_platform_payment_mismatch = True` | `Chi2 p = 0.926` shows `Device` and `PaymentMethod` are statistically independent. |
| **MAD Outliers (`\|M\| > 3.5`)** | `429` global; `0` within-tier | `14.85%` payers | Flagged `is_mad_outlier_overall`; **retained 100%** | Global MAD flags legitimate Dolphins/Whales (`>= $42.95`); within each tier (`Minnow`, `Dolphin`, `Whale`) MAD finds **0 outliers**. |
| **Under-18 Minor Accounts** | `331` users (`318` payers) | `11.17%` known age | Flagged `is_minor = True` | Generates `$39,472.41` (`13.32%` of revenue), including `9` minor Whales (`$25,623.04`, max `$4,931.98`). |
