-- 01_exploration.sql
-- Kham pha cau truc, do day du du lieu va bat thuong ban dau tren bang raw_iap
-- Tac gia: Bui Nhat Phong (bnphongdata)

-- 1. Tong so dong va kiem tra trung lap UserID
SELECT
    COUNT(*) AS total_rows,
    COUNT(DISTINCT UserID) AS unique_users,
    COUNT(*) - COUNT(DISTINCT UserID) AS duplicate_users
FROM raw_iap;

-- 2. Kiem ke gia tri thieu (NULL) theo tung cot
SELECT
    SUM(CASE WHEN Age IS NULL THEN 1 ELSE 0 END) AS null_age,
    SUM(CASE WHEN Gender IS NULL THEN 1 ELSE 0 END) AS null_gender,
    SUM(CASE WHEN Country IS NULL THEN 1 ELSE 0 END) AS null_country,
    SUM(CASE WHEN Device IS NULL THEN 1 ELSE 0 END) AS null_device,
    SUM(CASE WHEN GameGenre IS NULL THEN 1 ELSE 0 END) AS null_genre,
    SUM(CASE WHEN InAppPurchaseAmount IS NULL THEN 1 ELSE 0 END) AS null_iap_amount,
    SUM(CASE WHEN FirstPurchaseDaysAfterInstall IS NULL THEN 1 ELSE 0 END) AS null_first_days,
    SUM(CASE WHEN PaymentMethod IS NULL THEN 1 ELSE 0 END) AS null_payment,
    SUM(CASE WHEN LastPurchaseDate IS NULL THEN 1 ELSE 0 END) AS null_last_date
FROM raw_iap;

-- 3. Kiem tra nhom thieu dong loat 4 truong giao dich theo phan khuc
SELECT
    SpendingSegment,
    COUNT(*) AS total_rows,
    SUM(CASE WHEN InAppPurchaseAmount IS NULL
              AND FirstPurchaseDaysAfterInstall IS NULL
              AND PaymentMethod IS NULL
              AND LastPurchaseDate IS NULL THEN 1 ELSE 0 END) AS missing_all_4_purchase_cols
FROM raw_iap
GROUP BY SpendingSegment
ORDER BY total_rows DESC;

-- 4. Kiem tra bien thoi gian va thang thieu ngay (2025-08)
SELECT
    SUBSTR(LastPurchaseDate, 1, 7) AS year_month,
    COUNT(*) AS payers,
    MIN(LastPurchaseDate) AS min_date,
    MAX(LastPurchaseDate) AS max_date,
    ROUND(SUM(InAppPurchaseAmount), 2) AS total_revenue_usd
FROM raw_iap
WHERE LastPurchaseDate IS NOT NULL
GROUP BY SUBSTR(LastPurchaseDate, 1, 7)
ORDER BY year_month;

-- 5. Phat hien lech kenh thanh toan cheo he dieu hanh (Android + Apple Pay / iOS + Google Pay)
SELECT
    Device,
    PaymentMethod,
    COUNT(*) AS tx_count,
    ROUND(SUM(InAppPurchaseAmount), 2) AS revenue_usd
FROM raw_iap
WHERE InAppPurchaseAmount IS NOT NULL
  AND ((Device = 'Android' AND PaymentMethod = 'Apple Pay')
    OR (Device = 'iOS' AND PaymentMethod = 'Google Pay'))
GROUP BY Device, PaymentMethod;

-- 6. Kiem tra rui ro chi tieu nhom tuoi vi thanh nien (< 18)
SELECT
    SpendingSegment,
    COUNT(*) AS minor_users,
    SUM(CASE WHEN InAppPurchaseAmount IS NOT NULL THEN 1 ELSE 0 END) AS minor_payers,
    ROUND(COALESCE(SUM(InAppPurchaseAmount), 0), 2) AS minor_revenue_usd,
    ROUND(MAX(InAppPurchaseAmount), 2) AS max_minor_spend_usd
FROM raw_iap
WHERE Age IS NOT NULL AND Age < 18
GROUP BY SpendingSegment
ORDER BY minor_revenue_usd DESC;
