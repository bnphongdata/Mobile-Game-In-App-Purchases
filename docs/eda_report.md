# Báo Cáo Khám Phá Dữ Liệu 4 Lớp (EDA Report)

**Tác giả:** Bùi Nhất Phong (`bnphongdata`)  
**Đối tượng dữ liệu:** `mobile_game_inapp_purchases.csv` (`3.024` bản ghi người chơi, `2025-01-01` – `2025-08-13`)

---

## Lớp 1 — Cấu Trúc Tập Dữ Liệu (Structural Audit)

- **Kích thước & Hạt dữ liệu:** `3.024` dòng × `13` cột (`0,34 MB`), mỗi dòng đại diện cho `1` người chơi duy nhất (`3.024` mã `UserID` dạng UUIDv4 hợp lệ, `0` dòng trùng lặp hoàn toàn).
- **Biên thời gian:** `LastPurchaseDate` trải từ `2025-01-01` đến `2025-08-13`. Có `7` tháng đủ ngày (`01/2025–07/2025`) và `1` tháng chưa đủ ngày (`08/2025`, mới ghi nhận `13/31` ngày = `175` người trả tiền).
- **Ranh giới 3 phân khúc `SpendingSegment`:** Hoàn toàn tách biệt, không chồng lấn trên `2.888` người có số tiền chi:
  - `Minnow`: `$0,00 – $20,00` (`n = 2.433`)
  - `Dolphin`: `$20,53 – $497,91` (`n = 392`)
  - `Whale`: `$608,21 – $4.964,45` (`n = 63`)

---

## Lớp 2 — Chất Lượng & Bất Thường Dữ Liệu (Data Quality)

1. **Khối thiếu đồng loạt 4 cột giao dịch (`136` dòng = `4,50%`):** Cả `InAppPurchaseAmount`, `FirstPurchaseDaysAfterInstall`, `PaymentMethod` và `LastPurchaseDate` cùng trống ở đúng `136` người chơi (`111` Minnow, `20` Dolphin, `5` Whale). Hệ thống đã gán nhãn phân khúc nhưng bị mất log giao dịch, do đó không điền `0` mà tách cờ `has_purchase_record = False`.
2. **Thiếu dữ liệu nhân khẩu học rải rác (`60` null mỗi cột):** Mỗi cột `Age`, `Gender`, `Country`, `Device`, `GameGenre` thiếu đúng `60` dòng (`1,98%`), tổng cộng `291` hồ sơ thiếu ít nhất `1` trường.
3. **Rò rỉ kênh thanh toán chéo hệ điều hành (`383` dòng = `12,67%`):** Có `214` giao dịch `Apple Pay` ghi nhận trên thiết bị `Android` và `169` giao dịch `Google Pay` trên `iOS`. Kiểm định Chi-square cho `p = 0,926`, chứng tỏ dữ liệu phân bổ độc lập như có cổng Web-shop hoặc lỗi đồng bộ telemetry.
4. **Dữ liệu vị thành niên (`13–17` tuổi):** Có `331` tài khoản dưới `18` tuổi (`11,17%` trên `2.964` hồ sơ có tuổi), trong đó `318` người phát sinh chi tiêu tổng cộng **`$39.472,41`** (`13,32%` doanh thu), đáng chú ý có `9` Whale dưới `18` tuổi chi `$25.623,04` (cao nhất `$4.931,98`).

---

## Lớp 3 — Thống Kê Mô Tả Các Biến Định Lượng & Phân Loại

