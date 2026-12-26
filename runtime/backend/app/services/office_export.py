"""Excel / PPT export built from the same figures as /finance."""
from __future__ import annotations

import io
import zipfile
from xml.sax.saxutils import escape

from app.services.bottom_line import find_violations

AIGC_LABEL = "AI 辅助生成，仅供前期测算参考"
DISCLAIMER = "本文件只汇总财务测算接口的数字和假设，不构成投资建议，也不承诺回报。"
MONTHS = ["1月", "2月", "3月", "4月", "5月", "6月", "7月", "8月", "9月", "10月", "11月", "12月"]


def _xml(text: object) -> str:
    return escape(str(text), {"'": "&apos;", '"': "&quot;"})


def _col(index: int) -> str:
    name = ""
    n = index
    while True:
        name = chr(65 + (n % 26)) + name
        n = n // 26 - 1
        if n < 0:
            break
    return name


def _cell(ref: str, value) -> str:
    if isinstance(value, dict) and "formula" in value:
        cached = value.get("value")
        cached_xml = "" if cached is None else f"<v>{cached}</v>"
        return f'<c r="{ref}"><f>{_xml(value["formula"])}</f>{cached_xml}</c>'
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return f'<c r="{ref}"><v>{value}</v></c>'
    return f'<c r="{ref}" t="inlineStr"><is><t>{_xml(value if value is not None else "")}</t></is></c>'


def workbook_bytes(sheets: list[dict]) -> bytes:
    content_overrides = [
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
    ]
    workbook_sheets = []
    workbook_rels = []
    files: dict[str, str] = {}
    for index, sheet in enumerate(sheets, start=1):
        rows_xml = []
        for row_index, row in enumerate(sheet["rows"], start=1):
            cells = "".join(_cell(f"{_col(col)}{row_index}", value) for col, value in enumerate(row))
            rows_xml.append(f'<row r="{row_index}">{cells}</row>')
        files[f"xl/worksheets/sheet{index}.xml"] = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            f'<sheetData>{"".join(rows_xml)}</sheetData></worksheet>'
        )
        content_overrides.append(
            f'<Override PartName="/xl/worksheets/sheet{index}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        )
        workbook_sheets.append(f'<sheet name="{_xml(sheet["name"])}" sheetId="{index}" r:id="rId{index}"/>')
        workbook_rels.append(
            f'<Relationship Id="rId{index}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{index}.xml"/>'
        )
    files["[Content_Types].xml"] = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        + "".join(content_overrides)
        + "</Types>"
    )
    files["_rels/.rels"] = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        "</Relationships>"
    )
    files["xl/workbook.xml"] = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<sheets>{"".join(workbook_sheets)}</sheets></workbook>'
    )
    files["xl/_rels/workbook.xml.rels"] = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        + "".join(workbook_rels)
        + "</Relationships>"
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    return buffer.getvalue()


def _slide_xml(title: str, lines: list[str]) -> str:
    paragraphs = [title, *lines]
    text = "".join(
        f'<a:p><a:r><a:rPr lang="zh-CN" dirty="0"/><a:t>{_xml(line)}</a:t></a:r></a:p>'
        for line in paragraphs
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
        "<p:cSld><p:spTree>"
        '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>'
        '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Title"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
        f"<p:spPr/><p:txBody><a:bodyPr/><a:lstStyle/>{text}</p:txBody></p:sp>"
        "</p:spTree></p:cSld></p:sld>"
    )


def slides_bytes(slides: list[dict]) -> bytes:
    files: dict[str, str] = {}
    overrides = [
        '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>'
    ]
    sld_ids = []
    rels = []
    for index, slide in enumerate(slides, start=1):
        files[f"ppt/slides/slide{index}.xml"] = _slide_xml(slide["title"], slide["lines"])
        overrides.append(
            f'<Override PartName="/ppt/slides/slide{index}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
        )
        sld_ids.append(f'<p:sldId id="{255 + index}" r:id="rId{index}"/>')
        rels.append(
            f'<Relationship Id="rId{index}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide{index}.xml"/>'
        )
    files["[Content_Types].xml"] = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        + "".join(overrides)
        + "</Types>"
    )
    files["_rels/.rels"] = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/>'
        "</Relationships>"
    )
    files["ppt/presentation.xml"] = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<p:presentation xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<p:sldIdLst>{"".join(sld_ids)}</p:sldIdLst></p:presentation>'
    )
    files["ppt/_rels/presentation.xml.rels"] = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        + "".join(rels)
        + "</Relationships>"
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    return buffer.getvalue()


def _assert_clean(text: str) -> None:
    hits = find_violations(text, market="cn")
    if hits:
        raise ValueError("导出内容未通过合规校验")


def collect_snapshot_text(snapshot: dict) -> str:
    parts = [AIGC_LABEL, DISCLAIMER, str(snapshot.get("title") or "")]
    for sheet in snapshot.get("sheets") or []:
        parts.append(sheet.get("name") or "")
        for row in sheet.get("rows") or []:
            for cell in row:
                if isinstance(cell, dict):
                    parts.append(str(cell.get("formula") or ""))
                    parts.append(str(cell.get("value") or ""))
                else:
                    parts.append(str(cell))
    for slide in snapshot.get("slides") or []:
        parts.append(slide.get("title") or "")
        parts.extend(slide.get("lines") or [])
    return "\n".join(parts)


