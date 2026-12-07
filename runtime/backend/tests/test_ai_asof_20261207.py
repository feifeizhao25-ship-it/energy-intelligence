from app.services.answer_structure import data_as_of, structure_answer
from app.services.external_benchmark import external_benchmark_status


def test_missing_source_date_is_stated_without_inventing_one():
    assert data_as_of([{"title": "x"}], False) == "数据截至：来源未标注日期。"
    assert "date" in data_as_of([], True).lower()


def test_source_date_is_copied_not_replaced():
    text = data_as_of(
        [{"published_at": "2024-06-01"}, {"retrieved_at": "2024-11-02"}],
        False,
    )
    assert text == "数据截至：2024-11-02。"


def test_structured_answer_carries_the_line():
    structured = structure_answer("结论。", "cn", [{"published_at": "2024-01-15", "title": "t"}], "plain")
    assert structured["data_as_of"] == "数据截至：2024-01-15。"


def test_external_benchmark_stays_unscored():
    closed = external_benchmark_status("0")
    opened = external_benchmark_status("1")
    assert closed["enabled"] is False and closed["score"] is None
    assert opened["enabled"] is True and opened["score"] is None
