"""Alert copy follows the product edition. Prices are never invented."""

PRICE_ZH = "没有电价提醒数据源，不生成价格告警"
PRICE_EN = "No price-alert source is connected. No price alert is listed."
PLAN_ZH = "当前套餐不含政策提醒"
PLAN_EN = "This plan does not include policy alerts."
TOPIC_ZH = "主题过长"
TOPIC_EN = "Topic is too long."
MISSING_ZH = "提醒不存在或无权访问"
MISSING_EN = "Alert not found or not accessible."

_COPY = {
    "price": (PRICE_ZH, PRICE_EN),
    "plan": (PLAN_ZH, PLAN_EN),
    "topic": (TOPIC_ZH, TOPIC_EN),
    "missing": (MISSING_ZH, MISSING_EN),
}


def alert_text(kind: str, edition: str) -> str:
    """Chinese only when the product edition is domestic."""
    zh, en = _COPY[kind]
    return zh if (edition or "").strip().lower() == "cn" else en