| Biến số | Số mẫu hợp lệ | Trung bình | Độ lệch chuẩn | Min | Q1 (P25) | Trung vị (P50) | Q3 (P75) | Max | Nhận xét phân phối |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `InAppPurchaseAmount` (USD) | `2.888` | `$102,58` | `$454,34` | `$0,00` | `$5,99` | `$11,98` | `$17,76` | `$4.964,45` | Lệch phải cực đoan (`Skew = 7,70`, `P90 = $214,58`, `P99 = $2.876,60`) |
| `Age` (tuổi) | `2.964` | `33,53` | `11,99` | `13` | `23` | `33` | `44` | `54` | Phân bố gần đều trong biên `13–54` tuổi |
| `SessionCount` (phiên) | `3.024` | `10,07` | `3,12` | `1` | `8` | `10` | `12` | `22` | Gần đối xứng quanh `10` phiên (`3` outlier MAD nhẹ `0,10%`) |
| `AverageSessionLength` (phút) | `3.024` | `20,07` | `8,59` | `5,01` | `12,68` | `20,31` | `27,42` | `34,99` | Phân bố phẳng từ `5` đến `35` phút |
| `TotalPlaytimeMin` (phút) | `3.024` | `201,96` | `109,14` | `11,01` | `115,92` | `186,38` | `273,21` | `732,16` | Tập trung quanh `3` giờ chơi |
| `FirstPurchaseDaysAfterInstall` | `2.888` | `15,38` | `8,95` | `0` | `8` | `16` | `23` | `30` | `54,36%` mua lần đầu vào ngày `15–30` |

**Cơ cấu các nhóm phân loại chính:**
- `Gender_clean`: `Male` (`1.810`), `Female` (`1.098`), `Missing` (`60`), `Other` (`56`).
- `Device_clean`: `Android` (`1.738`), `iOS` (`1.226`), `Missing` (`60`).
- `PaymentMethod_clean`: Phân bổ rất đồng đều quanh `374–433` giao dịch mỗi kênh (`Debit Card` `433`, `Google Pay` `431`, `Gift Card` `422`, `Carrier Billing` `417`, `Credit Card` `410`, `Paypal` `401`, `Apple Pay` `374`, `Missing` `136`).

---

## Lớp 4 — Khám Phá Tương Quan & Kiểm Định Đa Nhóm

1. **Không có tương quan tuyến tính/đơn điệu giữa hành vi bề mặt và mức chi:** Hệ số Spearman với `InAppPurchaseAmount` đều gần `0`: `Age` (`rho = -0,0060`, `p = 0,7477`), `SessionCount` (`rho = 0,0067`, `p = 0,7179`), `AverageSessionLength` (`rho = -0,0093`, `p = 0,6172`), `TotalPlaytimeMin` (`rho = -0,0093`, `p = 0,6176`), `FirstPurchaseDaysAfterInstall` (`rho = 0,0089`, `p = 0,6330`).
2. **Thời lượng chơi đồng đều giữa 3 phân khúc:** Trung vị thời gian chơi của `Minnow` (`186,65` phút), `Dolphin` (`186,37` phút) và `Whale` (`171,97` phút) không có khác biệt có ý nghĩa thống kê (`Kruskal H = 0,5074`, `p = 0,7759`).
3. **Không có quốc gia hay thể loại nào vượt trội thực sự:** Sau hiệu chỉnh Benjamini-Hochberg FDR, `0/27` quốc gia (`min q = 0,3108`) và `0/15` thể loại (`min q = 0,2110`) đạt ngưỡng ý nghĩa. Doanh thu trung bình cao ở `Afghanistan` (`$227,54`) hay `Racing` (`$160,24`) chỉ phản ánh vài cá nhân Whale trong nhóm mẫu vừa/nhỏ (`n ~ 91–182`), trong khi trung vị vẫn giữ ổn định quanh `$10–$15`.
4. **Sức dự báo bằng đặc trưng tĩnh bằng không:** Mô hình 5-fold Cross-Validation phân loại người chi cao (`Dolphin + Whale`) chỉ đạt `ROC-AUC = 0,5119 ± 0,0315` (Logistic Regression) và `0,4955 ± 0,0197` (Random Forest); hồi quy Ridge trên `log(1 + IAP)` cho `R² = -0,0329`. Điều này khẳng định cần thu thập dữ liệu sự kiện trong trận thay vì dựa vào nhân khẩu học tĩnh.
