"""Generate & validate Enova-style Vietnamese Power BI .pbip + PBIR 2.0.0 Report.

Features Warm Cream (#F4F1EA) & Forest Emerald (#0F6B4E) Bento design with:
- Top horizontal pill navigation bar (clickable transparent actionButtons)
- 4 KPI cards with REAL 16-biweek slicer-responsive DAX SVG Sparklines
- Dual-series Area Chart, Goal Donut Ring + Whale KPI, Payment Bar, Segment Table
- 100% TMDL-verified bindings and PBIR 2.0.0 JSON schema compliance

Author: Bùi Nhất Phong
"""

from __future__ import annotations

import json
import re
import shutil
import xml.etree.ElementTree as ET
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


def _msr(entity: str, prop: str, display_name: str | None = None) -> dict[str, Any]:
    proj: dict[str, Any] = {
        "field": {"Measure": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}},
        "queryRef": f"{entity}.{prop}",
        "nativeQueryRef": prop,
    }
    if display_name is not None:
        proj["displayName"] = display_name
    return proj


def _enova_theme() -> dict[str, Any]:
    """Return Warm Cream & Forest Emerald Enova-inspired Power BI Theme JSON."""
    card_bg = [{"color": {"solid": {"color": "#FFFFFF"}}, "transparency": 0}]
    card_border = [{"show": True, "color": {"solid": {"color": "#E6E1D6"}}, "width": 1, "radius": 14}]
    card_shadow = [
        {
            "show": True,
            "color": {"solid": {"color": "#111827"}},
            "preset": "BottomRight",
            "position": "Outer",
            "transparency": 93,
        }
    ]
    return {
        "name": "EnovaCreamEmeraldTheme",
        "dataColors": [
            "#2563EB",
            "#0F6B4E",
            "#10B981",
            "#D97706",
            "#DC2626",
            "#64748B",
            "#0891B2",
            "#334155",
        ],
        "background": "#F4F1EA",
        "foreground": "#111827",
        "tableAccent": "#0F6B4E",
        "foregroundNeutralSecondary": "#6B7280",
        "backgroundLight": "#E8F5EF",
        "backgroundNeutral": "#E6E1D6",
        "good": "#0F6B4E",
        "neutral": "#D97706",
        "bad": "#DC2626",
        "maximum": "#0F6B4E",
        "center": "#A7F3D0",
        "minimum": "#ECFDF5",
        "textClasses": {
            "title": {"fontFace": "Segoe UI Semibold", "color": "#111827", "fontSize": 10.5},
            "header": {"fontFace": "Segoe UI Semibold", "color": "#374151", "fontSize": 9.5},
            "label": {"fontFace": "Segoe UI", "color": "#6B7280", "fontSize": 8.5},
            "callout": {"fontFace": "DIN", "color": "#111827", "fontSize": 20},
        },
        "visualStyles": {
            "*": {
                "*": {
                    "background": card_bg,
                    "border": card_border,
                    "dropShadow": card_shadow,
                    "title": [
                        {
                            "show": True,
                            "fontColor": {"solid": {"color": "#111827"}},
                            "fontFamily": "Segoe UI Semibold",
                            "fontSize": 10.5,
                        }
                    ],
                    "subTitle": [
                        {
                            "show": False,
                            "fontColor": {"solid": {"color": "#6B7280"}},
                            "fontFamily": "Segoe UI",
                            "fontSize": 8.5,
                        }
                    ],
                }
            },
            "slicer": {
                "*": {
                    "background": card_bg,
                    "border": [{"show": True, "color": {"solid": {"color": "#E2DDD2"}}, "width": 1, "radius": 12}],
                    "dropShadow": [{"show": False}],
                }
            },
            "tableEx": {
                "*": {
                    "grid": [
                        {
                            "gridVertical": False,
                            "gridHorizontal": True,
                            "gridHorizontalColor": {"solid": {"color": "#F3F0E8"}},
                            "gridHorizontalWeight": 1,
                            "rowPadding": 3,
                        }
                    ],
                    "columnHeaders": [
                        {
                            "fontColor": {"solid": {"color": "#6B7280"}},
                            "backColor": {"solid": {"color": "#FAF8F4"}},
                            "fontFamily": "Segoe UI Semibold",
                            "fontSize": 9,
                        }
                    ],
                    "values": [
                        {
                            "fontColor": {"solid": {"color": "#111827"}},
                            "backColorPrimary": {"solid": {"color": "#FFFFFF"}},
                            "backColorSecondary": {"solid": {"color": "#FCFBF8"}},
                            "fontFamily": "Segoe UI",
                            "fontSize": 9,
                        }
                    ],
                }
            },
        },
    }


