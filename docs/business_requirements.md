# Tài Liệu Yêu Cầu Nghiệp Vụ (Business Requirements Document)

**Tác giả:** Bùi Nhất Phong (`bnphongdata`)  
**Lĩnh vực nghiệp vụ:** Gaming & In-App Monetization  
**Dữ liệu đầu vào:** `mobile_game_inapp_purchases.csv` (`3.024` hồ sơ người chơi, từ `2025-01-01` đến `2025-08-13`)

---

## 1. Bối Cảnh & Vấn Đề Kinh Doanh

Doanh thu In-App Purchase (IAP) của tựa game di động đạt **$296.259,31** trên `2.888` người chơi có ghi nhận giao dịch. Tuy nhiên, đội ngũ vận hành và marketing đang đối mặt với ba câu hỏi quyết định ngân sách:

1. Mức chi tiêu trung bình (`$102,58`) cao hơn rất nhiều so với cảm nhận thực tế ở một số quốc gia (ví dụ Afghanistan đạt trung bình `$227,54`) và thể loại game (Racing đạt trung bình `$160,24`). Liệu có nên tăng chi phí thu hút người dùng (UA) vào các thị trường và thể loại này?
2. Liệu nhân khẩu học (tuổi, giới tính), thiết bị (`iOS` / `Android`), hay tổng thời gian chơi có giúp dự đoán sớm nhóm chi tiêu cao (`Dolphin` và `Whale`) hay không?
3. Chất lượng dữ liệu ghi nhận giao dịch hiện có sai lệch gì ảnh hưởng đến báo cáo doanh thu tháng, hệ thống thanh toán và tuân thủ độ tuổi vị thành niên (`13–17` tuổi)?

---

## 2. Bên Liên Quan & Các Phương Án Quyết Định

- **Người ra quyết định chính:** Giám đốc Sản phẩm (Product Lead), Trưởng nhóm Tăng trưởng/UA (Growth Lead) và Bộ phận Vận hành/Kiểm toán dữ liệu.
- **Các phương án đang cân nhắc:**
  - **Phương án A (Dồn ngân sách theo Mean):** Tăng chi quảng cáo vào các quốc gia/thể loại có doanh thu trung bình cao và nhắm mục tiêu theo nhân khẩu học.
  - **Phương án B (Tái phân bổ theo dữ liệu thực & Bổ sung Event Telemetry):** Giữ phân bổ UA theo quy mô/CPI thực tế, gắn nhật ký hành vi chi tiết trước khi mua, thử nghiệm gói nâng cấp `Minnow → Dolphin`, đồng thời kiểm soát rủi ro thanh toán nhóm dưới 18 tuổi và vá lỗi log.
  - **Phương án C (Giữ nguyên hiện trạng):** Không thay đổi chiến lược UA, gói IAP hay quy trình kiểm toán dữ liệu.

---

## 3. Câu Hỏi Kinh Doanh & Giả Thuyết Kiểm Định Trước

| Mã | Giả thuyết kiểm định (đặt trước khi phân tích) | Phép kiểm định chính | Ngưỡng & Tiêu chí đánh giá |
|---|---|---|---|
| **H1** | Doanh thu tập trung cực đoan vào một tỷ lệ rất nhỏ nhóm Whale, làm giá trị trung bình sai lệch lớn so với trung vị. | Lorenz/Gini, Skewness, MAD (`\|M\| > 3.5`), Median/IQR | Gini `> 0.70`, Skew `> 1.0`, so sánh song song Mean vs. Median |
| **H2** | Chênh lệch chi tiêu giữa các quốc gia và thể loại game là khác biệt có ý nghĩa thống kê. | Kruskal-Wallis, Fisher Exact + hiệu chỉnh đa kiểm định Benjamini-Hochberg FDR | `q_FDR < 0.05` sau khi hiệu chỉnh toàn bộ `27` quốc gia và `15` thể loại |
| **H3** | Người dùng `iOS` chi tiêu cao hơn đáng kể so với `Android`. | Mann-Whitney U, Cliff's Delta, Bootstrap 95% CI (5.000 mẫu) | `p < 0.05` kèm kích thước hiệu ứng không ở mức không đáng kể (`\|delta\| >= 0.147`) |
| **H4** | Thời lượng chơi, tuổi, giới tính hoặc ngày mua đầu tiên dự đoán được phân khúc chi tiêu cao (`Dolphin`/`Whale`). | Kruskal-Wallis, Spearman rho, 5-Fold Cross-Validation (Logit, RF, Ridge) | `ROC-AUC >= 0.65` trên tập kiểm định chéo |
| **H5** | Có bất thường kỹ thuật về kỳ dữ liệu chưa trọn tháng, kênh thanh toán lệch hệ điều hành và rủi ro vị thành niên. | Kiểm tra biên ngày, Chi-square `Device × PaymentMethod`, lọc `Age < 18` | Định lượng chính xác số dòng ảnh hưởng và tỷ trọng doanh thu |

---

## 4. Chỉ Số Mục Tiêu, Chỉ Số Rào Chắn & Ngưỡng Sai Lầm

- **Chỉ số mục tiêu chính:** Tổng doanh thu ghi nhận (`$296.259,31`), Doanh thu trung vị (`$11,98`), Tỷ trọng doanh thu Whale (`59,27%`), Tỷ lệ người chi cao (`Dolphin + Whale = 15,79%`), Tốc độ doanh thu ngày (`$/ngày`).
- **Chỉ số rào chắn (Guardrails):**
  - Tỷ lệ hồ sơ thiếu dữ liệu mua hàng (`136 / 3.024 = 4,50%`) — tuyệt đối không điền `0` làm tụt trung vị giả tạo.
  - Cảnh báo cỡ mẫu nhỏ (`n < 30`) khi cắt lát theo quốc gia hoặc tổ hợp phân khúc.
  - Tỷ trọng doanh thu từ nhóm vị thành niên `13–17` tuổi (`13,32%` = `$39.472,41`) — tránh tối ưu doanh thu bằng cách khai thác nhóm dễ phát sinh hoàn tiền.
- **Chi phí sai lầm:**
  - *Sai lầm loại I (False Positive):* Tin rằng Afghanistan hoặc Racing sinh lời vượt trội và đốt ngân sách UA vào nhóm nhiễu cỡ mẫu nhỏ.
  - *Sai lầm loại II (False Negative):* Xóa bỏ các giao dịch `Whale` vì tưởng là ngoại lai thống kê, làm mất `59,27%` doanh thu thực tế trong báo cáo.

---

## 5. Phạm Vi & Giả Định Chính

- **Trong phạm vi:** Làm sạch, kiểm toán chất lượng, kiểm định thống kê trên tập dữ liệu chụp cắt ngang `3.024` người chơi, đối chiếu SQL độc lập, trực quan hóa 6 biểu đồ PNG, báo cáo điều hành tiếng Việt và Dashboard Power BI 3 trang.
- **Ngoài phạm vi:** Dữ liệu giao dịch lặp lại theo thời gian từng hóa đơn (không có bảng lịch sử từng đơn hàng), chi phí CPI/CAC theo kênh quảng cáo và nhật ký hành vi trong trận (event-level telemetry).
- **Giả định:** Đơn vị tiền tệ của `InAppPurchaseAmount` là `USD`; khoảng thời gian `2025-01-01` đến `2025-08-13` phản ánh ngày mua gần nhất được hệ thống ghi nhận; `136` dòng thiếu đồng loạt 4 trường mua hàng là lỗi thiếu log giao dịch chứ không phải người chơi chi `$0`.
