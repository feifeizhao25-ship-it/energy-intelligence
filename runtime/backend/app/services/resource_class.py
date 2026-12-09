"""Resource class letters kept for existing callers. No 0-100 score is defined."""


def _classify_solar(ghi: float) -> tuple[str, None]:
    if ghi >= 2000:
        return "I", None
    if ghi >= 1600:
        return "II", None
    if ghi >= 1200:
        return "III", None
    return "IV", None


def _classify_wind(wpd: float) -> tuple[str, None]:
    if wpd >= 400:
        return "I", None
    if wpd >= 300:
        return "II", None
    if wpd >= 200:
        return "III", None
    return "IV", None