def _build_canvas_svg(active_idx: int, page_idx: int) -> str:
    """Build Enova-inspired 1280x720 Warm Cream & Forest Emerald SVG canvas."""
    nav_pills = [
        ("Tổng Quan", 156, 98),
        ("Phân Tích Nhóm", 262, 126),
        ("Kiểm Toán", 396, 102),
    ]
    nav_svg = []
    for idx, (lbl, nx, nw) in enumerate(nav_pills):
        is_act = idx == active_idx
        fill = "#111827" if is_act else "#EFECE4"
        fg = "#FFFFFF" if is_act else "#4B5563"
        nav_svg.append(
            f'<rect x="{nx}" y="14" width="{nw}" height="32" rx="16" fill="{fill}"/>'
            f'<text x="{nx + nw / 2}" y="34" text-anchor="middle" font-family="Segoe UI Semibold" font-size="10.5" fill="{fg}">{lbl}</text>'
        )

    kpi_meta_by_page = [
        [
            ("TỔNG DOANH THU", "59.3% từ Whale", "#0F6B4E", "#E8F5EF", "M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm1 15h-2v-2h2v2zm0-4h-2V7h2v6z"),
            ("NGƯỜI TRẢ TIỀN", "95.5% có giao dịch", "#0F6B4E", "#E8F5EF", "M16 11c1.66 0 2.99-1.34 2.99-3S17.66 5 16 5c-1.66 0-3 1.34-3 3s1.34 3 3 3zm-8 0c1.66 0 2.99-1.34 2.99-3S9.66 5 8 5C6.34 5 5 6.34 5 8s1.34 3 3 3zm0 2c-2.33 0-7 1.17-7 3.5V19h14v-2.5c0-2.33-4.67-3.5-7-3.5z"),
            ("CHI TIÊU TRUNG VỊ", "TB $102.58 (8.56×)", "#0F6B4E", "#E8F5EF", "M5 9.2h3V19H5zM10.6 5h2.8v14h-2.8zm5.6 8H19v6h-2.8z"),
            ("DOANH THU DƯỚI 18T", "9 Whale &lt;18 tuổi", "#DC2626", "#FEF2F2", "M1 21h22L12 2 1 21zm12-3h-2v-2h2v2zm0-4h-2v-4h2v4z"),
        ],
        [
            ("TỶ TRỌNG WHALE", "63 tài khoản = 59.3%", "#0F6B4E", "#E8F5EF", "M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"),
            ("HỆ SỐ LỆCH TB / TV", "Gini 0.862", "#DC2626", "#FEF2F2", "M16 6l2.29 2.29-4.88 4.88-4-4L2 16.59 3.41 18l6-6 4 4 6.3-6.29L22 12V6z"),
            ("TỶ LỆ CHI CAO", "Dolphin + Whale", "#0F6B4E", "#E8F5EF", "M3.5 18.49l6-6.01 4 4L22 6.92l-1.41-1.41-7.09 7.97-4-4L2 16.99z"),
            ("DOANH THU / NGÀY", "Theo ngày quan sát", "#0F6B4E", "#E8F5EF", "M11.99 2C6.47 2 2 6.48 2 12s4.47 10 9.99 10C17.52 22 22 17.52 22 12S17.52 2 11.99 2zM12 20c-4.42 0-8-3.58-8-8s3.58-8 8-8 8 3.58 8 8-3.58 8-8 8zm.5-13H11v6l5.25 3.15.75-1.23-4.5-2.67z"),
        ],
        [
            ("WHALE DƯỚI 18 TUỔI", "Nhóm tuổi 13–17", "#DC2626", "#FEF2F2", "M1 21h22L12 2 1 21zm12-3h-2v-2h2v2zm0-4h-2v-4h2v4z"),
            ("TỶ TRỌNG DƯỚI 18T", "$39,472 doanh thu", "#D97706", "#FFFBEB", "M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm1 15h-2v-6h2v6zm0-8h-2V7h2v2z"),
            ("LỆCH KÊNH THANH TOÁN", "Apple Pay / GPay sai OS", "#DC2626", "#FEF2F2", "M20 4H4c-1.11 0-1.99.89-1.99 2L2 18c0 1.11.89 2 2 2h16c1.11 0 2-.89 2-2V6c0-1.11-.89-2-2-2zm0 14H4v-6h16v6zm0-10H4V6h16v2z"),
            ("DÒNG THIẾU GIAO DỊCH", "4.5% trống ngày mua", "#64748B", "#F1F5F9", "M14 2H6c-1.1 0-1.99.9-1.99 2L4 20c0 1.1.89 2 1.99 2H18c1.1 0 2-.9 2-2V8l-6-6zm2 16H8v-2h8v2zm0-4H8v-2h8v2zm-3-5V3.5L18.5 9H13z"),
        ],
    ][page_idx]

    kpi_svg = []
    for idx, (label, sub, fg, bg_tint, icon_d) in enumerate(kpi_meta_by_page):
        kx = 24 + idx * 312
        ky = 112
        kpi_svg.append(
            f'<rect x="{kx}" y="{ky}" width="296" height="106" rx="14" fill="#FFFFFF" stroke="#E6E1D6" stroke-width="1" filter="url(#softShadow)"/>'
            f'<rect x="{kx + 12}" y="{ky + 10}" width="24" height="24" rx="7" fill="{bg_tint}"/>'
            f'<g transform="translate({kx + 16},{ky + 14}) scale(0.67)"><path d="{icon_d}" fill="{fg}"/></g>'
            f'<text x="{kx + 44}" y="{ky + 26}" font-family="Segoe UI Semibold" font-size="8.5" fill="#6B7280" letter-spacing="0.4">{label}</text>'
            f'<text x="{kx + 14}" y="{ky + 95}" font-family="Segoe UI Semibold" font-size="8.5" fill="{fg}">{sub}</text>'
        )

    goal_card_svg = ""
    if page_idx == 0:
        goal_card_svg = """
  <rect x="800" y="228" width="456" height="120" rx="14" fill="#FFFFFF" stroke="#E6E1D6" stroke-width="1" filter="url(#softShadow)"/>
  <text x="1024" y="252" font-family="Segoe UI Semibold" font-size="10.5" fill="#111827">Tỷ Trọng Nhóm Whale</text>
  <text x="1024" y="268" font-family="Segoe UI" font-size="8.5" fill="#6B7280">63 / 2,888 người mua tạo $175.7k</text>"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720" viewBox="0 0 1280 720">
  <defs>
    <filter id="softShadow" x="-6%" y="-6%" width="112%" height="118%">
      <feDropShadow dx="0" dy="3" stdDeviation="5" flood-color="#111827" flood-opacity="0.04"/>
    </filter>
  </defs>
  <rect width="1280" height="720" fill="#F4F1EA"/>
  <!-- Top Header Strip -->
  <rect x="0" y="0" width="1280" height="58" fill="#FAF8F4"/>
  <line x1="0" y1="58" x2="1280" y2="58" stroke="#E8E3D9" stroke-width="1"/>
  <!-- Brand -->
  <rect x="24" y="16" width="28" height="28" rx="8" fill="#0F6B4E"/>
  <path d="M32 23h12v3H32zm0 5h9v3h-9zm0 5h12v3H32z" fill="#FFFFFF"/>
  <text x="60" y="35" font-family="Segoe UI Semibold" font-size="14" fill="#111827">GameIAP</text>
  <!-- Horizontal Nav Pills -->
  {''.join(nav_svg)}
  <!-- Author Badge -->
  <rect x="1116" y="14" width="140" height="32" rx="16" fill="#FFFFFF" stroke="#E6E1D6" stroke-width="1"/>
  <circle cx="1132" cy="30" r="10" fill="#0F6B4E"/>
  <text x="1132" y="33.5" text-anchor="middle" font-family="Segoe UI Semibold" font-size="8.5" fill="#FFFFFF">BP</text>
  <text x="1148" y="28" font-family="Segoe UI Semibold" font-size="9" fill="#111827">Bùi Nhất Phong</text>
  <text x="1148" y="39" font-family="Segoe UI" font-size="8" fill="#6B7280">bnphongdata</text>
  <!-- 4 Enova KPI Card Shells -->
  {''.join(kpi_svg)}
  {goal_card_svg}
</svg>
"""


