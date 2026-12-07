"""An international sample report says it is a sample, in English."""
import io

from app.routers import reports as R


def test_global_sample_report_is_labeled_in_english():
    data = R._demo_data()
    assert data["sample"] is True
    metrics = R.calc_financial_metrics(data["financial"])
    raw = R.generate_docx(data, "feasibility", R.TEMPLATES["feasibility"], metrics, "Feasibility", "confidential", "global")
    from docx import Document

    text = "\n".join(p.text for p in Document(io.BytesIO(raw)).paragraphs)
    assert "Sample only. This is not a saved project." in text
    assert "这是样例" not in text


def test_a_saved_global_project_is_not_labeled_a_sample():
    data = R._demo_data()
    data["sample"] = False
    metrics = R.calc_financial_metrics(data["financial"])
    raw = R.generate_docx(data, "feasibility", R.TEMPLATES["feasibility"], metrics, "Feasibility", "confidential", "global")
    from docx import Document

    text = "\n".join(p.text for p in Document(io.BytesIO(raw)).paragraphs)
    assert "Sample only" not in text
