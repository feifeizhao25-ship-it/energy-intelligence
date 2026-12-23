"""国内版个人资料敏感词校验。命中则拒绝写入，不落库。"""
from __future__ import annotations

import re

# 只拦截明确的涉政 / 违法标识，避免误伤正常姓名与公司名。
_BLOCKED = (
    "法轮功",
    "台独",
    "藏独",
    "疆独",
    "港独",
    "颠覆国家",
    "分裂国家",
    "暴恐",
    "恐怖组织",
    "制造炸药",
    "制作炸药",
    "冰毒",
    "海洛因",
)

_BLOCKED_RE = re.compile("|".join(re.escape(term) for term in _BLOCKED))

REJECT_MESSAGE = "资料中含有不合规内容，请修改后再保存。"


def profile_field_blocked(value: str | None) -> bool:
    text = (value or "").strip()
    if not text:
        return False
    return bool(_BLOCKED_RE.search(text))


def blocked_profile_fields(payload: dict) -> list[str]:
    hit: list[str] = []
    for key in ("name", "company", "role"):
        if key in payload and profile_field_blocked(payload.get(key)):
            hit.append(key)
    return hit