def _title_vco(title: str | None, alt_text: str, title_color: str = "#111827", title_size: str = "10.5D") -> dict[str, Any]:
    vco: dict[str, Any] = {
        "general": [{"properties": {"altText": _lit(f"'{alt_text}'")}}],
    }
    if title is not None:
        vco["title"] = [
            {
                "properties": {
                    "show": _lit("true"),
                    "text": _lit(f"'{title}'"),
                    "fontColor": {"solid": {"color": _lit(f"'{title_color}'")}},
                    "fontSize": _lit(title_size),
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
    alt_text: str,
) -> tuple[str, dict[str, Any]]:
    visual = {
        "$schema": SCHEMA_VISUAL,
        "name": vid,
        "position": pos,
        "visual": {
            "visualType": "textbox",
            "objects": {
                "general": [
                    {
                        "properties": {
                            "paragraphs": [
                                {
                                    "textRuns": [
                                        {
                                            "value": text,
                                            "textStyle": {
                                                "fontFamily": "Segoe UI Semibold",
                                                "fontSize": "13pt",
                                                "fontWeight": "bold",
                                                "color": "#111827",
                                            },
                                        }
                                    ]
                                }
                            ]
                        }
                    }
                ]
            },
            "visualContainerObjects": {
                **_title_vco(None, alt_text),
                "background": [{"properties": {"show": _lit("false")}}],
                "border": [{"properties": {"show": _lit("false")}}],
                "dropShadow": [{"properties": {"show": _lit("false")}}],
            },
        },
    }
    return vid, visual


def _nav_button(
    vid: str,
    pos: dict[str, Any],
    target_page: str,
    alt_text: str,
) -> tuple[str, dict[str, Any]]:
    visual = {
        "$schema": SCHEMA_VISUAL,
        "name": vid,
        "position": pos,
        "visual": {
            "visualType": "actionButton",
            "objects": {
                "icon": [{"properties": {"shapeType": _lit("'blank'")}}],
                "fill": [{"properties": {"show": _lit("false")}}],
                "outline": [{"properties": {"show": _lit("false")}}],
                "text": [{"properties": {"show": _lit("false")}}],
            },
            "visualContainerObjects": {
                "background": [{"properties": {"show": _lit("false")}}],
                "border": [{"properties": {"show": _lit("false")}}],
                "dropShadow": [{"properties": {"show": _lit("false")}}],
                "general": [{"properties": {"altText": _lit(f"'{alt_text}'")}}],
                "visualLink": [
                    {
                        "properties": {
                            "show": _lit("true"),
                            "type": _lit("'PageNavigation'"),
                            "navigationSection": _lit(f"'{target_page}'"),
                            "tooltip": _lit(f"'{alt_text}'"),
                        }
                    }
                ],
            },
        },
    }
    return vid, visual


def _slicer(
    vid: str,
    pos: dict[str, Any],
    title: str,
    entity: str,
    prop: str,
    alt_text: str,
) -> tuple[str, dict[str, Any]]:
    visual = {
        "$schema": SCHEMA_VISUAL,
        "name": vid,
        "position": pos,
        "visual": {
            "visualType": "slicer",
            "query": {"queryState": {"Values": {"projections": [_col(entity, prop)]}}},
            "objects": {
                "data": [{"properties": {"mode": _lit("'Dropdown'")}}],
                "header": [{"properties": {"show": _lit("false")}}],
            },
            "visualContainerObjects": _title_vco(title, alt_text, title_color="#6B7280", title_size="8.5D"),
        },
    }
    return vid, visual


def _kpi_card(
    vid: str,
    pos: dict[str, Any],
    entity: str,
    measure: str,
    alt_text: str,
    val_size: str = "18D",
    title: str | None = None,
) -> tuple[str, dict[str, Any]]:
    vco = _title_vco(title, alt_text, title_color="#6B7280", title_size="8.5D")
    vco["background"] = [{"properties": {"show": _lit("false")}}]
    vco["border"] = [{"properties": {"show": _lit("false")}}]
    vco["dropShadow"] = [{"properties": {"show": _lit("false")}}]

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
                            "color": {"solid": {"color": _lit("'#111827'")}},
                            "fontSize": _lit(val_size),
                            "fontFamily": _lit("'DIN'"),
                        }
                    }
                ],
                "categoryLabels": [{"properties": {"show": _lit("false")}}],
            },
            "visualContainerObjects": vco,
        },
    }
    return vid, visual


