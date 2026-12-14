# Tài Liệu Thiết Kế & Hướng Dẫn Dashboard Power BI (`.pbip`)

**Tác giả:** Bùi Nhất Phong (`bnphongdata`)  
**File dự án Power BI:** `bi/powerbi_project/MobileGameIAP.pbip`  
**Script tạo & kiểm định:** `src/iap_analytics/pbi_build_report.py`, `src/iap_analytics/pbi_export_data.py`

---

## 1. Kiến Trúc Mô Hình Dữ Liệu (Star Schema & TMDL)

Mô hình ngữ nghĩa `MobileGameIAP.SemanticModel` được chuẩn hóa theo sơ đồ hình sao (Star Schema) với quan hệ một chiều `Dim [1] -> [*] Fact`, tắt Auto Date/Time và bật `discourageImplicitMeasures = true` để toàn bộ phép tính đi qua các DAX measures chuẩn hóa.

```mermaid
erDiagram
    fact_player_iap }o--|| dim_segment : "segment_sk"
    fact_player_iap }o--|| dim_country : "country_sk"
    fact_player_iap }o--|| dim_genre : "genre_sk"
    fact_player_iap }o--|| dim_payment : "payment_sk"
    fact_player_iap }o--|| dim_device : "device_sk"
    fact_player_iap }o--|| dim_age_group : "age_group_sk"
    fact_player_iap }o--|| dim_date : "last_purchase_date_sk"
```

- **Bảng sự kiện (`fact_player_iap`):** `3.024` dòng (`2.888` dòng có `has_purchase_record = 1`, tổng `iap_amount_usd = $296.259,31`).
- **7 bảng chiều (`dim_*`):** Đều có dòng `-1` (Unknown/Missing) để bảo toàn toàn vẹn tham chiếu khi lọc. `dim_date` được đánh dấu là Date Table (`full_date`), chứa thêm `observed_days_in_month` (`13` ngày cho `2025-08`) để tính run-rate chính xác.
- **Tham số nguồn (`DataFolder`):** Trỏ tới thư mục `bi/powerbi_project/data/` dùng chuẩn `en-US` trong Power Query (`Csv.Document` + `Table.TransformColumnTypes(..., "en-US")`) để tránh lỗi dấu thập phân trên Windows.

---

## 2. Cấu Trúc 3 Trang Dashboard (`1280 × 720`)

Giao diện sử dụng bảng màu **Warm Cream (`#F4F1EA`) & Forest Emerald (`#0F6B4E`)**, thanh điều hướng pill ngang ở trên cùng (`CanvasBg_p1..3.svg` kết hợp vùng bấm `actionButton` chuyển trang), và lưới Bento `8px`:

### Trang 1: `1. Tổng Quan`
- **Bộ lọc toàn cục:** `Thiết Bị` (`Android` / `iOS`), `Phân Khúc` (`Minnow` / `Dolphin` / `Whale`).
- **4 thẻ KPI kèm Sparkline xu hướng theo tháng (`lineChart` đổ bóng mượt):**
  1. `Tổng Doanh Thu` (`$296.259,31`) + Sparkline `Doanh Thu/Ngày`
  2. `Người Trả Tiền` (`2.888`) + Sparkline `Người Mua/Ngày`
  3. `Chi Tiêu Trung Vị` (`$11,98`) + Sparkline `Chi Tiêu Trung Vị`
  4. `Doanh Thu Dưới 18T` (`$39.472,41`) + Sparkline `Doanh Thu Dưới 18T/Ngày`
- **Biểu đồ trung tâm & chi tiết:**
  - `Hiệu suất doanh thu theo tháng`: `areaChart` 2 chuỗi (`Tổng Doanh Thu` & `Doanh Thu Whale`), ghi chú rõ tháng 8 mới có 13 ngày.
  - Thẻ mục tiêu Whale: `donutChart` cơ cấu phân khúc + thẻ chỉ số `Tỷ Trọng Whale` (`59,3%`).
  - `Cơ cấu theo Kênh Thanh Toán`: `clusteredBarChart`.
  - `Tổng Hợp Theo Phân Khúc Chi Tiêu`: `tableEx` kèm thanh tỷ trọng SVG inline (`Tỷ Trọng DT SVG`, `imageHeight: 24D`).
  - `Doanh Thu Theo Nhóm Tuổi`: `clusteredBarChart`.

### Trang 2: `2. Phân Tích Nhóm`
- **Bộ lọc:** `Thiết Bị`, `Kênh Thanh Toán`.
- **4 thẻ KPI + Sparkline:** `Tỷ Trọng Whale` (`59,3%`), `Hệ Số Lệch TB/TV` (`8,56x`), `Tỷ Lệ Chi Cao` (`15,8%`), `Doanh Thu/Ngày`.
- **Biểu đồ:** So sánh `Chi Tiêu Trung Bình` vs. `Chi Tiêu Trung Vị` theo 27 quốc gia và 15 thể loại game; cơ cấu doanh thu theo `Nhóm Tuổi × Phân Khúc`.

### Trang 3: `3. Kiểm Toán Dữ Liệu`
- **Bộ lọc:** `Nhóm Tuổi`, `Thiết Bị`.
- **4 thẻ KPI kiểm toán:** `Whale Dưới 18T` (`9`, kèm sparkline), `Tỷ Trọng Dưới 18T` (`13,3%`, kèm sparkline), `Lệch Kênh Thanh Toán` (`383`, kèm sparkline `Lệch Kênh/Ngày`), và `Dòng Thiếu Giao Dịch` (`136` — không gắn sparkline thời gian vì `date_sk = -1`).
- **2 bảng đối soát chi tiết:** `Đối Soát Theo Quốc Gia` (có cột `Cảnh Báo Mẫu Nhỏ` `n < 30` và pill SVG `Tỷ Lệ Chi Cao SVG`) và `Đối Soát Thiết Bị × Kênh Thanh Toán`.

---

## 3. Hướng Dẫn Mở & Làm Mới Dữ Liệu

1. Đảm bảo đã chạy `python -m iap_analytics.pbi_export_data` (nếu dữ liệu gốc thay đổi) và mở `bi/powerbi_project/MobileGameIAP.pbip` bằng Power BI Desktop.
2. Nếu cập nhật đường dẫn thư mục dự án trên máy khác, vào **Transform data → Edit parameters** và sửa giá trị `DataFolder` trỏ về thư mục `bi/powerbi_project/data`.
3. Nếu Power Query báo lỗi tải song song trên `DataFolder`, vào **File → Options and settings → Options → Current File → Data Load**, bỏ chọn **Enable parallel loading of tables** rồi bấm **Refresh**.
