"""Reviewer names come only from configuration. An empty list stays unreviewed."""


def policy_reviewers(raw: str = "") -> dict:
    names = [part.strip() for part in str(raw).split(",") if part.strip()]
    if not names:
        return {"configured": False, "names": [], "note": "政策审核人未配置，条目保持待审核。"}
    return {"configured": True, "names": names, "note": "审核人来自配置，不在这里新增名单。"}