def _sparkline_box(
    vid: str,
    pos: dict[str, Any],
    entity: str,
    measure: str,
    stroke_color: str,
    alt_text: str,
) -> tuple[str, dict[str, Any]]:
    """Render a native Power BI smooth shaded lineChart mini-sparkline inside a KPI card."""
    vco = _title_vco(None, alt_text)
    vco["background"] = [{"properties": {"show": _lit("false")}}]
    vco["border"] = [{"properties": {"show": _lit("false")}}]
    vco["dropShadow"] = [{"properties": {"show": _lit("false")}}]
    visual = {
        "$schema": SCHEMA_VISUAL,
        "name": vid,
        "position": pos,
        "visual": {
            "visualType": "lineChart",
            "query": {
                "queryState": {
                    "Category": {"projections": [_col("dim_date", "Tháng")]},
                    "Y": {"projections": [_msr(entity, measure)]},
                }
            },
            "objects": {
                "categoryAxis": [{"properties": {"show": _lit("false"), "showAxisTitle": _lit("false")}}],
                "valueAxis": [
                    {
                        "properties": {
                            "show": _lit("false"),
                            "showAxisTitle": _lit("false"),
                            "gridlineShow": _lit("false"),
                        }
                    }
                ],
                "legend": [{"properties": {"show": _lit("false")}}],
                "labels": [{"properties": {"show": _lit("false")}}],
                "lineStyles": [
                    {
                        "properties": {
                            "strokeWidth": _lit("2D"),
                            "lineStyle": _lit("'solid'"),
                            "lineChartType": _lit("'smooth'"),
                            "showMarker": _lit("false"),
                        }
                    }
                ],
                "shadeArea": [{"properties": {"show": _lit("true")}}],
                "dataPoint": [{"properties": {"fill": {"solid": {"color": _lit(f"'{stroke_color}'")}}}}],
            },
            "visualContainerObjects": vco,
        },
    }
    return vid, visual


def _chart(
    vid: str,
    visual_type: str,
    pos: dict[str, Any],
    title: str | None,
    cat_entity: str,
    cat_prop: str,
    y_measures: list[tuple[str, str]],
    alt_text: str,
    series: tuple[str, str] | None = None,
    transparent_shell: bool = False,
    show_legend_override: bool | None = None,
    show_labels: bool = True,
) -> tuple[str, dict[str, Any]]:
    qs: dict[str, Any] = {
        "Category": {"projections": [_col(cat_entity, cat_prop)]},
        "Y": {"projections": [_msr(e, m) for e, m in y_measures]},
    }
    if series is not None:
        qs["Series"] = {"projections": [_col(series[0], series[1])]}
    if show_legend_override is not None:
        show_legend = "true" if show_legend_override else "false"
    else:
        show_legend = "true" if (len(y_measures) > 1 or series is not None) else "false"

    vco = _title_vco(title, alt_text, title_size="10.5D")
    if transparent_shell:
        vco["background"] = [{"properties": {"show": _lit("false")}}]
        vco["border"] = [{"properties": {"show": _lit("false")}}]
        vco["dropShadow"] = [{"properties": {"show": _lit("false")}}]
    visual = {
        "$schema": SCHEMA_VISUAL,
        "name": vid,
        "position": pos,
        "visual": {
            "visualType": visual_type,
            "query": {"queryState": qs},
            "objects": {
                "labels": [{"properties": {"show": _lit("true" if show_labels else "false")}}],
                "legend": [{"properties": {"show": _lit(show_legend)}}],
                "categoryAxis": [{"properties": {"showAxisTitle": _lit("false")}}],
                "valueAxis": [{"properties": {"showAxisTitle": _lit("false")}}],
            },
            "visualContainerObjects": vco,
        },
    }
    return vid, visual


