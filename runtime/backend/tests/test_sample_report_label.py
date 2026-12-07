"""A report built from the sample payload says it is a sample. A saved project does not."""
import io

from app.routers import reports as R


def _docx(data):
    from docx import Document

    metrics = R.calc_financial_metrics(data["financial"])
    raw = R.generate_docx(data, "compliance", R.TEMPLATES["compliance"], metrics, "合规报告", "confidential", "cn")
    doc = Document(io.BytesIO(raw))
    return "\n".join(p.text for p in doc.paragraphs)


def test_sample_payload_is_labeled_in_the_report():
    data = R._demo_data()
    assert data["sample"] is True
    text = _docx(data)
    assert R.SAMPLE_NOTICE_ZH in text
    assert "不是已保存的项目" in text


def test_a_saved_project_is_not_called_a_sample():
    data = R._demo_data()
    data["sample"] = False
    assert R.SAMPLE_NOTICE_ZH not in _docx(data)
