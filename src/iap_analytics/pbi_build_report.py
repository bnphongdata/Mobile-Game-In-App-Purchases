"""Generate & validate Dabang-style Vietnamese Power BI .pbip + PBIR 2.0.0 Report.

Replicates clean SaaS Bento UI: left Indigo sidebar, top header bar,
4 pastel KPI cards, smooth spline curves, rounded columns, map & tables (1280x720).

Author: Bùi Nhất Phong
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from typing import Any

SCHEMA_PBIP = "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json"
SCHEMA_PBISM = "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json"
SCHEMA_PBIR = "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json"
SCHEMA_VERSION = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json"
SCHEMA_REPORT = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/2.0.0/schema.json"
SCHEMA_PAGES = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json"
SCHEMA_PAGE = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.0.0/schema.json"
SCHEMA_VISUAL = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.0.0/schema.json"


def _write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _lit(val: str) -> dict[str, Any]:
    return {"expr": {"Literal": {"Value": val}}}


def _col(entity: str, prop: str) -> dict[str, Any]:
    return {
        "field": {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}},
        "queryRef": f"{entity}.{prop}",
        "nativeQueryRef": prop,
    }


def _msr(entity: str, prop: str) -> dict[str, Any]:
    return {
        "field": {"Measure": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}},
        "queryRef": f"{entity}.{prop}",
        "nativeQueryRef": prop,
    }


def _card_shell(
    title: str | None = None,
    bg_hex: str = "#FFFFFF",
    border_hex: str = "#EDF2F7",
    radius: int = 16,
    show_shadow: bool = True,
) -> dict[str, Any]:
    vco: dict[str, Any] = {
        "background": [
            {
                "properties": {
                    "show": _lit("true"),
                    "color": {"solid": {"color": _lit(f"'{bg_hex}'")}},
                    "transparency": _lit("0D"),
                }
            }
        ],
        "border": [
            {
                "properties": {
                    "show": _lit("true"),
                    "color": {"solid": {"color": _lit(f"'{border_hex}'")}},
                    "radius": _lit(f"{radius}D"),
                }
            }
        ],
    }
    if show_shadow:
        vco["dropShadow"] = [
            {
                "properties": {
                    "show": _lit("true"),
                    "color": {"solid": {"color": _lit("'#94A3B8'")}},
                    "preset": _lit("'BottomRight'"),
                    "position": _lit("'Outer'"),
                    "transparency": _lit("86D"),
                }
            }
        ]
    if title is not None:
        vco["title"] = [
            {
                "properties": {
                    "show": _lit("true"),
                    "text": _lit(f"'{title}'"),
                    "fontColor": {"solid": {"color": _lit("'#151D48'")}},
                    "fontSize": _lit("11D"),
                    "bold": _lit("true"),
                    "fontFamily": _lit("'Segoe UI Semibold'"),
                }
            }
        ]
    else:
        vco["title"] = [{"properties": {"show": _lit("false")}}]
    return vco


def _textbox(
    vid: str,
    pos: dict[str, Any],
    text: str,
    bg_hex: str = "#FFFFFF",
    fg_hex: str = "#151D48",
    font_size: str = "13pt",
    border_hex: str | None = None,
    title: str | None = None,
) -> tuple[str, dict[str, Any]]:
    paragraphs = []
    if text:
        paragraphs.append(
            {
                "textRuns": [
                    {
                        "value": text,
                        "textStyle": {
                            "fontFamily": "Segoe UI Semibold",
                            "fontSize": font_size,
                            "fontWeight": "bold",
                            "color": fg_hex,
                        },
                    }
                ]
            }
        )
    visual = {
        "$schema": SCHEMA_VISUAL,
        "name": vid,
        "position": pos,
        "visual": {
            "visualType": "textbox",
            "objects": {"general": [{"properties": {"paragraphs": paragraphs}}]} if paragraphs else {},
            "visualContainerObjects": _card_shell(
                title=title,
                bg_hex=bg_hex,
                border_hex=border_hex or bg_hex,
                radius=16,
            ),
        },
    }
    return vid, visual


def _slicer(
    vid: str,
    pos: dict[str, Any],
    title: str,
    entity: str,
    prop: str,
    mode: str = "Basic",
) -> tuple[str, dict[str, Any]]:
    visual = {
        "$schema": SCHEMA_VISUAL,
        "name": vid,
        "position": pos,
        "visual": {
            "visualType": "slicer",
            "query": {"queryState": {"Values": {"projections": [_col(entity, prop)]}}},
            "objects": {
                "data": [{"properties": {"mode": _lit(f"'{mode}'")}}],
                "header": [{"properties": {"show": _lit("false")}}],
            },
            "visualContainerObjects": _card_shell(title=title, radius=16),
        },
    }
    return vid, visual


def _pastel_kpi(
    vid: str,
    pos: dict[str, Any],
    title: str,
    entity: str,
    measure: str,
    bg_hex: str,
    val_hex: str,
) -> tuple[str, dict[str, Any]]:
    visual = {
        "$schema": SCHEMA_VISUAL,
        "name": vid,
        "position": pos,
        "visual": {
            "visualType": "card",
            "query": {"queryState": {"Values": {"projections": [_msr(entity, measure)]}}},
            "objects": {
                "labels": [
                    {
                        "properties": {
                            "color": {"solid": {"color": _lit(f"'{val_hex}'")}},
                            "fontSize": _lit("19D"),
                            "fontFamily": _lit("'DIN'"),
                        }
                    }
                ],
                "categoryLabels": [{"properties": {"show": _lit("false")}}],
            },
            "visualContainerObjects": _card_shell(
                title=title,
                bg_hex=bg_hex,
                border_hex=bg_hex,
                radius=14,
                show_shadow=False,
            ),
        },
    }
    return vid, visual


def _chart(
    vid: str,
    visual_type: str,
    pos: dict[str, Any],
    title: str,
    cat_entity: str,
    cat_prop: str,
    y_measures: list[tuple[str, str]],
    series: tuple[str, str] | None = None,
) -> tuple[str, dict[str, Any]]:
    qs: dict[str, Any] = {
        "Category": {"projections": [_col(cat_entity, cat_prop)]},
        "Y": {"projections": [_msr(e, m) for e, m in y_measures]},
    }
    if series is not None:
        qs["Series"] = {"projections": [_col(series[0], series[1])]}
    show_legend = "true" if (len(y_measures) > 1 or series is not None) else "false"
    visual = {
        "$schema": SCHEMA_VISUAL,
        "name": vid,
        "position": pos,
        "visual": {
            "visualType": visual_type,
            "query": {"queryState": qs},
            "objects": {
                "labels": [{"properties": {"show": _lit("false")}}],
                "legend": [{"properties": {"show": _lit(show_legend)}}],
            },
            "visualContainerObjects": _card_shell(title=title, radius=16),
        },
    }
    return vid, visual


def _table_ex(
    vid: str,
    pos: dict[str, Any],
    title: str,
    fields: list[tuple[str, str, str]],
) -> tuple[str, dict[str, Any]]:
    projections = [
        _col(e, p) if kind == "Column" else _msr(e, p)
        for kind, e, p in fields
    ]
    visual = {
        "$schema": SCHEMA_VISUAL,
        "name": vid,
        "position": pos,
        "visual": {
            "visualType": "tableEx",
            "query": {"queryState": {"Values": {"projections": projections}}},
            "visualContainerObjects": _card_shell(title=title, radius=16),
        },
    }
    return vid, visual


def _sidebar(prefix: str, third_slicer: tuple[str, str, str]) -> list[tuple[str, dict[str, Any]]]:
    """Build Dabang-style left sidebar (Brand + Slicers + Indigo summary card)."""
    return [
        _textbox(
            f"{prefix}_sb_brand",
            {"x": 12, "y": 12, "width": 168, "height": 56, "z": 500, "tabOrder": 500},
            "GameIAP",
            bg_hex="#5D5FEF",
            fg_hex="#FFFFFF",
            font_size="15pt",
        ),
        _slicer(
            f"{prefix}_sb_dev",
            {"x": 12, "y": 80, "width": 168, "height": 146, "z": 600, "tabOrder": 600},
            "Thiết Bị",
            "dim_device",
            "Thiết Bị",
            mode="Basic",
        ),
        _slicer(
            f"{prefix}_sb_seg",
            {"x": 12, "y": 238, "width": 168, "height": 146, "z": 700, "tabOrder": 700},
            "Phân Khúc",
            "dim_segment",
            "Phân Khúc",
            mode="Basic",
        ),
        _slicer(
            f"{prefix}_sb_s3",
            {"x": 12, "y": 396, "width": 168, "height": 74, "z": 800, "tabOrder": 800},
            third_slicer[0],
            third_slicer[1],
            third_slicer[2],
            mode="Dropdown",
        ),
        _textbox(
            f"{prefix}_sb_info",
            {"x": 12, "y": 626, "width": 168, "height": 82, "z": 900, "tabOrder": 900},
            "Mobile Game IAP · 3,024 người chơi · Bùi Nhất Phong",
            bg_hex="#5D5FEF",
            fg_hex="#FFFFFF",
            font_size="9.5pt",
        ),
    ]


def build_pbip_report(project_root: Path | str = "bi/powerbi_project") -> Path:
    """Create Dabang-style 3-page Vietnamese .pbip + PBIR 2.0.0 Report."""
    root = Path(project_root)
    sm_dir = root / "MobileGameIAP.SemanticModel"
    rep_dir = root / "MobileGameIAP.Report"
    def_dir = rep_dir / "definition"
    res_dir = rep_dir / "StaticResources" / "RegisteredResources"

    pages_root = def_dir / "pages"
    if pages_root.exists():
        shutil.rmtree(pages_root)

    _write_json(
        root / "MobileGameIAP.pbip",
        {
            "$schema": SCHEMA_PBIP,
            "version": "1.0",
            "artifacts": [{"report": {"path": "MobileGameIAP.Report"}}],
            "settings": {"enableAutoRecovery": True},
        },
    )
    _write_json(
        sm_dir / "definition.pbism",
        {"$schema": SCHEMA_PBISM, "version": "4.2", "settings": {}},
    )
    _write_json(
        rep_dir / "definition.pbir",
        {
            "$schema": SCHEMA_PBIR,
            "version": "4.0",
            "datasetReference": {"byPath": {"path": "../MobileGameIAP.SemanticModel"}},
        },
    )
    _write_json(def_dir / "version.json", {"$schema": SCHEMA_VERSION, "version": "2.0.0"})

    # Dabang SaaS Palette Theme
    theme = {
        "name": "DabangSaaSVietnameseTheme",
        "dataColors": [
            "#5D5FEF",
            "#0095FF",
            "#00E096",
            "#FFCF00",
            "#FA5A7D",
            "#A700FF",
            "#FF8F0D",
            "#737791",
        ],
        "background": "#FAFBFC",
        "foreground": "#151D48",
        "tableAccent": "#5D5FEF",
        "good": "#00E096",
        "neutral": "#FFCF00",
        "bad": "#FA5A7D",
        "textClasses": {
            "title": {"fontFace": "Segoe UI Semibold", "color": "#151D48", "fontSize": 11},
            "header": {"fontFace": "Segoe UI Semibold", "color": "#151D48", "fontSize": 10},
            "label": {"fontFace": "Segoe UI", "color": "#737791", "fontSize": 9},
            "callout": {"fontFace": "DIN", "color": "#151D48", "fontSize": 19},
        },
        "visualStyles": {
            "*": {
                "*": {
                    "background": [{"color": {"solid": {"color": "#FFFFFF"}}, "transparency": 0}],
                    "border": [{"show": True, "color": {"solid": {"color": "#EDF2F7"}}, "radius": 16}],
                    "dropShadow": [
                        {
                            "show": True,
                            "color": {"solid": {"color": "#94A3B8"}},
                            "preset": "BottomRight",
                            "position": "Outer",
                            "transparency": 86,
                        }
                    ],
                }
            }
        },
    }
    _write_json(res_dir / "ExecutiveTheme.json", theme)

    _write_json(
        def_dir / "report.json",
        {
            "$schema": SCHEMA_REPORT,
            "themeCollection": {
                "baseTheme": {
                    "name": "CY24SU10",
                    "reportVersionAtImport": "5.59",
                    "type": "SharedResources",
                },
                "customTheme": {
                    "name": "ExecutiveTheme.json",
                    "reportVersionAtImport": "5.59",
                    "type": "RegisteredResources",
                },
            },
            "resourcePackages": [
                {
                    "name": "RegisteredResources",
                    "type": "RegisteredResources",
                    "items": [
                        {
                            "name": "ExecutiveTheme.json",
                            "path": "ExecutiveTheme.json",
                            "type": "CustomTheme",
                        }
                    ],
                }
            ],
            "settings": {"useStylableVisualContainerHeader": True},
        },
    )

    pages_spec = [
        {
            "id": "p1_tong_quan",
            "displayName": "1. Tổng Quan",
            "width": 1280,
            "height": 720,
            "displayOption": "FitToPage",
            "visuals": _sidebar("p1", ("Tháng", "dim_date", "Tháng"))
            + [
                _textbox(
                    "p1_v01_header",
                    {"x": 192, "y": 12, "width": 1076, "height": 56, "z": 1000, "tabOrder": 1000},
                    "Tổng Quan Doanh Thu In-App Purchase",
                    bg_hex="#FFFFFF",
                    fg_hex="#151D48",
                    font_size="14pt",
                    border_hex="#EDF2F7",
                ),
                # Row 1 Left: White container frame + 4 Pastel KPI Cards
                _textbox(
                    "p1_v02_kpi_shell",
                    {"x": 192, "y": 80, "width": 620, "height": 192, "z": 1500, "tabOrder": 1500},
                    "",
                    bg_hex="#FFFFFF",
                    border_hex="#EDF2F7",
                    title="Tổng Quan Chỉ Số",
                ),
                _pastel_kpi(
                    "p1_v03_kpi_rev",
                    {"x": 204, "y": 124, "width": 142, "height": 134, "z": 2000, "tabOrder": 2000},
                    "Tổng Doanh Thu",
                    "fact_player_iap",
                    "Tổng Doanh Thu",
                    bg_hex="#FFE2E5",
                    val_hex="#BE123C",
                ),
                _pastel_kpi(
                    "p1_v04_kpi_pay",
                    {"x": 356, "y": 124, "width": 142, "height": 134, "z": 2100, "tabOrder": 2100},
                    "Người Trả Tiền",
                    "fact_player_iap",
                    "Người Trả Tiền",
                    bg_hex="#FFF4DE",
                    val_hex="#C2410C",
                ),
                _pastel_kpi(
                    "p1_v05_kpi_med",
                    {"x": 508, "y": 124, "width": 142, "height": 134, "z": 2200, "tabOrder": 2200},
                    "Chi Tiêu Trung Vị",
                    "fact_player_iap",
                    "Chi Tiêu Trung Vị",
                    bg_hex="#DCFCE7",
                    val_hex="#15803D",
                ),
                _pastel_kpi(
                    "p1_v06_kpi_wh",
                    {"x": 660, "y": 124, "width": 142, "height": 134, "z": 2300, "tabOrder": 2300},
                    "Số Whale",
                    "fact_player_iap",
                    "Số Whale",
                    bg_hex="#F3E8FF",
                    val_hex="#7E22CE",
                ),
                # Row 1 Right: Smooth multi-line curves by Tier
                _chart(
                    "p1_v07_splines",
                    "lineChart",
                    {"x": 824, "y": 80, "width": 444, "height": 192, "z": 3000, "tabOrder": 3000},
                    "Doanh Thu Theo Tầng Chi Tiêu",
                    "dim_date",
                    "Tháng",
                    [("fact_player_iap", "Tổng Doanh Thu")],
                    series=("dim_segment", "Phân Khúc"),
                ),
                # Row 2: Device Columns + Daily Run-Rate Area + Payer vs Revenue
                _chart(
                    "p1_v08_dev_cols",
                    "clusteredColumnChart",
                    {"x": 192, "y": 284, "width": 416, "height": 202, "z": 4000, "tabOrder": 4000},
                    "Doanh Thu Theo Thiết Bị",
                    "dim_date",
                    "Tháng",
                    [("fact_player_iap", "Tổng Doanh Thu")],
                    series=("dim_device", "Thiết Bị"),
                ),
                _chart(
                    "p1_v09_runrate",
                    "areaChart",
                    {"x": 620, "y": 284, "width": 328, "height": 202, "z": 5000, "tabOrder": 5000},
                    "Tốc Độ Doanh Thu Ngày",
                    "dim_date",
                    "Tháng",
                    [("fact_player_iap", "Doanh Thu/Ngày")],
                ),
                _chart(
                    "p1_v10_target",
                    "clusteredColumnChart",
                    {"x": 960, "y": 284, "width": 308, "height": 202, "z": 6000, "tabOrder": 6000},
                    "Người Mua vs Doanh Thu",
                    "dim_segment",
                    "Phân Khúc",
                    [("fact_player_iap", "Tỷ Trọng Người Mua"), ("fact_player_iap", "Tỷ Trọng Doanh Thu")],
                ),
                # Row 3: Top Genres Table + Country Filled Map + Age Stacked Columns
                _table_ex(
                    "p1_v11_top_genre",
                    {"x": 192, "y": 498, "width": 416, "height": 210, "z": 7000, "tabOrder": 7000},
                    "Top Thể Loại Game",
                    [
                        ("Column", "dim_genre", "Thể Loại"),
                        ("Measure", "fact_player_iap", "Tổng Doanh Thu"),
                        ("Measure", "fact_player_iap", "Tỷ Trọng Doanh Thu"),
                        ("Measure", "fact_player_iap", "Số Whale"),
                    ],
                ),
                _chart(
                    "p1_v12_country_bar",
                    "clusteredBarChart",
                    {"x": 620, "y": 498, "width": 328, "height": 210, "z": 8000, "tabOrder": 8000},
                    "Phân Bố Theo Quốc Gia",
                    "dim_country",
                    "Quốc Gia",
                    [("fact_player_iap", "Tổng Doanh Thu")],
                ),
                _chart(
                    "p1_v13_age_stacked",
                    "columnChart",
                    {"x": 960, "y": 498, "width": 308, "height": 210, "z": 9000, "tabOrder": 9000},
                    "Doanh Thu Nhóm Tuổi",
                    "dim_age_group",
                    "Nhóm Tuổi",
                    [("fact_player_iap", "Tổng Doanh Thu")],
                    series=("dim_segment", "Phân Khúc"),
                ),
            ],
        },
        {
            "id": "p2_phan_tich_nhom",
            "displayName": "2. Phân Tích Nhóm",
            "width": 1280,
            "height": 720,
            "displayOption": "FitToPage",
            "visuals": _sidebar("p2", ("Nhóm Thanh Toán", "dim_payment", "Nhóm Thanh Toán"))
            + [
                _textbox(
                    "p2_v01_header",
                    {"x": 192, "y": 12, "width": 1076, "height": 56, "z": 1000, "tabOrder": 1000},
                    "Phân Tích Quốc Gia, Thể Loại & Kênh Thanh Toán",
                    bg_hex="#FFFFFF",
                    fg_hex="#151D48",
                    font_size="14pt",
                    border_hex="#EDF2F7",
                ),
                _pastel_kpi(
                    "p2_v02_kpi_wr",
                    {"x": 192, "y": 80, "width": 258, "height": 100, "z": 2000, "tabOrder": 2000},
                    "Tỷ Trọng Whale",
                    "fact_player_iap",
                    "Tỷ Trọng Whale",
                    bg_hex="#FFE2E5",
                    val_hex="#BE123C",
                ),
                _pastel_kpi(
                    "p2_v03_kpi_skew",
                    {"x": 464, "y": 80, "width": 258, "height": 100, "z": 2100, "tabOrder": 2100},
                    "Hệ Số Lệch TB / TV",
                    "fact_player_iap",
                    "Hệ Số Lệch TB/TV",
                    bg_hex="#FFF4DE",
                    val_hex="#C2410C",
                ),
                _pastel_kpi(
                    "p2_v04_kpi_hs",
                    {"x": 736, "y": 80, "width": 258, "height": 100, "z": 2200, "tabOrder": 2200},
                    "Tỷ Lệ Chi Cao",
                    "fact_player_iap",
                    "Tỷ Lệ Chi Cao",
                    bg_hex="#DCFCE7",
                    val_hex="#15803D",
                ),
                _pastel_kpi(
                    "p2_v05_kpi_drr",
                    {"x": 1008, "y": 80, "width": 260, "height": 100, "z": 2300, "tabOrder": 2300},
                    "Doanh Thu / Ngày",
                    "fact_player_iap",
                    "Doanh Thu/Ngày",
                    bg_hex="#F3E8FF",
                    val_hex="#7E22CE",
                ),
                _chart(
                    "p2_v06_cnt_trap",
                    "clusteredBarChart",
                    {"x": 192, "y": 194, "width": 530, "height": 250, "z": 3000, "tabOrder": 3000},
                    "Quốc gia: Trung bình vs. Trung vị",
                    "dim_country",
                    "Quốc Gia",
                    [("fact_player_iap", "Chi Tiêu Trung Bình"), ("fact_player_iap", "Chi Tiêu Trung Vị")],
                ),
                _chart(
                    "p2_v07_gnr_trap",
                    "clusteredBarChart",
                    {"x": 738, "y": 194, "width": 530, "height": 250, "z": 4000, "tabOrder": 4000},
                    "Thể loại: Trung bình vs. Trung vị",
                    "dim_genre",
                    "Thể Loại",
                    [("fact_player_iap", "Chi Tiêu Trung Bình"), ("fact_player_iap", "Chi Tiêu Trung Vị")],
                ),
                _chart(
                    "p2_v08_pay_rev",
                    "clusteredBarChart",
                    {"x": 192, "y": 458, "width": 530, "height": 250, "z": 5000, "tabOrder": 5000},
                    "Doanh thu theo Kênh thanh toán",
                    "dim_payment",
                    "Kênh Thanh Toán",
                    [("fact_player_iap", "Tổng Doanh Thu")],
                ),
                _table_ex(
                    "p2_v09_seg_tbl",
                    {"x": 738, "y": 458, "width": 530, "height": 250, "z": 6000, "tabOrder": 6000},
                    "Tổng hợp theo phân khúc",
                    [
                        ("Column", "dim_segment", "Phân Khúc"),
                        ("Column", "dim_segment", "Mức Chi Tiêu"),
                        ("Measure", "fact_player_iap", "Người Trả Tiền"),
                        ("Measure", "fact_player_iap", "Tổng Doanh Thu"),
                        ("Measure", "fact_player_iap", "Tỷ Trọng Doanh Thu"),
                        ("Measure", "fact_player_iap", "Chi Tiêu Trung Vị"),
                    ],
                ),
            ],
        },
        {
            "id": "p3_kiem_toan",
            "displayName": "3. Kiểm Toán Dữ Liệu",
            "width": 1280,
            "height": 720,
            "displayOption": "FitToPage",
            "visuals": _sidebar("p3", ("Nhóm Tuổi", "dim_age_group", "Nhóm Tuổi"))
            + [
                _textbox(
                    "p3_v01_header",
                    {"x": 192, "y": 12, "width": 1076, "height": 56, "z": 1000, "tabOrder": 1000},
                    "Kiểm Toán Dữ Liệu & Tuân Thủ Dưới 18 Tuổi",
                    bg_hex="#FFFFFF",
                    fg_hex="#151D48",
                    font_size="14pt",
                    border_hex="#EDF2F7",
                ),
                _pastel_kpi(
                    "p3_v02_kpi_mw",
                    {"x": 192, "y": 80, "width": 258, "height": 100, "z": 2000, "tabOrder": 2000},
                    "Whale Dưới 18 Tuổi",
                    "fact_player_iap",
                    "Whale Dưới 18T",
                    bg_hex="#FFE2E5",
                    val_hex="#BE123C",
                ),
                _pastel_kpi(
                    "p3_v03_kpi_msh",
                    {"x": 464, "y": 80, "width": 258, "height": 100, "z": 2100, "tabOrder": 2100},
                    "Tỷ Trọng Dưới 18 Tuổi",
                    "fact_player_iap",
                    "Tỷ Trọng Dưới 18T",
                    bg_hex="#FFF4DE",
                    val_hex="#C2410C",
                ),
                _pastel_kpi(
                    "p3_v04_kpi_mis",
                    {"x": 736, "y": 80, "width": 258, "height": 100, "z": 2200, "tabOrder": 2200},
                    "Lệch Kênh Thanh Toán",
                    "fact_player_iap",
                    "Lệch Kênh Thanh Toán",
                    bg_hex="#DCFCE7",
                    val_hex="#15803D",
                ),
                _pastel_kpi(
                    "p3_v05_kpi_null",
                    {"x": 1008, "y": 80, "width": 260, "height": 100, "z": 2300, "tabOrder": 2300},
                    "Dòng Thiếu Giao Dịch",
                    "fact_player_iap",
                    "Dòng Thiếu Giao Dịch",
                    bg_hex="#F3E8FF",
                    val_hex="#7E22CE",
                ),
                _table_ex(
                    "p3_v06_cnt_tbl",
                    {"x": 192, "y": 194, "width": 530, "height": 514, "z": 3000, "tabOrder": 3000},
                    "Đối soát theo Quốc gia",
                    [
                        ("Column", "dim_country", "Quốc Gia"),
                        ("Measure", "fact_player_iap", "Người Trả Tiền"),
                        ("Measure", "fact_player_iap", "Số Whale"),
                        ("Measure", "fact_player_iap", "Tổng Doanh Thu"),
                        ("Measure", "fact_player_iap", "Chi Tiêu Trung Vị"),
                        ("Measure", "fact_player_iap", "Cảnh Báo Mẫu Nhỏ"),
                    ],
                ),
                _table_ex(
                    "p3_v07_pay_tbl",
                    {"x": 738, "y": 194, "width": 530, "height": 514, "z": 4000, "tabOrder": 4000},
                    "Đối soát Thiết bị × Kênh thanh toán",
                    [
                        ("Column", "dim_device", "Thiết Bị"),
                        ("Column", "dim_payment", "Kênh Thanh Toán"),
                        ("Measure", "fact_player_iap", "Người Trả Tiền"),
                        ("Measure", "fact_player_iap", "Lệch Kênh Thanh Toán"),
                        ("Measure", "fact_player_iap", "Whale Dưới 18T"),
                        ("Measure", "fact_player_iap", "Tổng Doanh Thu"),
                    ],
                ),
            ],
        },
    ]

    page_order = [p["id"] for p in pages_spec]
    _write_json(
        pages_root / "pages.json",
        {"$schema": SCHEMA_PAGES, "pageOrder": page_order, "activePageName": page_order[0]},
    )

    for page in pages_spec:
        p_dir = pages_root / page["id"]
        _write_json(
            p_dir / "page.json",
            {
                "$schema": SCHEMA_PAGE,
                "name": page["id"],
                "displayName": page["displayName"],
                "displayOption": page["displayOption"],
                "height": page["height"],
                "width": page["width"],
            },
        )
        for vid, visual in page["visuals"]:
            v_dir = p_dir / "visuals" / vid
            _write_json(v_dir / "visual.json", visual)

    return root / "MobileGameIAP.pbip"


def validate_pbip_and_tmdl(project_root: Path | str = "bi/powerbi_project") -> dict[str, Any]:
    """Validate PBIR JSON structure, bounds, and 100% TMDL bindings."""
    root = Path(project_root)
    tmdl_dir = root / "MobileGameIAP.SemanticModel" / "definition" / "tables"
    rep_dir = root / "MobileGameIAP.Report" / "definition"

    tmdl_entities: dict[str, dict[str, set[str]]] = {}
    for tmdl_file in tmdl_dir.glob("*.tmdl"):
        table_name = tmdl_file.stem
        cols: set[str] = set()
        msrs: set[str] = set()
        for line in tmdl_file.read_text(encoding="utf-8").splitlines():
            m_col = re.match(r"^\tcolumn\s+'?([^'\r\n=]+?)'?\s*$", line)
            if m_col:
                cols.add(m_col.group(1).strip())
            m_msr = re.match(r"^\tmeasure\s+'?([^'\r\n=]+?)'?\s*=", line)
            if m_msr:
                msrs.add(m_msr.group(1).strip())
        tmdl_entities[table_name] = {"Column": cols, "Measure": msrs}

    errors: list[str] = []
    pbip = json.loads((root / "MobileGameIAP.pbip").read_text(encoding="utf-8"))
    if pbip.get("$schema") != SCHEMA_PBIP:
        errors.append("Invalid MobileGameIAP.pbip $schema")

    rep_json = json.loads((rep_dir / "report.json").read_text(encoding="utf-8"))
    if set(rep_json.get("settings", {}).keys()) - {"useStylableVisualContainerHeader"}:
        errors.append(f"Disallowed settings keys in report.json: {rep_json.get('settings')}")

    pages_meta = json.loads((rep_dir / "pages" / "pages.json").read_text(encoding="utf-8"))
    visual_count = 0
    binding_count = 0

    if list(rep_dir.rglob("mobile.json")) or (rep_dir / "pages" / "pageMobile").exists():
        errors.append("Unexpected mobile.json or pageMobile found")

    for pid in pages_meta["pageOrder"]:
        p_dir = rep_dir / "pages" / pid
        p_json = json.loads((p_dir / "page.json").read_text(encoding="utf-8"))
        pw, ph = p_json["width"], p_json["height"]

        for v_dir in sorted((p_dir / "visuals").iterdir()):
            if not v_dir.is_dir():
                continue
            v_file = v_dir / "visual.json"
            if not v_file.exists():
                errors.append(f"Missing visual.json in {v_dir}")
                continue
            visual_count += 1

            vj = json.loads(v_file.read_text(encoding="utf-8"))
            vtype = vj.get("visual", {}).get("visualType")
            if vtype in {"stackedColumnChart", "filledMap", "map"}:
                errors.append(f"Unsupported or tenant-blocked visualType '{vtype}' in {v_file}")
            if "$schema" in vj.get("visual", {}):
                errors.append(f"Nested $schema inside visual object in {v_file}")
            if vj.get("$schema") != SCHEMA_VISUAL:
                errors.append(f"Wrong visual $schema in {v_file}")

            vp = vj["position"]
            if vp["x"] < 0 or vp["y"] < 0 or vp["x"] + vp["width"] > pw or vp["y"] + vp["height"] > ph:
                errors.append(f"Visual {v_dir.name} exceeds page {pid} bounds ({pw}x{ph})")

            qs = vj["visual"].get("query", {}).get("queryState", {})
            for _bucket, b_obj in qs.items():
                for proj in b_obj.get("projections", []):
                    fld = proj["field"]
                    if "Column" in fld:
                        kind, ref = "Column", fld["Column"]
                    elif "Measure" in fld:
                        kind, ref = "Measure", fld["Measure"]
                    else:
                        errors.append(f"Unknown projection field in {v_file}: {fld}")
                        continue
                    ent = ref["Expression"]["SourceRef"]["Entity"]
                    prop = ref["Property"]
                    binding_count += 1
                    if ent not in tmdl_entities or prop not in tmdl_entities[ent][kind]:
                        errors.append(f"Missing TMDL {kind}: {ent}[{prop}] referenced in {v_file}")

    if errors:
        raise AssertionError("PBIP/PBIR Validation Failed:\n" + "\n".join(errors))

    return {
        "status": "PASS",
        "pages": len(pages_meta["pageOrder"]),
        "visuals_validated": visual_count,
        "tmdl_bindings_verified": binding_count,
        "errors": 0,
    }


if __name__ == "__main__":
    pbip = build_pbip_report()
    summary = validate_pbip_and_tmdl()
    print("Built:", pbip)
    print("Validation:", json.dumps(summary, indent=2))
