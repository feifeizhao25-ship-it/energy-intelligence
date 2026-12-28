"""诊断报告 P1-14c：问「Section 48E」被拒后，拒答文案又建议点名「Section 48E」。"""
from app.services.grounding import no_source_reply


def test_hint_does_not_suggest_the_example_the_user_already_named():
    for q in ["What does Section 48E say about wind?", "48E phase-out date", "Explain §48E"]:
        out = no_source_reply("global", q)
        assert "Section 48E" not in out, q
        assert '"IRS Notice 2025-42"' in out


def test_hint_with_every_example_already_named_points_to_the_publisher():
    out = no_source_reply("global", "Does IRS Notice 2025-42 change Section 48E?")
    assert "for example" not in out
    assert "check the IRS or Treasury directly" in out


def test_other_jurisdictions_drop_named_examples():
    out = no_source_reply("global", "What does the Smart Export Guarantee pay in the UK?")
    assert "Smart Export Guarantee\"" not in out and "Ofgem" in out
    out = no_source_reply("global", "EEG 2023 § 48 Einspeisevergütung")
    assert "EEG 2023" not in out and "Bundesnetzagentur" in out


def test_unchanged_when_nothing_is_named():
    out = no_source_reply("global", "What tax credit does the IRS give for solar?")
    assert 'Try naming the law, section or notice (for example "IRS Notice 2025-42" or "Section 48E"), or check the IRS or Treasury directly.' in out
