"""可研初稿导出。只用调用方给出的项目参数和已核验电价库，不写确定性投资结论。"""
from __future__ import annotations

import io
from datetime import date
from pathlib import Path

from app.services.docx_toc import prerender_toc
from app.services.report_typst import compile_pdf, render_feasibility_source
from app.services.site_assessment import DISCLAIMER as SITE_DISCLAIMER
from app.services.site_assessment import tariff_reference

DRAFT_DISCLAIMER = "本初稿仅供参考，不构成投资建议，不含确定性投资结论"


def _text(value: object, fallback: str = "未填写") -> str:
    text = str(value).strip() if value is not None else ""
    return text or fallback


def build_draft(payload: dict) -> dict:
    province = _text(payload.get("province"), "")
    tariff = tariff_reference(province)
    params = {
        "项目名称": _text(payload.get("name"), "未命名项目"),
        "项目类型": _text(payload.get("project_type") or payload.get("technology"), "光伏"),
        "所在省份": province or "未选择",
        "纬度": _text(payload.get("lat"), "未填写"),
        "经度": _text(payload.get("lng"), "未填写"),
        "装机容量": _text(payload.get("capacity"), "未填写"),
        "装机单位": _text(payload.get("capacity_unit"), "千瓦"),
        "用户确认电价": _text(payload.get("electricity_price"), "未填写") + (" 元/千瓦时" if payload.get("electricity_price") not in (None, "") else ""),
        "初始投资": _text(payload.get("capex"), "未填写"),
        "年运维": _text(payload.get("opex"), "未填写"),
    }
    assumptions = [
        "发电量与收益均按用户本次填写的参数估算，不是现场实测。",
        "电价优先采用用户确认值；省级库只提供已核验政策来源，未核验省份须手动输入。",
        "未计入土地、接入系统批复、融资成本和税费的完整口径，除非用户另行填写。",
        SITE_DISCLAIMER,
    ]
    sensitivity = [
        "电价上下浮动时，回收期和现金流会同步变化，本稿不给出唯一投资结论。",
        "辐照或风速若改用现场勘测资料，年发电量可能明显高于或低于离线样本。",
        "单位投资、运维费和衰减率任一假设变化，都会改变测算结果。",
    ]
    metrics = payload.get("metrics") if isinstance(payload.get("metrics"), dict) else {}
    metric_rows = []
    labels = {
        "annual_generation": "首年估算发电量",
        "payback": "静态回收期",
        "irr": "内部收益率",
        "npv": "净现值",
        "lcoe": "平准化度电成本",
    }
    units = {
        "annual_generation": "千瓦时",
        "payback": "年",
        "irr": "%",
        "npv": "元",
        "lcoe": "元/千瓦时",
    }
    for key, label in labels.items():
        if key in metrics and metrics[key] not in (None, ""):
            metric_rows.append((label, f"{metrics[key]} {units[key]}"))
    return {
        "title": f"{params['项目名称']}可行性研究初稿",
        "generated_on": date.today().isoformat(),
        "disclaimer": DRAFT_DISCLAIMER,
        "params": params,
        "tariff": tariff,
        "assumptions": assumptions,
        "sensitivity": sensitivity,
        "metrics": metric_rows,
    }


