from app.services.policy_reviewers import policy_reviewers


def test_missing_reviewers_keep_entries_pending():
    result = policy_reviewers("")
    assert result["configured"] is False
    assert result["names"] == []
    assert "待审核" in result["note"]


def test_configured_names_are_not_extended():
    result = policy_reviewers("甲")
    assert result["names"] == ["甲"]
    assert "新增名单" in result["note"]
