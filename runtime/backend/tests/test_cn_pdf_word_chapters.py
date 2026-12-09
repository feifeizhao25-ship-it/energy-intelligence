"""可行性报告和测算报告的 PDF 使用与 Word 相同的章节名。"""
from pathlib import Path

FEASIBILITY = [
    "第一章  项目概述",
    "1.1 项目背景",
    "1.2 项目目标",
    "1.3 项目基本信息",
    "第二章  资源评估",
    "2.1 太阳能/风能资源概况",
    "2.2 发电量预测",
    "第三章  技术方案",
    "3.1 系统设计",
    "3.2 主要设备选型",
    "第四章  财务分析",
    "4.1 投资估算",
    "4.2 核心财务指标",
    "计算公式",
    "4.3 前10年净现金流",
    "第五章  风险评估",
    "风险矩阵",
    "第六章  方法与假设",
]
INVESTMENT = [
    "第一章  执行摘要",
    "第二章  已发布数据",
    "2.1 已发布装机统计",
    "2.2 电价数据来源",
    "计算公式",
    "第三章  财务测算",
    "第四章  敏感性分析",
    "第五章  排放核算",
    "第六章  测算结果",
]


def _slice(text: str, start: str, end: str) -> str:
    return text[text.index(start):text.index(end)]


def test_pdf_chapters_match_word_outline():
    text = Path(__file__).resolve().parents[1].joinpath("app/routers/reports.py").read_text(encoding="utf-8")
    text = text[text.index("def _build_pdf_content"):]
    feasibility = _slice(text, 'if report_type == "feasibility":', 'elif report_type == "investment":')
    investment = _slice(text, 'elif report_type == "investment":', 'elif report_type == "compliance":')
    for title in FEASIBILITY:
        assert title in feasibility, title
    for title in INVESTMENT:
        assert title in investment, title
    assert "不按固定衰减外推" in feasibility
    assert "不补示例规格" in feasibility