def render_docx(draft: dict) -> bytes:
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn
    from docx.shared import Pt, RGBColor

    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(12)
    style.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")

    title = doc.add_heading(draft["title"], level=1)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    banner = doc.add_paragraph(draft["disclaimer"])
    banner.runs[0].bold = True
    banner.runs[0].font.color.rgb = RGBColor(0x9A, 0x34, 0x12)
    doc.add_paragraph(f"生成日期：{draft['generated_on']}")

    doc.add_heading("一、项目基本参数", level=2)
    table = doc.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "参数"
    table.rows[0].cells[1].text = "数值"
    for key, value in draft["params"].items():
        row = table.add_row().cells
        row[0].text = str(key)
        row[1].text = str(value)

    doc.add_heading("二、所用电价标准", level=2)
    tariff = draft["tariff"]
    doc.add_paragraph(f"核验状态：{tariff.get('status') or '待审核/请手动输入'}")
    doc.add_paragraph(f"说明：{tariff.get('message') or '待审核/请手动输入'}")
    doc.add_paragraph(f"文件名称：{tariff.get('source_title') or '无'}")
    doc.add_paragraph(f"官方来源链接：{tariff.get('source_url') or '无'}")
    doc.add_paragraph(f"生效日期：{tariff.get('effective_date') or '未标注'}")
    if tariff.get("note"):
        doc.add_paragraph(f"备注：{tariff['note']}")

    doc.add_heading("三、测算结果摘要", level=2)
    if draft["metrics"]:
        for label, value in draft["metrics"]:
            doc.add_paragraph(f"{label}：{value}")
    else:
        doc.add_paragraph("本次未提供测算结果数字，初稿只整理项目参数与电价来源。")

    doc.add_heading("四、核心测算假设", level=2)
    for item in draft["assumptions"]:
        doc.add_paragraph(item, style="List Number")

    doc.add_heading("五、敏感性说明", level=2)
    for item in draft["sensitivity"]:
        doc.add_paragraph(item, style="List Number")

    doc.add_heading("六、免责声明", level=2)
    closing = doc.add_paragraph(draft["disclaimer"])
    closing.runs[0].bold = True

    buf = io.BytesIO()
    doc.save(buf)
    return prerender_toc(buf.getvalue())


def render_pdf(draft: dict, destination: Path | None = None) -> bytes:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

    font_path = Path(__file__).resolve().parents[1] / "assets" / "fonts" / "NotoSansSC-Regular-subset.ttf"
    font_name = "NotoSansSCSubset"
    try:
        pdfmetrics.registerFont(TTFont(font_name, str(font_path)))
    except Exception:
        font_name = "Helvetica"

    body = ParagraphStyle("cn-body", fontName=font_name, fontSize=11, leading=18)
    heading = ParagraphStyle("cn-head", fontName=font_name, fontSize=14, leading=22, spaceBefore=10, spaceAfter=6)
    title = ParagraphStyle("cn-title", fontName=font_name, fontSize=18, leading=26, alignment=1)
    warn = ParagraphStyle("cn-warn", fontName=font_name, fontSize=12, leading=18, textColor="red")

    story = [
        Paragraph(draft["title"], title),
        Spacer(1, 8),
        Paragraph(draft["disclaimer"], warn),
        Paragraph(f"生成日期：{draft['generated_on']}", body),
        Paragraph("一、项目基本参数", heading),
    ]
    for key, value in draft["params"].items():
        story.append(Paragraph(f"{key}：{value}", body))
    tariff = draft["tariff"]
    story.extend([
        Paragraph("二、所用电价标准", heading),
        Paragraph(f"核验状态：{tariff.get('status') or '待审核/请手动输入'}", body),
        Paragraph(f"说明：{tariff.get('message') or '待审核/请手动输入'}", body),
        Paragraph(f"文件名称：{tariff.get('source_title') or '无'}", body),
        Paragraph(f"官方来源链接：{tariff.get('source_url') or '无'}", body),
        Paragraph(f"生效日期：{tariff.get('effective_date') or '未标注'}", body),
        Paragraph("三、测算结果摘要", heading),
    ])
    if draft["metrics"]:
        for label, value in draft["metrics"]:
            story.append(Paragraph(f"{label}：{value}", body))
    else:
        story.append(Paragraph("本次未提供测算结果数字，初稿只整理项目参数与电价来源。", body))
    story.append(Paragraph("四、核心测算假设", heading))
    for item in draft["assumptions"]:
        story.append(Paragraph(item, body))
    story.append(Paragraph("五、敏感性说明", heading))
    for item in draft["sensitivity"]:
        story.append(Paragraph(item, body))
    story.extend([
        Paragraph("六、免责声明", heading),
        Paragraph(draft["disclaimer"], warn),
    ])

    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm).build(story)
    pdf_bytes = buf.getvalue()

    typst_body = "\n".join(
        [f"*{draft['disclaimer']}*", ""]
        + [f"- {key}：{value}" for key, value in draft["params"].items()]
        + ["", f"电价来源：{tariff.get('source_url') or '无'}，生效日期：{tariff.get('effective_date') or '未标注'}"]
    )
    source = render_feasibility_source(draft["title"], typst_body)
    if destination is not None:
        destination.write_bytes(pdf_bytes)
        compile_pdf(source, destination.with_suffix(".typst.pdf"))
    return pdf_bytes
