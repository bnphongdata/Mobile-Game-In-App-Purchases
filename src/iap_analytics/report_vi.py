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
    r1 = p.add_run("Bùi Nhất Phong (bnphongdata) | Mobile Game IAP Analysis  |  Trang ")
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
    with (out_dir / "validation_summary.json").open(encoding="utf-8") as f:
        val_summary = json.load(f)
    seg_df = pd.read_csv(out_dir / "segment_summary.csv")
    monthly_df = pd.read_csv(out_dir / "monthly_runrate.csv")

    doc = Document()
    doc.core_properties.author = "Bùi Nhất Phong"
    doc.core_properties.title = "Báo Cáo Phân Tích Dữ Liệu Giao Dịch In-App Purchase (Mobile Game)"
    doc.core_properties.subject = "Mobile Game IAP Revenue Concentration, Telemetry Audit & Conversion Timing"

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

    t = doc.add_paragraph()
    t.paragraph_format.space_after = Pt(2)
    tr = t.add_run("PHÂN TÍCH DỮ LIỆU GIAO DỊCH IN-APP PURCHASE (MOBILE GAME)")
    tr.bold = True
    tr.font.size = Pt(18)
    tr.font.color.rgb = NAVY

    sub = doc.add_paragraph()
    sub.paragraph_format.space_after = Pt(10)
    sr = sub.add_run(
        "Cơ cấu doanh thu, kiểm định thống kê đa nhóm, thời lượng chơi & kiểm toán chất lượng dữ liệu\n"
        f"Tác giả: Bùi Nhất Phong (bnphongdata)  |  Phạm vi: {audit['raw_rows']:,} người chơi "
        f"({audit['date_min']} đến {audit['date_max']})"
    )
    sr.font.size = Pt(10)
    sr.font.color.rgb = SLATE

    # 1. Tóm tắt điều hành
    _add_heading(doc, "1. Tóm Tắt Kết Quả & Khuyến Nghị Chính", level=1)
    p1 = doc.add_paragraph(
        f"Tổng doanh thu ghi nhận từ {s['kpi_overview']['paying_players_with_amount']:,} người chơi có phát sinh dữ liệu mua hàng "
        f"đạt ${s['kpi_overview']['total_revenue_usd']:,.2f} (còn {s['kpi_overview']['missing_purchase_records']} hồ sơ bị thiếu toàn bộ thông tin mua hàng). "
        "Doanh thu phụ thuộc rất lớn vào nhóm chi tiêu cao: chỉ 63 tài khoản Whale (2,18% số người trả tiền) mang về "
        "$175,583.14 — tương đương 59,27% tổng doanh thu. Trong khi đó, 2,433 người chơi Minnow (84,25%) chỉ đóng góp 8,23% ($24,387.37)."
    )
    p1.paragraph_format.space_after = Pt(6)

    p2 = doc.add_paragraph(
        "Khi kiểm định thống kê nghiêm ngặt, mức chi tiêu trung bình cao ở một vài quốc gia (Afghanistan $227.54) hay thể loại "
        "(Racing $160.24) chỉ là kết quả ngẫu nhiên của vài Whale. Phép kiểm phi tham số và hiệu chỉnh đa kiểm định (Benjamini-Hochberg FDR) "
        "xác nhận không có quốc gia nào (0/27) hay thể loại nào (0/15) khác biệt thực sự. Thời lượng chơi tổng (SessionCount × AverageSessionLength) "
        "cũng gần như giống hệt giữa Whale, Dolphin và Minnow (trung vị 172–187 phút, p = 0.776), và mô hình 5-fold CV cho ROC-AUC ~0.50–0.51. "
        "Doanh nghiệp cần gắn nhật ký sự kiện trong game để nhận diện người có xu hướng chi lớn thay vì nhắm quảng cáo theo nhân khẩu học."
    )
    p2.paragraph_format.space_after = Pt(8)

    _add_table(
        doc,
        ["Chỉ số chính", "Giá trị xác thực", "Ý nghĩa vận hành"],
        [
            ["Tổng số hồ sơ người chơi", f"{audit['raw_rows']:,}", "2,888 có giao dịch + 136 thiếu toàn bộ 4 cột mua hàng"],
            ["Tổng doanh thu ghi nhận", f"${s['kpi_overview']['total_revenue_usd']:,.2f}", "Tính trên 2,888 người trả tiền (không điền 0 vào dòng thiếu)"],
            ["Trung vị vs. Trung bình", "$11.98 vs. $102.58", "Trung bình bị kéo gấp 8.56× bởi nhóm Whale (Skew = 7.70)"],
            ["Hệ số tập trung Gini", f"{s['kpi_overview']['gini_coefficient']:.4f}", "Top 10% người chơi nắm giữ 85.56% doanh thu"],
            ["Thời lượng chơi trung vị", "186.38 phút", "Đồng đều giữa Minnow (186.65 phút), Dolphin (186.37 phút), Whale (171.97 phút)"],
            ["Tốc độ doanh thu ngày", "$1,126 – $1,698/ngày", "Tháng 8 ($15.4k) chỉ mới có 13 ngày, tốc độ $1,184/ngày ổn định"],
            ["Nhóm dưới 18 tuổi (13–17)", "318 người trả tiền ($39,472)", "13.32% doanh thu, gồm 9 Whale vị thành niên chi $25,623"],
        ],
        col_widths=[1.95, 1.55, 3.4],
    )
    doc.add_paragraph()

    # 2. Phân tầng & Tập trung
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
        ["Phân khúc", "Người trả tiền", "Doanh thu (Tỷ trọng)", "Trung vị", "Trung bình", "Biên độ chi tiêu"],
        seg_rows,
        col_widths=[0.9, 1.25, 1.6, 0.85, 0.9, 1.4],
    )
    doc.add_paragraph()

    _add_bullet(
        doc,
        "Rủi ro phụ thuộc nhóm VIP: ",
        "Top 1% (29 người) nắm 39.09% doanh thu ($115,796.90) và Top 2% (58 người) nắm 58.00%. Mất một số ít Whale sẽ làm hụt doanh thu ngay lập tức.",
    )
    _add_bullet(
        doc,
        "Ba phân khúc tách biệt rõ ràng: ",
        "Minnow ($0.00–$20.00), Dolphin ($20.53–$497.91) và Whale ($608.21–$4,964.45) không chồng lấn và có 0 giá trị ngoại lai nội bộ (MAD). Không được xóa các điểm >$42.95 vì đó là 91.77% doanh thu thật.",
    )
    doc.add_picture(str(fig_dir / "01_revenue_pareto_concentration.png"), width=Inches(6.6))
    doc.add_picture(str(fig_dir / "02_spend_distribution_skew_by_tier.png"), width=Inches(6.6))

    # 3. Kiểm định Quốc gia, Thể loại, Thiết bị & Thời lượng chơi
    _add_heading(doc, "3. Kiểm Định Theo Nhóm, Thời Lượng Chơi & Thời Điểm Mua Đầu", level=1)
    _add_bullet(
        doc,
        "Quốc gia & Thể loại không tạo khác biệt có ý nghĩa: ",
        "Kruskal-Wallis cho p = 0.113 (Quốc gia) và p = 0.739 (Thể loại); Benjamini-Hochberg FDR cho 0/27 quốc gia (min q = 0.311) và 0/15 thể loại (min q = 0.211). Dù Ấn Độ có lượng người dùng gấp ~2.2 lần các nước khác (234 người mua, $34,204), tỷ lệ Dolphin+Whale (17.52%) vẫn tương đương phần còn lại (15.77%, Fisher p = 0.513).",
    )
    _add_bullet(
        doc,
        "Thiết bị iOS vs. Android gần như tương đương: ",
        "Dù Mann-Whitney p = 0.0496, mức độ ảnh hưởng Cliff's Delta chỉ là 0.043 (rất nhỏ), chênh lệch trung vị +$1.27 và khoảng tin cậy 95% của chênh lệch trung bình [-$17.82, +$51.04] cắt qua 0.",
    )
    _add_bullet(
        doc,
        "Thời lượng chơi không quyết định mức chi & 54% mua sau ngày 14: ",
        "Tổng thời gian chơi trung vị của Minnow (186.7 phút), Dolphin (186.4 phút) và Whale (172.0 phút) không khác biệt (Kruskal p = 0.776; Spearman rho = -0.009). Ngoài ra, 54.4% người mua (1,570/2,888) giao dịch lần đầu vào ngày 15–30 (chiếm 53.1% doanh thu), nhưng tỷ lệ Dolphin+Whale ổn định quanh 12%–18% ở mọi mốc thời gian.",
    )
    _add_bullet(
        doc,
        "Tháng 8/2025 giảm do mới ghi nhận đến ngày 13/08: ",
        f"7 tháng đủ ngày (Jan–Jul) ổn định ($33.4k–$50.9k, Kruskal p = 0.578). Tháng 8 đạt ${monthly_df.iloc[-1]['total_revenue_usd']:,.2f} trong 13 ngày, tương đương ${monthly_df.iloc[-1]['daily_run_rate_usd']:,.2f}/ngày — bình thường so với đầu năm.",
    )
    doc.add_picture(str(fig_dir / "03_country_genre_mean_vs_median_trap.png"), width=Inches(6.6))
    doc.add_picture(str(fig_dir / "04_monthly_runrate_and_partial_aug.png"), width=Inches(6.6))
    doc.add_picture(str(fig_dir / "06_playtime_and_conversion_timing.png"), width=Inches(6.6))

    # 4. Kiểm toán dữ liệu & Tuân thủ
    _add_heading(doc, "4. Cảnh Báo Chất Lượng Dữ Liệu & Tuổi Vị Thành Niên", level=1)
    _add_bullet(
        doc,
        "Lệch kênh thanh toán theo hệ điều hành: ",
        f"Ghi nhận {audit['android_apple_pay_count']} giao dịch Apple Pay trên Android và {audit['ios_google_pay_count']} Google Pay trên iOS (Chi-square p = {audit['device_payment_chi2_p']:.3f}). Cần tách log thanh toán Web-shop khỏi Store hoặc rà soát lại pipeline thu thập dữ liệu.",
    )
    _add_bullet(
        doc,
        "136 hồ sơ thiếu đồng loạt 4 cột mua hàng: ",
        "111 Minnow, 20 Dolphin và 5 Whale bị trống toàn bộ số tiền, ngày mua và phương thức thanh toán — cần đối soát với log cổng thanh toán.",
    )
    _add_bullet(
        doc,
        "Rủi ro hoàn tiền với tài khoản 13–17 tuổi: ",
        f"Nhóm tuổi 13–17 có {s['minor_compliance_risk']['minor_payers']} người trả tiền ($39,472.41, chiếm 13.32% doanh thu), gồm 9 Whale vị thành niên chi ${s['minor_compliance_risk']['minor_whale_revenue_usd']:,.2f} (cao nhất ${s['minor_compliance_risk']['minor_whale_max_usd']:,.2f}).",
    )
    doc.add_picture(str(fig_dir / "05_telemetry_audit_and_minor_risk.png"), width=Inches(6.6))

    # 5. Kiểm chứng chéo SQL & Phân tích độ nhạy
    _add_heading(doc, "5. Kiểm Chứng Chéo SQL & Phân Tích Độ Nhạy", level=1)
    sql_val = val_summary["sql_cross_validation"]
    p_sens = doc.add_paragraph(
        f"Toàn bộ số liệu tổng hợp đã được tính toán lại độc lập bằng {sql_val['engine']} (sql/02_cleaning.sql và sql/03_analysis.sql) "
        f"và đối chiếu với Python với {sql_val['discrepancies_count']} sai lệch (khớp chính xác 2,888 người trả tiền và "
        f"${sql_val['kpi_parity']['total_revenue_usd']:,.2f}). Kiểm tra độ nhạy qua 7 kịch bản xác nhận kết luận không đổi "
        "khi chặn trần P99, loại nhóm dưới 18 tuổi, loại tháng 8 thiếu ngày, loại 383 dòng lệch OS hay chia đôi ngẫu nhiên mẫu."
    )
    p_sens.paragraph_format.space_after = Pt(6)

    sens_rows = []
    for sc in val_summary["sensitivity_analysis"]["scenarios"]:
        sens_rows.append(
            [
                str(sc["scenario"]),
                f"{int(sc['n_payers']):,}",
                f"${sc['median_usd']:,.2f}",
                f"{sc['gini']:.3f}",
                f"{sc['whale_revenue_share_pct']:.2f}%",
                f"{sc['country_kruskal_p']:.3f}",
            ]
        )
    _add_table(
        doc,
        ["Kịch bản kiểm tra", "Số người mua", "Trung vị", "Gini", "Tỷ trọng Whale", "Kruskal Quốc gia (p)"],
        sens_rows,
        col_widths=[2.25, 0.85, 0.8, 0.7, 1.05, 1.25],
    )
    doc.add_paragraph()

    # 6. Kết luận & Việc cần làm
    _add_heading(doc, "6. Kết Luận & Những Việc Cần Làm", level=1)
    actions = [
        ("Ngừng dồn ngân sách quảng cáo theo Mean quốc gia/thể loại: ",
         "Không tăng chi vào Afghanistan hay Racing chỉ dựa trên doanh thu trung bình; phân bổ theo quy mô người dùng và chi phí CPI thực tế."),
        ("Thu thập Event Telemetry chi tiết trước thời điểm mua: ",
         "Ghi nhận các sự kiện hành vi (điểm kẹt ải, hết tài nguyên, vào shop, hoạt động bang hội) vì tuổi, giới tính, thiết bị và tổng số giờ chơi hiện không dự đoán được Whale."),
        ("Thử nghiệm gói nâng cấp Minnow → Dolphin ($19.99–$29.99): ",
         "Tập trung kích hoạt lại nhóm Minnow sau ngày 14 bằng ưu đãi nâng cấp có giá trị cao để giảm phụ thuộc 59.3% vào nhóm Whale."),
        ("Siết kiểm soát thanh toán cho nhóm 13–17 tuổi & vá lỗi log: ",
         "Áp dụng hạn mức/xác nhận phụ huynh cho người dùng dưới 18 tuổi; đối soát 136 bản ghi thiếu giao dịch và tách biệt kênh Web-shop khỏi Store."),
        ("Kiểm chứng mọi thay đổi bằng nhóm đối chứng Holdout 10–15%: ",
         "Giữ lại 10–15% người chơi đối chứng ngẫu nhiên (kiểm tra cân bằng mẫu SRM p > 0.01) để đo doanh thu tăng thêm ròng trước khi áp dụng diện rộng."),
    ]
    for lead, body in actions:
        _add_bullet(doc, lead, body)

    doc.save(docx_path)
    return docx_path


if __name__ == "__main__":
    print("Generated:", build_vietnamese_report())
