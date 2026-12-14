# Từ Điển Dữ Liệu (Data Dictionary)

**Tác giả:** Bùi Nhất Phong (`bnphongdata`)  
**Nguồn gốc:** `mobile_game_inapp_purchases.csv` (`3.024` dòng × `13` cột)  
**Đầu ra đã làm sạch:** `data/processed/iap_clean.csv` (`3.024` dòng × `34` cột)  
**Hạt dữ liệu (Grain):** Mỗi dòng tương ứng với đúng `1` hồ sơ người chơi duy nhất (`UserID`).

---

## 1. Các Cột Dữ Liệu Gốc (13 Cột)

| Tên cột | Kiểu dữ liệu | Cho phép Null | Khóa | Ví dụ | Mô tả kỹ thuật | Ý nghĩa nghiệp vụ |
|---|---|---|---|---|---|---|
| `UserID` | `string` (UUIDv4) | Không (`0` null) | PK | `c9889ab0-...` | Mã định danh người chơi ẩn danh dạng UUIDv4 | Đảm bảo không trùng lặp (`3.024` duy nhất) và không chứa PII |
| `Age` | `float/int` | Có (`60` null) | — | `33` (`13–54`) | Tuổi khai báo của người chơi | Dùng tách nhóm vị thành niên (`13–17`) kiểm tra rủi ro hoàn tiền |
| `Gender` | `string` | Có (`60` null) | — | `Male`, `Female`, `Other` | Giới tính khai báo | Kiểm tra khác biệt chi tiêu theo nhân khẩu học |
| `Country` | `string` | Có (`60` null) | — | `India`, `USA`, `Japan` | Quốc gia của người chơi (`27` quốc gia) | Đánh giá phân bổ thị trường và kiểm định nhiễu trung bình |
| `Device` | `string` | Có (`60` null) | — | `Android`, `iOS` | Hệ điều hành thiết bị | So sánh mức chi tiêu giữa iOS và Android, đối chiếu kênh thanh toán |
| `GameGenre` | `string` | Có (`60` null) | — | `Racing`, `Strategy`, `Card` | Thể loại game (`15` thể loại) | Kiểm định xem dòng game có ảnh hưởng đến tỷ lệ chi cao hay không |
| `SessionCount` | `int` | Không (`0` null) | — | `10` (`1–22`) | Tổng số phiên đăng nhập ghi nhận | Đo mức độ quay lại của người chơi |
| `AverageSessionLength` | `float` | Không (`0` null) | — | `20.31` (`5.01–34.99`) | Thời lượng trung bình mỗi phiên (phút) | Kết hợp với `SessionCount` để tính tổng thời gian chơi |
| `SpendingSegment` | `string` | Không (`0` null) | — | `Minnow`, `Dolphin`, `Whale` | Phân tầng chi tiêu do hệ thống gán sẵn | Phân tách 3 nhóm chi tiêu không chồng lấn ranh giới |
| `InAppPurchaseAmount` | `float` | Có (`136` null) | — | `11.98` (`0.00–4964.45`) | Tổng số tiền IAP ghi nhận (USD) | Chỉ số doanh thu cốt lõi (`$296.259,31` trên `2.888` dòng hợp lệ) |
| `FirstPurchaseDaysAfterInstall` | `float/int` | Có (`136` null) | — | `16` (`0–30`) | Số ngày từ lúc cài đặt đến lần mua đầu | Theo dõi cửa sổ chuyển đổi (`54,36%` mua ở ngày `15–30`) |
| `PaymentMethod` | `string` | Có (`136` null) | — | `Debit Card`, `Apple Pay` | Phương thức thanh toán (`7` kênh) | Kiểm toán rò rỉ kênh thanh toán chéo hệ điều hành |
| `LastPurchaseDate` | `string (date)` | Có (`136` null) | — | `2025-07-14` | Ngày giao dịch gần nhất (`YYYY-MM-DD`) | Xác định xu hướng tháng và phát hiện tháng `2025-08` mới đủ 13 ngày |

---

## 2. Các Biến Dẫn Xuất & Cờ Kiểm Toán (`iap_clean.csv`)

| Tên biến | Kiểu dữ liệu | Công thức / Quy tắc | Mục đích sử dụng |
|---|---|---|---|
| `has_purchase_record` | `bool` | `InAppPurchaseAmount IS NOT NULL` | Tách `2.888` người trả tiền hợp lệ khỏi `136` dòng thiếu khối giao dịch |
| `demo_null_count` | `int` | Tổng số cột null trong `5` cột nhân khẩu học | Kiểm soát chất lượng hồ sơ (`291` dòng thiếu ít nhất 1 cột) |
| `purchase_null_count` | `int` | Tổng số cột null trong `4` cột mua hàng | Xác nhận `136` dòng thiếu đồng loạt cả `4` trường mua hàng |
| `has_missing_demographics` | `bool` | `demo_null_count > 0` | Cờ lọc nhanh các hồ sơ thiếu thông tin nhân khẩu học |
| `TotalPlaytimeMin` | `float` | `ROUND(SessionCount * AverageSessionLength, 2)` | Tổng thời lượng chơi quy đổi (phút) |
| `RevPerPlayHour` | `float` | `InAppPurchaseAmount / (TotalPlaytimeMin / 60)` | Doanh thu trên mỗi giờ chơi (chỉ tính khi `has_purchase_record = True`) |
| `YearMonth` | `string` | `YYYY-MM` từ `LastPurchaseDate` (hoặc `"Missing"`) | Tổng hợp doanh thu và tốc độ theo tháng |
| `is_partial_month_aug2025` | `bool` | `YearMonth == "2025-08"` | Đánh dấu tháng 8/2025 mới ghi nhận `13` ngày (`2025-08-01` đến `2025-08-13`) |
| `is_minor` | `bool` | `Age IS NOT NULL AND Age < 18` | Gắn cờ nhóm tuổi vị thành niên `13–17` (`331` tổng, `318` người mua) |
| `age_group` | `string` | Phân tầng `13-17`, `18-24`, `25-34`, `35-44`, `45-54`, `Missing` | Phân tích cơ cấu doanh thu và rủi ro theo độ tuổi |
| `first_purchase_bucket` | `string` | `Day 0`, `Days 1-3`, `Days 4-7`, `Days 8-14`, `Days 15-30`, `Missing` | Theo dõi tốc độ chuyển đổi sau cài đặt |
| `is_platform_payment_mismatch` | `bool` | `(Android & Apple Pay) OR (iOS & Google Pay)` | Gắn cờ `383` dòng lệch kênh thanh toán theo hệ điều hành |
| `is_high_spender` | `bool` | `SpendingSegment IN ('Dolphin', 'Whale')` | Nhóm chi tiêu cao (`455` người mua có giao dịch = `15,75%`) |
| `*_clean` (5 cột) | `string` | Thay giá trị `NaN` bằng `"Missing"` cho các biến phân loại | Phục vụ nhóm dữ liệu và Star Schema trong Power BI |
| `is_mad_outlier_overall` | `bool` | Modified Z-Score `\|M\| > 3.5` trên toàn bộ `2.888` người mua | Gắn cờ `429` giao dịch cao bất thường trên toàn tập (`>= $42,95`) |
| `is_mad_outlier_within_segment` | `bool` | Modified Z-Score `\|M\| > 3.5` trong từng phân khúc | Chứng minh `0` ngoại lai nội bộ khi đã phân tầng Minnow/Dolphin/Whale |
