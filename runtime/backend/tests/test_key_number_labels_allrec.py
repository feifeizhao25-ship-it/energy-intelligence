"""诊断报告 P1-14d：EnergyIQ 关键数字的标签不能从半个单词开始（旧写法取最后 24 个字符）。"""
import re

from app.services.answer_structure import extract_key_numbers

EN = ("The Section 48E investment tax credit for qualifying clean electricity facilities is 30%. "
      "Utility-scale solar in Arizona typically reaches a capacity factor of about 25%.")


def test_english_labels_are_whole_words():
    nums = extract_key_numbers(EN)
    words = set(re.findall(r"[A-Za-z0-9-]+", EN))
    assert [n["value"] for n in nums] == ["30%", "25%"]
    for n in nums:
        assert n["label"], n
        assert all(w in words for w in n["label"].split()), n
        assert not re.search(r"\b(is|of|about)$", n["label"]), n
    assert nums[0]["label"].endswith("clean electricity facilities")


def test_chinese_label_keeps_the_last_clause():
    nums = extract_key_numbers("根据国家能源局发布的年度统计公报中的口径与说明，全国光伏发电平均利用率为 98.2%。")
    assert nums and nums[0]["value"] == "98.2%"
    assert nums[0]["label"] == "全国光伏发电平均利用率"
