"""External skill scores stay off until a benchmark is configured. No score is invented."""


def external_benchmark_status(enabled: str = "0") -> dict:
    if str(enabled).strip() != "1":
        return {"enabled": False, "score": None, "note": "外部基准打分未开放，不给出分数。"}
    return {"enabled": True, "score": None, "note": "开关已打开，但尚未配置基准，仍不给出分数。"}
