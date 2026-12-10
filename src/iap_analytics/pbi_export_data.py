"""Export Gold Star Schema CSVs (en-US UTF-8) for Power BI Desktop (.pbip).

Author: Bùi Nhất Phong
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd


def export_powerbi_star_schema(
    clean_csv_path: Path | str = "data/processed/iap_clean.csv",
    out_data_dir: Path | str = "bi/powerbi_project/data",
) -> dict[str, int]:
    """Build conformed dim_* tables (with -1 Unknown rows) and fact_player_iap."""
    out_dir = Path(out_data_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(clean_csv_path)

    # 1. dim_segment
    dim_segment = pd.DataFrame(
        [
            {"segment_sk": 1, "spending_segment": "Minnow", "tier_sort": 1, "tier_band": "$0.00 - $20.00"},
            {"segment_sk": 2, "spending_segment": "Dolphin", "tier_sort": 2, "tier_band": "$20.53 - $497.91"},
            {"segment_sk": 3, "spending_segment": "Whale", "tier_sort": 3, "tier_band": "$608.21 - $4,964.45"},
        ]
    )
    seg_map = dict(zip(dim_segment["spending_segment"], dim_segment["segment_sk"]))

    # 2. dim_country
    countries = sorted(df["Country"].dropna().unique().tolist())
    country_rows = [{"country_sk": -1, "country_name": "Không rõ", "country_sort": 999}]
    for i, c in enumerate(countries, start=1):
        country_rows.append({"country_sk": i, "country_name": c, "country_sort": i})
    dim_country = pd.DataFrame(country_rows)
    country_map = dict(zip(dim_country["country_name"], dim_country["country_sk"]))

    # 3. dim_genre
    genres = sorted(df["GameGenre"].dropna().unique().tolist())
    genre_rows = [{"genre_sk": -1, "game_genre": "Không rõ", "genre_sort": 999}]
    for i, g in enumerate(genres, start=1):
        genre_rows.append({"genre_sk": i, "game_genre": g, "genre_sort": i})
    dim_genre = pd.DataFrame(genre_rows)
    genre_map = dict(zip(dim_genre["game_genre"], dim_genre["genre_sk"]))

    # 4. dim_payment
    payments = sorted(df["PaymentMethod"].dropna().unique().tolist())
    pay_group_map = {
        "Apple Pay": "Ví điện tử",
        "Google Pay": "Ví điện tử",
        "Paypal": "Ví điện tử",
        "Credit Card": "Thẻ thanh toán",
        "Debit Card": "Thẻ thanh toán",
        "Carrier Billing": "Nhà mạng & Thẻ quà",
        "Gift Card": "Nhà mạng & Thẻ quà",
    }
    pay_rows = [{"payment_sk": -1, "payment_method": "Không rõ", "payment_group": "Không rõ"}]
    for i, p in enumerate(payments, start=1):
        pay_rows.append(
            {"payment_sk": i, "payment_method": p, "payment_group": pay_group_map.get(p, "Other")}
        )
    dim_payment = pd.DataFrame(pay_rows)
    pay_map = dict(zip(dim_payment["payment_method"], dim_payment["payment_sk"]))

    # 5. dim_device
    dim_device = pd.DataFrame(
        [
            {"device_sk": -1, "device_os": "Không rõ"},
            {"device_sk": 1, "device_os": "Android"},
            {"device_sk": 2, "device_os": "iOS"},
        ]
    )
    dev_map = dict(zip(dim_device["device_os"], dim_device["device_sk"]))

    # 6. dim_age_group
    dim_age_group = pd.DataFrame(
        [
            {"age_group_sk": -1, "age_group": "Thiếu tuổi", "age_sort": 99, "is_minor_group": False},
            {"age_group_sk": 1, "age_group": "13-17", "age_sort": 1, "is_minor_group": True},
            {"age_group_sk": 2, "age_group": "18-24", "age_sort": 2, "is_minor_group": False},
            {"age_group_sk": 3, "age_group": "25-34", "age_sort": 3, "is_minor_group": False},
            {"age_group_sk": 4, "age_group": "35-44", "age_sort": 4, "is_minor_group": False},
            {"age_group_sk": 5, "age_group": "45-54", "age_sort": 5, "is_minor_group": False},
        ]
    )
    age_map = dict(zip(dim_age_group["age_group"], dim_age_group["age_group_sk"]))

    # 7. dim_date (contiguous 2025-01-01 to 2025-08-13 + -1 Unknown row 1900-01-01)
    dates = pd.date_range("2025-01-01", "2025-08-13", freq="D")
    obs_days = {
        "2025-01": 31,
        "2025-02": 28,
        "2025-03": 31,
        "2025-04": 30,
        "2025-05": 31,
        "2025-06": 30,
        "2025-07": 31,
        "2025-08": 13,
    }
    date_rows = [
        {
            "date_sk": -1,
            "full_date": "1900-01-01",
            "year_month": "Missing",
            "month_label": "Thiếu ngày",
            "month_num": 0,
            "is_partial_month": False,
            "observed_days_in_month": 0,
        }
    ]
    for d in dates:
        ym = d.strftime("%Y-%m")
        is_part = ym == "2025-08"
        date_rows.append(
            {
                "date_sk": int(d.strftime("%Y%m%d")),
                "full_date": d.strftime("%Y-%m-%d"),
                "year_month": ym,
                "month_label": "2025-08 (13 ngày)" if is_part else ym,
                "month_num": int(d.month),
                "is_partial_month": is_part,
                "observed_days_in_month": obs_days[ym],
            }
        )
    dim_date = pd.DataFrame(date_rows)

    # 8. fact_player_iap
    parsed_dt = pd.to_datetime(df["LastPurchaseDate"], errors="coerce")
    date_sk_series = parsed_dt.dt.strftime("%Y%m%d").fillna("-1").astype(int)

    fact = pd.DataFrame(
        {
            "user_id": df["UserID"].astype(str),
            "segment_sk": df["SpendingSegment"].map(seg_map).fillna(-1).astype(int),
            "country_sk": df["Country"].map(country_map).fillna(-1).astype(int),
            "genre_sk": df["GameGenre"].map(genre_map).fillna(-1).astype(int),
            "payment_sk": df["PaymentMethod"].map(pay_map).fillna(-1).astype(int),
            "device_sk": df["Device"].map(dev_map).fillna(-1).astype(int),
            "age_group_sk": df["age_group"].map(age_map).fillna(-1).astype(int),
            "last_purchase_date_sk": date_sk_series,
            "age": df["Age"].astype("Int64"),
            "session_count": df["SessionCount"].astype(int),
            "avg_session_length_min": df["AverageSessionLength"].round(2),
            "iap_amount_usd": df["InAppPurchaseAmount"].round(2),
            "first_purchase_days_after_install": df["FirstPurchaseDaysAfterInstall"].astype("Int64"),
            "has_purchase_record": df["has_purchase_record"].astype(int),
            "has_missing_demographics": df["has_missing_demographics"].astype(int),
            "is_minor": df["is_minor"].astype(int),
            "is_high_spender": df["is_high_spender"].astype(int),
            "is_whale": (df["SpendingSegment"] == "Whale").astype(int),
            "is_platform_payment_mismatch": df["is_platform_payment_mismatch"].astype(int),
            "is_partial_month_aug2025": df["is_partial_month_aug2025"].astype(int),
        }
    )

    tables = {
        "dim_segment": dim_segment,
        "dim_country": dim_country,
        "dim_genre": dim_genre,
        "dim_payment": dim_payment,
        "dim_device": dim_device,
        "dim_age_group": dim_age_group,
        "dim_date": dim_date,
        "fact_player_iap": fact,
    }
    counts = {}
    for name, tdf in tables.items():
        tdf.to_csv(out_dir / f"{name}.csv", index=False, encoding="utf-8")
        counts[name] = len(tdf)
    return counts


if __name__ == "__main__":
    res = export_powerbi_star_schema()
    print("Exported Power BI Star Schema tables:", res)
