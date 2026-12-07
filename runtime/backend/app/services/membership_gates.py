"""Membership actions that need an owner decision stay closed and carry no amounts."""


def _on(value: str) -> bool:
    return str(value).strip() == "1"


def membership_gates(refund: str = "0", developer_api: str = "0", family_seats: str = "0", english: bool = False) -> dict:
    refund_open = _on(refund)
    api_open = _on(developer_api)
    family_open = _on(family_seats)
    if english:
        return {
            "refunds_open": refund_open,
            "developer_api_open": api_open,
            "family_seats_open": family_open,
            "refund_note": "Self-serve refunds are open, but the rule text is not configured." if refund_open else "Self-serve refunds are not open.",
            "developer_note": "The developer API is open, but no contract is configured." if api_open else "The developer API is not open.",
            "family_note": "Family seats are open, but the seat count is not configured." if family_open else "Family seats are not open. The seat count is not configured.",
        }
    return {
        "refunds_open": refund_open,
        "developer_api_open": api_open,
        "family_seats_open": family_open,
        "refund_note": "自助退款已打开，但规则文本尚未配置。" if refund_open else "自助退款未开放。",
        "developer_note": "开发者接口已打开，但尚未配置合同。" if api_open else "开发者接口未开放。",
        "family_note": "家庭席位已打开，但人数尚未配置。" if family_open else "家庭席位未开放，人数尚未配置。",
    }