def build_snapshot(*, title: str, kind: str, assumptions: list[tuple[str, object]], monthly: list[float],
                   cashflows: list[float], metrics: dict, sensitivity: dict | None, notes: list[str]) -> dict:
    monthly = list(monthly)[:12]
    while len(monthly) < 12:
        monthly.append(0.0)
    annual = round(sum(monthly), 4)
    assumption_rows = [
        ["新能源智库测算工作簿", title],
        ["标识", AIGC_LABEL],
        ["说明", DISCLAIMER],
        ["来源", "/api/v1/finance"],
        ["项目类型", kind],
        ["项目", "数值"],
    ]
    for label, value in assumptions:
        assumption_rows.append([label, value if value is not None else "未提供"])
    assumption_rows.append(["内部收益率（%）", metrics.get("irr") if metrics.get("irr") is not None else "无唯一解"])
    assumption_rows.append(["净现值", metrics.get("npv")])
    assumption_rows.append(["回收期（年）", metrics.get("payback_years") if metrics.get("payback_years") is not None else "寿命期内未回收"])
    assumption_rows.append(["度电成本", metrics.get("lcoe")])

    month_rows = [
        ["逐月发电量", AIGC_LABEL],
        ["说明", notes[0] if notes else "按财务测算接口的年发电量列出。"],
        ["月份", "发电量（兆瓦时）"],
    ]
    for index, value in enumerate(monthly):
        month_rows.append([MONTHS[index], round(float(value), 4)])
    month_rows.append(["合计", {"formula": "SUM(B4:B15)", "value": annual}])
    month_rows.append(["与年发电量核对", {"formula": "B16", "value": annual}])

    cash_rows = [
        ["现金流与回收期", AIGC_LABEL],
        ["说明", "现金流数值与财务测算接口一致；累计现金流用公式逐期相加。"],
        ["年份", "现金流", "累计现金流"],
        [0, cashflows[0] if cashflows else 0, {"formula": "B4", "value": cashflows[0] if cashflows else 0}],
    ]
    running = float(cashflows[0]) if cashflows else 0.0
    for year, value in enumerate(cashflows[1:], start=1):
        running += float(value)
        row_number = year + 4
        cash_rows.append([
            year,
            float(value),
            {"formula": f"C{row_number - 1}+B{row_number}", "value": round(running, 4)},
        ])
    cash_rows.append(["回收期（年）", metrics.get("payback_years") if metrics.get("payback_years") is not None else "寿命期内未回收"])
    cash_rows.append(["内部收益率（%）", metrics.get("irr") if metrics.get("irr") is not None else "无唯一解"])

    overview = [
        f"项目：{title}",
        f"类型：{kind}",
        AIGC_LABEL,
        DISCLAIMER,
        "来源：财务测算接口 /api/v1/finance",
    ]
    resource_lines = [
        f"年发电量 {annual} 兆瓦时",
        notes[0] if notes else "逐月发电量见测算接口。",
        "、".join(f"{MONTHS[i]} {round(float(monthly[i]), 2)}" for i in range(12)),
    ]
    finance_lines = [
        f"内部收益率：{metrics.get('irr') if metrics.get('irr') is not None else '无唯一解'}%",
        f"净现值：{metrics.get('npv')}",
        f"回收期：{metrics.get('payback_years') if metrics.get('payback_years') is not None else '寿命期内未回收'} 年",
        f"度电成本：{metrics.get('lcoe')}",
    ]
    if sensitivity:
        for row in sensitivity.get("scenarios") or []:
            if row.get("factor") == "基准":
                continue
            finance_lines.append(
                f"{row.get('factor')}{row.get('change')}：内部收益率 {row.get('irr') if row.get('irr') is not None else '无唯一解'}%，"
                f"回收期 {row.get('payback_years') if row.get('payback_years') is not None else '寿命期内未回收'} 年"
            )
        finance_lines.append(sensitivity.get("assumption") or "")
    risk_lines = [
        AIGC_LABEL,
        "电价、造价、利用小时数或自用比例变化都会改变测算结果。",
        "资料若待复核，不得作为结论依据。",
        "并网、用地和现场勘测如无合规数据源，本稿不填写。",
        DISCLAIMER,
    ]
    snapshot = {
        "title": title,
        "sheets": [
            {"name": "核心假设", "rows": assumption_rows},
            {"name": "逐月发电量", "rows": month_rows},
            {"name": "现金流与回收期", "rows": cash_rows},
        ],
        "slides": [
            {"title": "项目概况", "lines": overview},
            {"title": "资源与发电量", "lines": resource_lines},
            {"title": "财务指标与敏感性", "lines": finance_lines},
            {"title": "风险与待复核项", "lines": risk_lines},
        ],
        "metrics": metrics,
        "monthly": monthly,
        "cashflows": cashflows,
    }
    _assert_clean(collect_snapshot_text(snapshot))
    return snapshot


def render_xlsx(snapshot: dict) -> bytes:
    _assert_clean(collect_snapshot_text(snapshot))
    return workbook_bytes(snapshot["sheets"])


def render_pptx(snapshot: dict) -> bytes:
    _assert_clean(collect_snapshot_text(snapshot))
    return slides_bytes(snapshot["slides"])
