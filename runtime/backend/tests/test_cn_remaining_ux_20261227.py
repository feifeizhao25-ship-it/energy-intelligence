"""2026-12-27 国内版真机回归：AI 结构化卡片的风险区与关键数字标签。"""
from app.services.answer_structure import extract_key_numbers, extract_risks, structure_answer

DEEPSEEK_LIKE = (
    "一句话结论：这个 20 MW 光伏项目在当前假设下内部收益率约为 8.5%。\n\n"
    "内部收益率表示项目在生命周期内能够达到的年化收益率，通常用来比较不同项目的投资价值。"
    "IRR 假设现金流按该收益率再投资，因此它可能高估实际再投资回报。\n"
    "该 20 兆瓦光伏项目在当前电价与利用小时假设下内部收益率约为 8.5%。\n\n"
    "风险提示：电价假设可能变化，实际结果存在不确定性。"
)


def test_cn_body_explanation_is_not_classified_as_risk():
    risks = extract_risks(DEEPSEEK_LIKE, en=False)
    assert risks
    assert all("通常用来比较不同项目的投资价值" not in r for r in risks)
    assert all("可能高估实际再投资回报" not in r for r in risks)
    assert any("电价假设可能变化" in r for r in risks)


def test_cn_structure_answer_keeps_risks_in_the_risk_section_only():
    structured = structure_answer(DEEPSEEK_LIKE, "cn", [], "plain")
    joined = "。".join(structured["risks"])
    assert "通常用来比较不同项目的投资价值" not in joined
    assert "电价假设可能变化" in joined


def test_cn_key_number_labels_are_not_cut_to_24_chars():
    body = "该 20 兆瓦光伏项目在当前电价与利用小时假设下内部收益率约为 8.5%。"
    nums = extract_key_numbers(body, complete_labels=True)
    assert nums and nums[0]["value"] == "8.5%"
    label = nums[0]["label"]
    assert "内部收益率" in label
    assert label.endswith("约为") or "内部收益率约为" in label
    assert len(label) > 24
    truncated = extract_key_numbers(body, complete_labels=False)[0]["label"]
    assert len(truncated) <= 24


def test_cn_structure_answer_uses_complete_labels():
    structured = structure_answer(DEEPSEEK_LIKE, "cn", [], "plain")
    labels = [n["label"] for n in structured["key_numbers"]]
    assert any("内部收益率" in label and len(label) > 8 for label in labels)
    assert all(not label.startswith("设下") for label in labels)


def test_global_key_number_labels_keep_the_previous_length_cap():
    body = "Under the current tariff and utilisation assumptions the project IRR is about 8.5%."
    label = extract_key_numbers(body, complete_labels=False)[0]["label"]
    assert len(label) <= 24
