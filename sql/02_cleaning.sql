-- 02_cleaning.sql
-- Tao view du lieu sach clean_iap: bao toan 3.024 ho so, gan co kiem toan va nhom tuoi/thoi gian
-- Tac gia: Bui Nhat Phong (bnphongdata)

DROP VIEW IF EXISTS clean_iap;

CREATE VIEW clean_iap AS
SELECT
    UserID,
    Age,
    COALESCE(Gender, 'Missing') AS Gender_clean,
    COALESCE(Country, 'Missing') AS Country_clean,
    COALESCE(Device, 'Missing') AS Device_clean,
    COALESCE(GameGenre, 'Missing') AS GameGenre_clean,
    SessionCount,
    AverageSessionLength,
    ROUND(SessionCount * AverageSessionLength, 2) AS TotalPlaytimeMin,
    SpendingSegment,
    InAppPurchaseAmount,
    FirstPurchaseDaysAfterInstall,
    COALESCE(PaymentMethod, 'Missing') AS PaymentMethod_clean,
    LastPurchaseDate,
    CASE
        WHEN LastPurchaseDate IS NULL THEN 'Missing'
        ELSE SUBSTR(LastPurchaseDate, 1, 7)
    END AS YearMonth,
    CASE WHEN InAppPurchaseAmount IS NOT NULL THEN 1 ELSE 0 END AS has_purchase_record,
    CASE WHEN LastPurchaseDate LIKE '2025-08%' THEN 1 ELSE 0 END AS is_partial_month_aug2025,
    CASE WHEN Age IS NOT NULL AND Age < 18 THEN 1 ELSE 0 END AS is_minor,
    CASE
        WHEN Age IS NULL THEN 'Missing'
        WHEN Age BETWEEN 13 AND 17 THEN '13-17'
        WHEN Age BETWEEN 18 AND 24 THEN '18-24'
        WHEN Age BETWEEN 25 AND 34 THEN '25-34'
        WHEN Age BETWEEN 35 AND 44 THEN '35-44'
        ELSE '45-54'
    END AS age_group,
    CASE
        WHEN FirstPurchaseDaysAfterInstall IS NULL THEN 'Missing'
        WHEN FirstPurchaseDaysAfterInstall = 0 THEN 'Day 0'
        WHEN FirstPurchaseDaysAfterInstall BETWEEN 1 AND 3 THEN 'Days 1-3'
        WHEN FirstPurchaseDaysAfterInstall BETWEEN 4 AND 7 THEN 'Days 4-7'
        WHEN FirstPurchaseDaysAfterInstall BETWEEN 8 AND 14 THEN 'Days 8-14'
        ELSE 'Days 15-30'
    END AS first_purchase_bucket,
    CASE
        WHEN (Device = 'Android' AND PaymentMethod = 'Apple Pay')
          OR (Device = 'iOS' AND PaymentMethod = 'Google Pay') THEN 1
        ELSE 0
    END AS is_platform_payment_mismatch,
    CASE
        WHEN SpendingSegment IN ('Dolphin', 'Whale') THEN 1
        ELSE 0
    END AS is_high_spender
FROM raw_iap;
