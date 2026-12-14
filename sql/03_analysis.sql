-- 03_analysis.sql
-- Cac truy van tong hop KPI, doi soat phan khuc, run-rate theo thang va canh bao mau nho
-- Tac gia: Bui Nhat Phong (bnphongdata)

-- 1. Tong hop KPI toan tap (Doi soat voi bao cao Python)
SELECT
    COUNT(*) AS total_players,
    SUM(has_purchase_record) AS paying_players,
    SUM(CASE WHEN has_purchase_record = 0 THEN 1 ELSE 0 END) AS missing_purchase_records,
    ROUND(SUM(CASE WHEN has_purchase_record = 1 THEN InAppPurchaseAmount ELSE 0 END), 2) AS total_revenue_usd,
    ROUND(AVG(CASE WHEN has_purchase_record = 1 THEN InAppPurchaseAmount END), 4) AS mean_spend_usd,
    SUM(CASE WHEN is_minor = 1 AND has_purchase_record = 1 THEN 1 ELSE 0 END) AS minor_payers,
    ROUND(SUM(CASE WHEN is_minor = 1 AND has_purchase_record = 1 THEN InAppPurchaseAmount ELSE 0 END), 2) AS minor_revenue_usd,
    SUM(CASE WHEN is_minor = 1 AND has_purchase_record = 1 AND SpendingSegment = 'Whale' THEN 1 ELSE 0 END) AS minor_whales,
    SUM(is_platform_payment_mismatch) AS cross_os_mismatch_count
FROM clean_iap;

-- 2. Phan tich co cau doanh thu theo phan khuc chi tieu
WITH totals AS (
    SELECT
        SUM(has_purchase_record) AS all_payers,
        SUM(CASE WHEN has_purchase_record = 1 THEN InAppPurchaseAmount ELSE 0 END) AS all_revenue
    FROM clean_iap
)
SELECT
    c.SpendingSegment,
    COUNT(*) AS total_users_all,
    SUM(CASE WHEN c.has_purchase_record = 0 THEN 1 ELSE 0 END) AS missing_purchase_users,
    SUM(c.has_purchase_record) AS paying_users,
    ROUND(100.0 * SUM(c.has_purchase_record) / t.all_payers, 2) AS payer_share_pct,
    ROUND(SUM(CASE WHEN c.has_purchase_record = 1 THEN c.InAppPurchaseAmount ELSE 0 END), 2) AS total_revenue_usd,
    ROUND(100.0 * SUM(CASE WHEN c.has_purchase_record = 1 THEN c.InAppPurchaseAmount ELSE 0 END) / t.all_revenue, 2) AS revenue_share_pct,
    ROUND(MIN(CASE WHEN c.has_purchase_record = 1 THEN c.InAppPurchaseAmount END), 2) AS min_usd,
    ROUND(MAX(CASE WHEN c.has_purchase_record = 1 THEN c.InAppPurchaseAmount END), 2) AS max_usd
FROM clean_iap c
CROSS JOIN totals t
GROUP BY c.SpendingSegment
ORDER BY total_revenue_usd DESC;

-- 3. Doanh thu va toc do ngay (Daily Run-Rate) theo thang (chuan hoa 13 ngay cho 2025-08)
SELECT
    YearMonth,
    COUNT(*) AS payers,
    ROUND(SUM(InAppPurchaseAmount), 2) AS total_revenue_usd,
    CASE YearMonth
        WHEN '2025-02' THEN 28
        WHEN '2025-04' THEN 30
        WHEN '2025-06' THEN 30
        WHEN '2025-08' THEN 13
        ELSE 31
    END AS observed_days,
    ROUND(
        SUM(InAppPurchaseAmount) / CASE YearMonth
            WHEN '2025-02' THEN 28
            WHEN '2025-04' THEN 30
            WHEN '2025-06' THEN 30
            WHEN '2025-08' THEN 13
            ELSE 31
        END,
        2
    ) AS daily_run_rate_usd
FROM clean_iap
WHERE has_purchase_record = 1
GROUP BY YearMonth
ORDER BY YearMonth;

-- 4. Tong hop theo Quoc gia kem canh bao co mau nho (n < 30)
SELECT
    Country_clean AS Country,
    COUNT(*) AS payers,
    SUM(CASE WHEN SpendingSegment = 'Whale' THEN 1 ELSE 0 END) AS whales,
    SUM(is_high_spender) AS high_spenders,
    ROUND(100.0 * SUM(is_high_spender) / COUNT(*), 2) AS high_spender_rate_pct,
    ROUND(SUM(InAppPurchaseAmount), 2) AS total_revenue_usd,
    ROUND(AVG(InAppPurchaseAmount), 2) AS mean_usd,
    CASE WHEN COUNT(*) < 30 THEN 'n < 30' ELSE 'Du mau' END AS sample_guardrail
FROM clean_iap
WHERE has_purchase_record = 1 AND Country_clean <> 'Missing'
GROUP BY Country_clean
ORDER BY total_revenue_usd DESC;

-- 5. Thoi diem mua hang dau tien sau khi cai dat
WITH totals AS (
    SELECT SUM(InAppPurchaseAmount) AS all_rev
    FROM clean_iap
    WHERE has_purchase_record = 1
)
SELECT
    c.first_purchase_bucket,
    COUNT(*) AS payers,
    SUM(c.is_high_spender) AS high_spenders,
    ROUND(100.0 * SUM(c.is_high_spender) / COUNT(*), 2) AS high_spender_rate_pct,
    ROUND(SUM(c.InAppPurchaseAmount), 2) AS total_revenue_usd,
    ROUND(100.0 * SUM(c.InAppPurchaseAmount) / t.all_rev, 2) AS revenue_share_pct
FROM clean_iap c
CROSS JOIN totals t
WHERE c.has_purchase_record = 1
GROUP BY c.first_purchase_bucket
ORDER BY total_revenue_usd DESC;
