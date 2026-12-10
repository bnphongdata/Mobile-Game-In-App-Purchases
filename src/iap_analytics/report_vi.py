"""Generate concise, natural Vietnamese Executive Report (.docx) for Mobile Game IAP.

Author: Bùi Nhất Phong
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

NAVY = RGBColor(27, 54, 93)
SLATE = RGBColor(100, 116, 139)
CRIMSON = RGBColor(185, 58, 0)
DARK_TEXT = RGBColor(30, 41, 59)


def _set_cell_bg(cell, hex_color: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def _add_table(doc: Document, headers: list[str], rows: list[list[str]], col_widths: list[float] | None = None) -> None:
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"
    hdr_cells = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr_cells[i].text = ""
        p = hdr_cells[i].paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(255, 255, 255)
        _set_cell_bg(hdr_cells[i], "1B365D")
        if col_widths:
            hdr_cells[i].width = Inches(col_widths[i])

    for r_idx, row in enumerate(rows):
        cells = table.rows[r_idx + 1].cells
        bg = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(row):
            cells[c_idx].text = ""
            p = cells[c_idx].paragraphs[0]
            run = p.add_run(val)
            run.font.size = Pt(9.2)
            run.font.color.rgb = DARK_TEXT
            _set_cell_bg(cells[c_idx], bg)
            if col_widths:
                cells[c_idx].width = Inches(col_widths[c_idx])


def _add_heading(doc: Document, text: str, level: int = 1) -> None:
    h = doc.add_heading(text, level=level)
    for r in h.runs:
        r.font.color.rgb = NAVY
        r.font.name = "Calibri"


def _add_bullet(doc: Document, lead: str, body: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(4)
    r1 = p.add_run(lead)
    r1.bold = True
    r1.font.size = Pt(10.5)
    r1.font.color.rgb = NAVY
    r2 = p.add_run(body)
    r2.font.size = Pt(10.5)
    r2.font.color.rgb = DARK_TEXT


def _add_page_number_footer(doc: Document) -> None:
    section = doc.sections[0]
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r1 = p.add_run("Bùi Nhất Phong (bnphongdata) | Mobile Game IAP Executive Analysis  |  Trang ")
    r1.font.size = Pt(8.5)
    r1.font.color.rgb = SLATE
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    p._p.append(fld)


def build_vietnamese_report(
    outputs_dir: Path | str = "reports/outputs",
    figures_dir: Path | str = "reports/figures",
    output_docx: Path | str = "reports/Mobile_Game_IAP_Analysis_VI.docx",
) -> Path:
    """Create executive Vietnamese DOCX report grounded in verified JSON/CSV outputs."""
    out_dir = Path(outputs_dir)
    fig_dir = Path(figures_dir)
    docx_path = Path(output_docx)
    docx_path.parent.mkdir(parents=True, exist_ok=True)

    with (out_dir / "analysis_summary.json").open(encoding="utf-8") as f:
        s = json.load(f)
    with (out_dir / "data_quality_audit.json").open(encoding="utf-8") as f:
        audit = json.load(f)
    seg_df = pd.read_csv(out_dir / "segment_summary.csv")
    monthly_df = pd.read_csv(out_dir / "monthly_runrate.csv")

    doc = Document()
    doc.core_properties.author = "Bùi Nhất Phong"
    doc.core_properties.title = "Báo Cáo Phân Tích Dữ Liệu Giao Dịch In-App Purchase (Mobile Game)"
    doc.core_properties.subject = "Mobile Game IAP Revenue Concentration, Telemetry Audit & Player Spend"

    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(10.5)
    style.font.color.rgb = DARK_TEXT

    for sec in doc.sections:
        sec.top_margin = Inches(0.75)
        sec.bottom_margin = Inches(0.75)
        sec.left_margin = Inches(0.8)
        sec.right_margin = Inches(0.8)
        header = sec.header.paragraphs[0]
        hr = header.add_run("Mobile Game In-App Purchases (IAP) — Báo Cáo Phân Tích Điều Hành")
        hr.font.size = Pt(8.5)
        hr.font.color.rgb = SLATE

    _add_page_number_footer(doc)

    # Title Banner
    t = doc.add_paragraph()
    t.paragraph_format.space_after = Pt(2)
    tr = t.add_run("PHÂN TÍCH DỮ LIỆU GIAO DỊCH IN-APP PURCHASE (MOBILE GAME)")
    tr.bold = True
    tr.font.size = Pt(18)
    tr.font.color.rgb = NAVY

    sub = doc.add_paragraph()
    sub.paragraph_format.space_after = Pt(10)
    sr = sub.add_run(
        "Đánh giá cơ cấu doanh thu, kiểm định chênh lệch giữa các nhóm người chơi và kiểm tra chất lượng dữ liệu\n"
        f"Tác giả: Bùi Nhất Phong (bnphongdata)  |  Phạm vi dữ liệu: {audit['raw_rows']:,} người chơi "
        f"({audit['date_min']} đến {audit['date_max']})"
    )
    sr.font.size = Pt(10)
    sr.font.color.rgb = SLATE

    # 1. Tóm tắt cho Ban Điều Hành
    _add_heading(doc, "1. Tóm Tắt Dành Cho Ban Điều Hành (BLUF)", level=1)
    p1 = doc.add_paragraph(
        f"Tổng doanh thu ghi nhận từ {s['kpi_overview']['paying_players_with_amount']:,} người chơi có phát sinh dữ liệu mua hàng "
        f"đạt ${s['kpi_overview']['total_revenue_usd']:,.2f} (còn {s['kpi_overview']['missing_purchase_records']} hồ sơ bị thiếu toàn bộ thông tin mua hàng). "
        "Doanh thu phụ thuộc rất nặng vào nhóm chi tiêu lớn: chỉ 63 người chơi Whale (2,18% số người trả tiền) đã mang về "
        "$175,583.14 — tương đương 59,27% tổng doanh thu. Trong khi đó, 2,433 người chơi Minnow (84,25%) chỉ đóng góp 8,23% ($24,387.37)."
    )
    p1.paragraph_format.space_after = Pt(6)

    p2 = doc.add_paragraph(
        "Điểm quan trọng nhất khi kiểm định thống kê: mức chi tiêu trung bình theo quốc gia (như Afghanistan $227.54) hay thể loại game "
        "(như Racing $160.24) trông có vẻ vượt trội chỉ vì có vài tài khoản Whale rơi ngẫu nhiên vào đó. Khi kiểm tra bằng các phép thử "
        "phi tham số và hiệu chỉnh đa kiểm định (Benjamini-Hochberg FDR), không có quốc gia nào (0/27) hay thể loại nào (0/15) tạo ra sự "
        "khác biệt có ý nghĩa thống kê. Tương tự, mô hình dự đoán từ tuổi, giới tính, thiết bị và số phiên chơi cho điểm ROC-AUC ~0.49–0.51 "
        "(tương đương đoán ngẫu nhiên). Điều này chứng minh bộ dữ liệu nhân khẩu học hiện tại không đủ để tìm ra Whale — doanh nghiệp cần "
        "bổ sung nhật ký hành vi trong game thay vì nhắm quảng cáo mù theo quốc gia hay thể loại."
    )
    p2.paragraph_format.space_after = Pt(8)

    # KPI Summary Table
    _add_table(
        doc,
        ["Chỉ số chính", "Giá trị xác thực", "Ý nghĩa thực tế cho vận hành"],
        [
            ["Tổng số hồ sơ người chơi", f"{audit['raw_rows']:,}", "2,888 có dữ liệu chi tiêu + 136 thiếu toàn bộ 4 cột giao dịch"],
            ["Tổng doanh thu ghi nhận", f"${s['kpi_overview']['total_revenue_usd']:,.2f}", "Tính trên 2,888 người có số tiền mua hàng (không điền 0 vào 136 dòng thiếu)"],
            ["Chi tiêu Trung vị vs. Trung bình", "$11.98 vs. $102.58", "Trung bình bị kéo lên gấp 8.56 lần bởi nhóm Whale (Độ lệch Skew = 7.70)"],
            ["Hệ số tập trung Gini", f"{s['kpi_overview']['gini_coefficient']:.4f}", "Mức độ tập trung cực cao: Top 10% người chơi nắm 85.56% doanh thu"],
            ["Tốc độ doanh thu ngày (Jan–Aug)", "$1,126 – $1,698/ngày", "Tháng 8 ($15.4k) chỉ mới ghi nhận 13 ngày đầu, tốc độ ngày ($1,184/d) vẫn ổn định"],
            ["Tài khoản dưới 18 tuổi (13–17)", "318 người trả tiền ($39,472)", "Chiếm 13.32% doanh thu, gồm 9 Whale vị thành niên chi tới $25,623 (max $4,932)"],
        ],
        col_widths=[2.0, 1.5, 3.4],
    )
    doc.add_paragraph()

    # 2. Cơ cấu phân tầng
    _add_heading(doc, "2. Mất Cân Đối Doanh Thu & Bẫy Trung Bình", level=1)
    seg_rows = []
    for _, r in seg_df.iterrows():
        seg_rows.append(
            [
                str(r["SpendingSegment"]),
                f"{int(r['paying_users']):,} ({r['payer_share_pct']:.2f}%)",
                f"${r['total_revenue_usd']:,.2f} ({r['revenue_share_pct']:.2f}%)",
                f"${r['median_usd']:,.2f}",
                f"${r['mean_usd']:,.2f}",
                f"${r['min_usd']:,.2f} – ${r['max_usd']:,.2f}",
            ]
        )
    _add_table(
        doc,
        ["Phân khúc", "Số người trả tiền", "Doanh thu (Tỷ trọng)", "Trung vị", "Trung bình", "Biên độ chi tiêu"],
        seg_rows,
        col_widths=[0.9, 1.25, 1.6, 0.85, 0.9, 1.4],
    )
    doc.add_paragraph()

    _add_bullet(
        doc,
        "Rủi ro mất khách hàng VIP: ",
        "Top 1% (29 người) đóng góp 39.09% doanh thu ($115,796.90) và Top 2% (58 người) nắm 58.00%. Chỉ cần mất 5–10 tài khoản Whale "
        "mà không có lớp Dolphin kế cận sẽ làm doanh thu tháng hụt ngay lập tức.",
    )
    _add_bullet(
        doc,
        "Ba dải chi tiêu tách biệt hoàn toàn: ",
        "Minnow nằm gọn trong $0.00–$20.00, Dolphin trong $20.53–$497.91 và Whale trong $608.21–$4,964.45 (không có giá trị bất thường "
        "nội bộ trong từng phân khúc). Vì vậy không được phép loại bỏ các điểm >$42.95 như nhiễu — đó là 91.77% doanh thu thật.",
    )

    doc.add_picture(str(fig_dir / "01_revenue_pareto_concentration.png"), width=Inches(6.6))
    doc.add_picture(str(fig_dir / "02_spend_distribution_skew_by_tier.png"), width=Inches(6.6))

    # 3. Kiểm định Quốc gia, Thể loại, Thiết bị
    _add_heading(doc, "3. Kiểm Định Chênh Lệch: Quốc Gia, Thể Loại, Thiết Bị & Thời Gian", level=1)
    _add_bullet(
        doc,
        "Quốc gia & Thể loại không tạo khác biệt thật: ",
        "Kiểm định Kruskal-Wallis trên mức chi tiêu cho p = 0.113 (Quốc gia) và p = 0.739 (Thể loại). Sau khi hiệu chỉnh đa kiểm định "
        "Benjamini-Hochberg FDR trên toàn bộ 27 quốc gia và 15 thể loại, tỷ lệ Dolphin+Whale không có nhóm nào đạt ngưỡng ý nghĩa "
        "(min q = 0.311 và 0.211). Mức trung vị giữa các nước đều quanh $10–$15.",
    )
    _add_bullet(
        doc,
        "iOS nhỉnh hơn Android không đáng kể: ",
        "Dù kiểm định Mann-Whitney cho p = 0.0496, mức độ ảnh hưởng Cliff's Delta chỉ là 0.043 (rất nhỏ, gần như bằng 0). "
        "Chênh lệch trung vị chỉ +$1.27 ($12.84 vs. $11.57), còn khoảng tin cậy 95% của chênh lệch trung bình [-$17.82, +$51.04] cắt qua 0.",
    )
    _add_bullet(
        doc,
        "Nhân khẩu học & số phiên chơi không dự đoán được người chi mạnh: ",
        "Tương quan Spearman giữa số tiền mua hàng với Tuổi (-0.006), Số phiên (+0.007), Thời lượng phiên (-0.009) và Số ngày tới lần mua "
        "đầu tiên (+0.009) đều gần bằng 0. Kiểm tra chéo 5-fold bằng Logistic Regression (ROC-AUC = 0.5136) và Random Forest (ROC-AUC = 0.4910) "
        "cho thấy không thể dự đoán Dolphin/Whale từ các chỉ số tổng hợp hiện có.",
    )
    _add_bullet(
        doc,
        "Tháng 8/2025 giảm chỉ vì dữ liệu mới chốt đến ngày 13/08: ",
        f"7 tháng đủ ngày (Jan–Jul) đạt $33.4k–$50.9k/tháng (Kruskal p = 0.578). Tháng 8 ghi nhận ${monthly_df.iloc[-1]['total_revenue_usd']:,.2f} "
        f"trong 13 ngày, tương đương tốc độ ${monthly_df.iloc[-1]['daily_run_rate_usd']:,.2f}/ngày — hoàn toàn bình thường so với đầu năm.",
    )

    doc.add_picture(str(fig_dir / "03_country_genre_mean_vs_median_trap.png"), width=Inches(6.6))
    doc.add_picture(str(fig_dir / "04_monthly_runrate_and_partial_aug.png"), width=Inches(6.6))

    # 4. Kiểm toán dữ liệu & Rủi ro pháp lý
    _add_heading(doc, "4. Cảnh Báo Chất Lượng Dữ Liệu & Tuân Thủ Tài Khoản Dưới 18 Tuổi", level=1)
    _add_bullet(
        doc,
        "Lỗ hổng ghi nhận thanh toán theo hệ điều hành: ",
        f"Có {audit['android_apple_pay_count']} giao dịch Apple Pay gắn trên thiết bị Android và {audit['ios_google_pay_count']} giao dịch "
        f"Google Pay gắn trên iOS (kiểm định Chi-square p = {audit['device_payment_chi2_p']:.3f} — hai biến độc lập hoàn toàn). Cần kiểm tra "
        "lại việc gộp giao dịch web-store hoặc quy trình sinh dữ liệu mẫu trước khi báo cáo tỷ lệ theo kênh thanh toán.",
    )
    _add_bullet(
        doc,
        "136 hồ sơ thiếu đồng loạt 4 trường mua hàng: ",
        "111 Minnow, 20 Dolphin và 5 Whale bị trống cả số tiền, ngày mua đầu, ngày mua cuối và phương thức thanh toán. Cần đối soát với log "
        "cổng thanh toán (Apple/Google/Stripe) để tránh thất thoát ghi nhận doanh thu.",
    )
    _add_bullet(
        doc,
        "Rủi ro hoàn tiền & quy định bảo vệ trẻ em (13–17 tuổi): ",
        f"Nhóm tuổi 13–17 có {s['minor_compliance_risk']['minor_payers']} người trả tiền, tạo ra ${s['minor_compliance_risk']['minor_revenue_usd']:,.2f} "
        f"(13.32% doanh thu), trong đó có tới 9 Whale dưới 18 tuổi chi tổng cộng ${s['minor_compliance_risk']['minor_whale_revenue_usd']:,.2f} "
        f"(cao nhất ${s['minor_compliance_risk']['minor_whale_max_usd']:,.2f}) bằng thẻ tín dụng, thẻ ghi nợ và cước viễn thông. "
        "Đây là rủi ro lớn về khiếu nại hoàn tiền (chargeback) và quy định của App Store / Google Play.",
    )

    doc.add_picture(str(fig_dir / "05_telemetry_audit_and_minor_risk.png"), width=Inches(6.6))

    # 5. Kết luận & Những việc cần làm
    _add_heading(doc, "5. Kết Luận & Những Việc Cần Làm", level=1)
    actions = [
        ("Ngừng dồn ngân sách quảng cáo theo bảng xếp hạng trung bình quốc gia/thể loại: ",
         "Không tăng ngân sách vào Afghanistan hay Racing chỉ dựa trên doanh thu trung bình, vì chênh lệch hiện tại là ngẫu nhiên do vài Whale. Thay vào đó, giữ phân bổ UA theo quy mô người dùng và chi phí CPI thực tế."),
        ("Gắn thêm tracking hành vi chi tiết trong game (Event-Level Telemetry): ",
         "Vì tuổi, giới tính, thiết bị và số phiên tổng không dự đoán được người chi mạnh, đội kỹ thuật cần thu thập chuỗi sự kiện trước lúc mua (mức kẹt ải, số lần hết tài nguyên, tương tác bang hội, số lần mở cửa hàng)."),
        ("Thiết kế lộ trình nâng cấp từ Minnow lên Dolphin ($20–$100): ",
         "84.25% người chơi đang dừng ở mức trung vị $10.09. Thử nghiệm gói Starter/Battle Pass giá $19.99–$29.99 có giá trị cao để dịch chuyển 5–10% Minnow lên nhóm Dolphin, giảm sự lệ thuộc 59.3% vào nhóm Whale."),
        ("Siết kiểm soát thanh toán cho tài khoản 13–17 tuổi & sửa lỗi đồng bộ log: ",
         "Áp dụng hạn mức chi tiêu ngày/tháng hoặc bước xác nhận phụ huynh cho nhóm dưới 18 tuổi; đồng thời vá lỗi thiếu 136 bản ghi giao dịch và tách riêng nguồn thanh toán Web-shop khỏi In-App Store."),
        ("Kiểm chứng hiệu quả bằng thử nghiệm nhóm đối chứng (Holdout 10–15%): ",
         "Khi tung gói nâng cấp Dolphin hoặc chương trình chăm sóc VIP cho Whale, luôn giữ lại 10–15% người dùng đối chứng ngẫu nhiên (kiểm tra cân bằng mẫu SRM p > 0.01) để đo doanh thu tăng thêm ròng trước khi mở rộng toàn bộ."),
    ]
    for lead, body in actions:
        _add_bullet(doc, lead, body)

    doc.save(docx_path)
    return docx_path


if __name__ == "__main__":
    out = build_vietnamese_report()
    print("Generated:", out)