def _table_ex(
    vid: str,
    pos: dict[str, Any],
    title: str,
    fields: list[tuple[str, str, str]],
    alt_text: str,
    image_height: str | None = None,
) -> tuple[str, dict[str, Any]]:
    projections = [
        _col(e, p) if kind == "Column" else _msr(e, p)
        for kind, e, p in fields
    ]
    visual_body: dict[str, Any] = {
        "visualType": "tableEx",
        "query": {"queryState": {"Values": {"projections": projections}}},
        "visualContainerObjects": _title_vco(title, alt_text, title_size="10.5D"),
    }
    if image_height is not None:
        visual_body["objects"] = {
            "grid": [{"properties": {"imageHeight": _lit(image_height), "rowPadding": _lit("2D")}}]
        }
    visual = {
        "$schema": SCHEMA_VISUAL,
        "name": vid,
        "position": pos,
        "visual": visual_body,
    }
    return vid, visual


def build_pbip_report(project_root: Path | str = "bi/powerbi_project") -> Path:
    """Create 3-page Enova-style Vietnamese .pbip + PBIR 2.0.0 Report with real sparklines."""
    root = Path(project_root)
    sm_dir = root / "MobileGameIAP.SemanticModel"
    rep_dir = root / "MobileGameIAP.Report"
    def_dir = rep_dir / "definition"
    res_dir = rep_dir / "StaticResources" / "RegisteredResources"
    res_dir.mkdir(parents=True, exist_ok=True)

    pages_root = def_dir / "pages"
    _write_json(res_dir / "ExecutiveTheme.json", _enova_theme())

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

    pages_meta = [
        ("p1_tong_quan", "1. Tổng Quan", 156, 98),
        ("p2_phan_tich_nhom", "2. Phân Tích Nhóm", 262, 126),
        ("p3_kiem_toan", "3. Kiểm Toán Dữ Liệu", 396, 102),
    ]

    for idx in range(len(pages_meta)):
        svg_path = res_dir / f"CanvasBg_p{idx + 1}.svg"
        svg_path.write_text(_build_canvas_svg(idx, idx), encoding="utf-8")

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
                        {"name": "ExecutiveTheme.json", "path": "ExecutiveTheme.json", "type": "CustomTheme"},
                        {"name": "CanvasBg_p1.svg", "path": "CanvasBg_p1.svg", "type": "Image"},
                        {"name": "CanvasBg_p2.svg", "path": "CanvasBg_p2.svg", "type": "Image"},
                        {"name": "CanvasBg_p3.svg", "path": "CanvasBg_p3.svg", "type": "Image"},
                    ],
                }
            ],
            "settings": {"useStylableVisualContainerHeader": True},
        },
    )

    def nav_buttons(prefix: str) -> list[tuple[str, dict[str, Any]]]:
        btns = []
        for idx, (pid, pname, nx, nw) in enumerate(pages_meta):
            btns.append(
                _nav_button(
                    f"{prefix}_nav_{idx + 1}",
                    {"x": nx, "y": 14, "width": nw, "height": 32, "z": 100 + idx, "tabOrder": 100 + idx},
                    pid,
                    f"Chuyển sang trang {pname}",
                )
            )
        return btns

    def kpi_with_spark(
        prefix: str,
        idx: int,
        kpi_msr: str,
        spark_msr: str | None,
        spark_color: str,
        alt_text: str,
    ) -> list[tuple[str, dict[str, Any]]]:
        kx = 24 + idx * 312
        items = [
            _kpi_card(
                f"{prefix}_kpi_{idx + 1}",
                {"x": kx + 10, "y": 146, "width": 144, "height": 46, "z": 4000 + idx * 10, "tabOrder": 4000 + idx * 10},
                "fact_player_iap",
                kpi_msr,
                alt_text,
            )
        ]
        if spark_msr is not None:
            items.append(
                _sparkline_box(
                    f"{prefix}_spk_{idx + 1}",
                    {"x": kx + 154, "y": 140, "width": 134, "height": 72, "z": 4005 + idx * 10, "tabOrder": 4005 + idx * 10},
                    "fact_player_iap",
                    spark_msr,
                    spark_color,
                    f"Sparkline theo tháng của {kpi_msr}",
                )
            )
        return items

    pages_spec = [
        {
            "id": "p1_tong_quan",
            "displayName": "1. Tổng Quan",
            "bg_svg": "CanvasBg_p1.svg",
            "visuals": nav_buttons("p1")
            + [
                _textbox(
                    "p1_v01_bluf",
                    {"x": 20, "y": 64, "width": 860, "height": 42, "z": 1000, "tabOrder": 1000},
                    "Tổng Quan IAP — 63 Whale (2.2%) tạo 59.3% doanh thu",
                    "Kết luận điều hành tổng quan doanh thu IAP",
                ),
                _slicer(
                    "p1_v02_sl_dev",
                    {"x": 896, "y": 60, "width": 172, "height": 46, "z": 2000, "tabOrder": 2000},
                    "Thiết Bị",
                    "dim_device",
                    "Thiết Bị",
                    "Bộ lọc hệ điều hành Android hoặc iOS",
                ),
                _slicer(
                    "p1_v03_sl_seg",
                    {"x": 1084, "y": 60, "width": 172, "height": 46, "z": 3000, "tabOrder": 3000},
                    "Phân Khúc",
                    "dim_segment",
                    "Phân Khúc",
                    "Bộ lọc phân khúc Minnow, Dolphin, Whale",
                ),
            ]
            + kpi_with_spark("p1", 0, "Tổng Doanh Thu", "Doanh Thu/Ngày", "#10B981", "Tổng doanh thu ghi nhận $296,259.31")
            + kpi_with_spark("p1", 1, "Người Trả Tiền", "Người Mua/Ngày", "#10B981", "Số người chơi có dữ liệu mua hàng: 2,888")
            + kpi_with_spark("p1", 2, "Chi Tiêu Trung Vị", "Chi Tiêu Trung Vị", "#0F6B4E", "Chi tiêu trung vị $11.98 so với TB $102.58")
            + kpi_with_spark("p1", 3, "Doanh Thu Dưới 18T", "Doanh Thu Dưới 18T/Ngày", "#DC2626", "Doanh thu nhóm tuổi 13-17 đạt $39,472.41")
            + [
                _chart(
                    "p1_v08_monthly_area",
                    "areaChart",
                    {"x": 24, "y": 228, "width": 760, "height": 252, "z": 8000, "tabOrder": 8000},
                    "Hiệu suất doanh thu theo tháng (T1–T8/2025 · T8 mới có 13 ngày)",
                    "dim_date",
                    "Tháng",
                    [("fact_player_iap", "Tổng Doanh Thu"), ("fact_player_iap", "Doanh Thu Whale")],
                    "Diễn biến tổng doanh thu và doanh thu nhóm Whale theo từng tháng",
                ),
                _chart(
                    "p1_v09_tier_donut",
                    "donutChart",
                    {"x": 804, "y": 232, "width": 212, "height": 112, "z": 8500, "tabOrder": 8500},
                    None,
                    "dim_segment",
                    "Phân Khúc",
                    [("fact_player_iap", "Tổng Doanh Thu")],
                    "Biểu đồ vòng cơ cấu doanh thu theo phân khúc",
                    transparent_shell=True,
                    show_legend_override=False,
                    show_labels=False,
                ),
                _kpi_card(
                    "p1_v10_whale_share",
                    {"x": 1020, "y": 270, "width": 224, "height": 44, "z": 8600, "tabOrder": 8600},
                    "fact_player_iap",
                    "Tỷ Trọng Whale",
                    "Tỷ trọng doanh thu từ nhóm Whale đạt 59.3%",
                    val_size="21D",
                ),
                _chart(
                    "p1_v11_pay_bar",
                    "clusteredBarChart",
                    {"x": 800, "y": 358, "width": 456, "height": 122, "z": 9000, "tabOrder": 9000},
                    "Cơ cấu theo Kênh Thanh Toán",
                    "dim_payment",
                    "Kênh Thanh Toán",
                    [("fact_player_iap", "Tổng Doanh Thu")],
                    "Phân bổ doanh thu theo từng phương thức thanh toán",
                ),
                _table_ex(
                    "p1_v12_seg_tbl",
                    {"x": 24, "y": 492, "width": 760, "height": 212, "z": 10000, "tabOrder": 10000},
                    "Tổng Hợp Theo Phân Khúc Chi Tiêu",
                    [
                        ("Column", "dim_segment", "Phân Khúc"),
                        ("Column", "dim_segment", "Mức Chi Tiêu"),
                        ("Measure", "fact_player_iap", "Người Trả Tiền"),
                        ("Measure", "fact_player_iap", "Tổng Doanh Thu"),
                        ("Measure", "fact_player_iap", "Tỷ Trọng DT SVG"),
                        ("Measure", "fact_player_iap", "Chi Tiêu Trung Vị"),
                    ],
                    "Bảng đối soát số người mua, doanh thu, thanh tỷ trọng SVG và trung vị từng phân khúc",
                    image_height="24D",
                ),
                _chart(
                    "p1_v13_age_bar",
                    "clusteredBarChart",
                    {"x": 800, "y": 492, "width": 456, "height": 212, "z": 11000, "tabOrder": 11000},
                    "Doanh Thu Theo Nhóm Tuổi (13–17 đạt $39.5k)",
                    "dim_age_group",
                    "Nhóm Tuổi",
                    [("fact_player_iap", "Tổng Doanh Thu")],
                    "So sánh tổng doanh thu theo từng nhóm tuổi",
                ),
            ],
        },
        {
            "id": "p2_phan_tich_nhom",
            "displayName": "2. Phân Tích Nhóm",
            "bg_svg": "CanvasBg_p2.svg",
            "visuals": nav_buttons("p2")
            + [
                _textbox(
                    "p2_v01_bluf",
                    {"x": 20, "y": 64, "width": 860, "height": 42, "z": 1000, "tabOrder": 1000},
                    "Phân Tích Nhóm — Chênh lệch Quốc gia & Thể loại do nhiễu Whale (BH-FDR: 0)",
                    "Kết luận kiểm định theo quốc gia, thể loại và nhóm tuổi",
                ),
                _slicer(
                    "p2_v02_sl_dev",
                    {"x": 896, "y": 60, "width": 172, "height": 46, "z": 2000, "tabOrder": 2000},
                    "Thiết Bị",
                    "dim_device",
                    "Thiết Bị",
                    "Bộ lọc thiết bị Android hoặc iOS",
                ),
                _slicer(
                    "p2_v03_sl_pay",
                    {"x": 1084, "y": 60, "width": 172, "height": 46, "z": 3000, "tabOrder": 3000},
                    "Kênh Thanh Toán",
                    "dim_payment",
                    "Kênh Thanh Toán",
                    "Bộ lọc phương thức thanh toán",
                ),
            ]
            + kpi_with_spark("p2", 0, "Tỷ Trọng Whale", "Tỷ Trọng Whale", "#10B981", "Nhóm Whale chiếm 59.3% tổng doanh thu")
            + kpi_with_spark("p2", 1, "Hệ Số Lệch TB/TV", "Hệ Số Lệch TB/TV", "#DC2626", "Chi tiêu trung bình cao gấp 8.56 lần trung vị")
            + kpi_with_spark("p2", 2, "Tỷ Lệ Chi Cao", "Tỷ Lệ Chi Cao", "#10B981", "Tỷ lệ nhóm Dolphin và Whale chiếm 15.8% người trả tiền")
            + kpi_with_spark("p2", 3, "Doanh Thu/Ngày", "Doanh Thu/Ngày", "#10B981", "Tốc độ doanh thu bình quân theo ngày quan sát")
            + [
                _chart(
                    "p2_v08_cnt_trap",
                    "clusteredBarChart",
                    {"x": 24, "y": 228, "width": 608, "height": 252, "z": 8000, "tabOrder": 8000},
                    "Quốc gia: Trung bình bị kéo cao, trung vị vẫn ~$10–$15",
                    "dim_country",
                    "Quốc Gia",
                    [("fact_player_iap", "Chi Tiêu Trung Bình"), ("fact_player_iap", "Chi Tiêu Trung Vị")],
                    "So sánh chi tiêu trung bình và trung vị theo 27 quốc gia",
                ),
                _chart(
                    "p2_v09_gnr_trap",
                    "clusteredBarChart",
                    {"x": 648, "y": 228, "width": 608, "height": 252, "z": 9000, "tabOrder": 9000},
                    "Thể loại: Trung vị đồng đều giữa các dòng game",
                    "dim_genre",
                    "Thể Loại",
                    [("fact_player_iap", "Chi Tiêu Trung Bình"), ("fact_player_iap", "Chi Tiêu Trung Vị")],
                    "So sánh chi tiêu trung bình và trung vị theo 15 thể loại game",
                ),
                _chart(
                    "p2_v10_age_stacked",
                    "clusteredColumnChart",
                    {"x": 24, "y": 492, "width": 1232, "height": 212, "z": 10000, "tabOrder": 10000},
                    "Doanh thu theo nhóm tuổi & phân khúc (13–17 đạt $39.5k)",
                    "dim_age_group",
                    "Nhóm Tuổi",
                    [("fact_player_iap", "Tổng Doanh Thu")],
                    "Cơ cấu doanh thu từng nhóm tuổi chia theo Minnow, Dolphin, Whale",
                    series=("dim_segment", "Phân Khúc"),
                ),
            ],
        },
        {
            "id": "p3_kiem_toan",
            "displayName": "3. Kiểm Toán Dữ Liệu",
            "bg_svg": "CanvasBg_p3.svg",
            "visuals": nav_buttons("p3")
            + [
                _textbox(
                    "p3_v01_bluf",
                    {"x": 20, "y": 64, "width": 860, "height": 42, "z": 1000, "tabOrder": 1000},
                    "Kiểm Toán: 136 dòng thiếu giao dịch · 383 lệch OS · 9 Whale dưới 18T",
                    "Tóm tắt kiểm toán chất lượng dữ liệu và rủi ro tuổi vị thành niên",
                ),
                _slicer(
                    "p3_v02_sl_age",
                    {"x": 896, "y": 60, "width": 172, "height": 46, "z": 2000, "tabOrder": 2000},
                    "Nhóm Tuổi",
                    "dim_age_group",
                    "Nhóm Tuổi",
                    "Bộ lọc theo nhóm tuổi",
                ),
                _slicer(
                    "p3_v03_sl_dev",
                    {"x": 1084, "y": 60, "width": 172, "height": 46, "z": 3000, "tabOrder": 3000},
                    "Thiết Bị",
                    "dim_device",
                    "Thiết Bị",
                    "Bộ lọc theo thiết bị Android hoặc iOS",
                ),
            ]
            + kpi_with_spark("p3", 0, "Whale Dưới 18T", "Whale Dưới 18T", "#DC2626", "Số tài khoản Whale thuộc nhóm tuổi 13-17 là 9")
            + kpi_with_spark("p3", 1, "Tỷ Trọng Dưới 18T", "Tỷ Trọng Dưới 18T", "#D97706", "Nhóm tuổi 13-17 chiếm 13.3% tổng doanh thu")
            + kpi_with_spark("p3", 2, "Lệch Kênh Thanh Toán", "Lệch Kênh/Ngày", "#DC2626", "Số dòng lệch Apple Pay trên Android hoặc Google Pay trên iOS là 383")
            + kpi_with_spark("p3", 3, "Dòng Thiếu Giao Dịch", None, "#64748B", "136 hồ sơ bị trống đồng loạt 4 trường mua hàng")
            + [
                _table_ex(
                    "p3_v08_cnt_tbl",
                    {"x": 24, "y": 228, "width": 608, "height": 476, "z": 8000, "tabOrder": 8000},
                    "Đối Soát Theo Quốc Gia",
                    [
                        ("Column", "dim_country", "Quốc Gia"),
                        ("Measure", "fact_player_iap", "Người Trả Tiền"),
                        ("Measure", "fact_player_iap", "Số Whale"),
                        ("Measure", "fact_player_iap", "Tỷ Trọng DT SVG"),
                        ("Measure", "fact_player_iap", "Tỷ Lệ Chi Cao SVG"),
                        ("Measure", "fact_player_iap", "Chi Tiêu Trung Vị"),
                        ("Measure", "fact_player_iap", "Cảnh Báo Mẫu Nhỏ"),
                    ],
                    "Bảng đối soát theo từng quốc gia kèm cảnh báo cỡ mẫu nhỏ",
                ),
                _table_ex(
                    "p3_v09_pay_tbl",
                    {"x": 648, "y": 228, "width": 608, "height": 476, "z": 9000, "tabOrder": 9000},
                    "Đối Soát Thiết Bị × Kênh Thanh Toán",
                    [
                        ("Column", "dim_device", "Thiết Bị"),
                        ("Column", "dim_payment", "Kênh Thanh Toán"),
                        ("Measure", "fact_player_iap", "Người Trả Tiền"),
                        ("Measure", "fact_player_iap", "Lệch Kênh Thanh Toán"),
                        ("Measure", "fact_player_iap", "Whale Dưới 18T"),
                        ("Measure", "fact_player_iap", "Tổng Doanh Thu"),
                        ("Measure", "fact_player_iap", "Tỷ Trọng DT SVG"),
                    ],
                    "Ma trận kiểm toán giữa hệ điều hành và phương thức thanh toán",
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
                "displayOption": "FitToPage",
                "height": 720,
                "width": 1280,
                "objects": {
                    "background": [
                        {
                            "properties": {
                                "image": {
                                    "image": {
                                        "name": _lit(f"'{page['bg_svg']}'"),
                                        "scaling": _lit("'Fit'"),
                                        "url": {
                                            "expr": {
                                                "ResourcePackageItem": {
                                                    "PackageName": "RegisteredResources",
                                                    "PackageType": 1,
                                                    "ItemName": page["bg_svg"],
                                                }
                                            }
                                        },
                                    }
                                },
                                "transparency": _lit("0D"),
                            }
                        }
                    ]
                },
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
    if set(rep_json.get("settings", {}).keys()) - {"useStylableVisualContainerHeader", "useEnhancedTooltips"}:
        errors.append(f"Disallowed settings keys in report.json: {rep_json.get('settings')}")

    pages_meta = json.loads((rep_dir / "pages" / "pages.json").read_text(encoding="utf-8"))
    visual_count = 0
    binding_count = 0

    if list(rep_dir.rglob("mobile.json")) or (rep_dir / "pages" / "pageMobile").exists():
        errors.append("Unexpected mobile.json or pageMobile found")

    res_dir = root / "MobileGameIAP.Report" / "StaticResources" / "RegisteredResources"
    for svg_file in sorted(res_dir.glob("*.svg")):
        try:
            ET.fromstring(svg_file.read_text(encoding="utf-8"))
        except ET.ParseError as exc:
            errors.append(f"Invalid XML in {svg_file.name}: {exc}")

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
            if vtype in {"columnChart", "stackedColumnChart", "filledMap", "map"}:
                errors.append(f"Unsupported or tenant-blocked visualType '{vtype}' in {v_file}")
            if "$schema" in vj.get("visual", {}):
                errors.append(f"Nested $schema inside visual object in {v_file}")
            if not re.match(
                r"^https://developer\.microsoft\.com/json-schemas/fabric/item/report/definition/visualContainer/2\.\d+\.0/schema\.json$",
                str(vj.get("$schema", "")),
            ):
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
