# Kiểm Chứng Chéo SQL & Phân Tích Độ Nhạy

**Tác giả:** Bùi Nhất Phong (`bnphongdata`)  
**Dữ liệu nguồn:** `reports/outputs/validation_summary.json`, `sql/02_cleaning.sql`, `sql/03_analysis.sql`

---

## 1. Đối Chiếu Độc Lập Giữa Python Và SQLite (`0` Sai Lệch)

Để đảm bảo toàn bộ số liệu không phụ thuộc vào một luồng xử lý duy nhất, toàn bộ quy tắc làm sạch và tổng hợp đã được viết lại độc lập bằng SQL chuẩn (`sql/02_cleaning.sql` và `sql/03_analysis.sql`) trên engine `SQLite 3.50.4` và đối chiếu tự động với đầu ra Python (`src/iap_analytics/validation.py`).

| Hạng mục kiểm tra | Kết quả SQLite | Kết quả Python | Chênh lệch |
|---|---:|---:|---:|
| Tổng số hồ sơ người chơi (`total_players`) | `3.024` | `3.024` | `0` |
| Người chơi có dữ liệu mua hàng (`paying_players`) | `2.888` | `2.888` | `0` |
| Dòng thiếu đồng loạt 4 trường mua hàng | `136` | `136` | `0` |
| Tổng doanh thu IAP ghi nhận (USD) | `$296.259,31` | `$296.259,31` | `$0,00` |
| Phân khúc **Minnow** (`n` / Doanh thu) | `2.433` / `$24.387,37` | `2.433` / `$24.387,37` | `$0,00` |
| Phân khúc **Dolphin** (`n` / Doanh thu) | `392` / `$96.288,80` | `392` / `$96.288,80` | `$0,00` |
| Phân khúc **Whale** (`n` / Doanh thu) | `63` / `$175.583,14` | `63` / `$175.583,14` | `$0,00` |
| Người mua dưới 18 tuổi (`13–17`) | `318` (`$39.472,41`, `9` Whale) | `318` (`$39.472,41`, `9` Whale) | `$0,00` |
| Giao dịch lệch kênh thanh toán theo OS | `383` (`214` Android+Apple Pay, `169` iOS+GPay) | `383` | `0` |

---

## 2. Phân Tích Độ Nhạy Qua 7 Kịch Bản Kiểm Thử

Các kết luận chính của dự án tiếp tục được kiểm tra độ bền vững khi chặn trần ngoại lai tại `P99` (`$2.876,60`), loại bỏ lần lượt nhóm vị thành niên (`<18` tuổi), tháng 8 chưa đủ ngày (`2025-08`), `383` dòng lệch kênh thanh toán, và chia đôi ngẫu nhiên tập dữ liệu (`50% / 50%`, seed cố định `42`).

| Kịch bản kiểm định | Số người mua (`n`) | Tổng doanh thu | Trung vị | Gini | Tỷ trọng Whale | Cliff's Delta (`iOS vs Android`) | Kruskal Quốc gia (`p`) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Baseline (Toàn bộ dữ liệu)** | `2.888` | `$296.259,31` | `$11,98` | `0,8743` | `59,27%` | `0,0433` | `0,1126` |
| **Chặn trần P99 (`$2.876,60`)** | `2.888` | `$263.883,82` | `$11,98` | `0,8597` | `54,27%` | `0,0433` | `0,1125` |
| **Loại nhóm vị thành niên (`<18`)** | `2.570` | `$256.786,90` | `$11,86` | `0,8729` | `58,40%` | `0,0375` | `0,1679` |
| **Loại tháng 8 thiếu ngày (chỉ T1–T7)** | `2.713` | `$280.873,84` | `$11,98` | `0,8759` | `60,06%` | `0,0488` | `0,1585` |
| **Loại 383 dòng lệch kênh OS** | `2.505` | `$254.445,41` | `$12,02` | `0,8734` | `58,73%` | `0,0329` | `0,1216` |
| **Nửa mẫu A (Split-half 50%)** | `1.444` | `$130.966,27` | `$11,80` | `0,8703` | `57,29%` | `0,0384` | `0,5642` |
| **Nửa mẫu B (Split-half 50%)** | `1.444` | `$165.293,04` | `$12,09` | `0,8763` | `60,84%` | `0,0478` | `0,1365` |

### Nhận Xét Độ Bền Kết Luận

1. **Mức chi tiêu trung vị cực kỳ ổn định:** Dao động trong biên hẹp `$11,80 – $12,09` trên mọi lát cắt, cho thấy trung vị phản ánh trung thực hành vi người chơi phổ thông hơn hẳn giá trị trung bình (`$90,70 – $114,47`).
2. **Phụ thuộc nhóm Whale không phải do vài cá biệt cực trị hay lỗi log:** Ngay cả khi chặn trần `P99` (`$2.876,60`), tỷ trọng Whale vẫn ở mức `54,27%` và hệ số Gini đạt `0,8597`; tương tự khi loại bỏ nhóm dưới 18 tuổi, tháng 8 hoặc dòng lệch kênh thanh toán (`58,40% – 60,06%`).
3. **Không có khác biệt quốc gia hoặc thiết bị bị che lấp bởi nhiễu kỹ thuật:** Ở cả 7 kịch bản, `Cliff's Delta` giữa iOS và Android luôn dưới `0,05` (mức không đáng kể) và kiểm định Kruskal-Wallis theo quốc gia đều có `p > 0,11`.

---

## 3. Giới Hạn Dữ Liệu & Phạm Vi Suy Diễn

- **Dữ liệu chụp cắt ngang (Cross-sectional snapshot):** Chỉ ghi nhận tổng chi tiêu tích lũy và ngày mua gần nhất, không có lịch sử từng giao dịch nên không dựng được đường cong giữ chân (Cohort Retention) hay mô hình giá trị vòng đời lặp lại (BG/NBD).
- **Chưa chứng minh quan hệ nhân quả:** Toàn bộ phát hiện hiện tại là kết quả quan sát trên dữ liệu lịch sử. Mọi đề xuất thay đổi gói giá hoặc ưu đãi ngày 14+ cần chạy thử nghiệm đối chứng ngẫu nhiên (`10%–15%` nhóm Holdout) trước khi mở rộng toàn hệ thống.
