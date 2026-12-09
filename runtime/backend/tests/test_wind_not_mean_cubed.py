"""年平均风速不能直接立方后当作风功率密度。"""
import math
from pathlib import Path

from app.utils.wind_calculations import weibull_power_density


def test_rayleigh_density_is_not_mean_cubed():
    speed = 7.0
    raw = 0.5 * 1.225 * speed ** 3
    density = weibull_power_density(speed, k=2.0)
    factor = math.gamma(1 + 3 / 2) / math.gamma(1 + 1 / 2) ** 3
    assert density == pytest_approx(raw * factor)
    assert density > raw * 1.5


def test_skill_copies_do_not_cube_the_mean():
    root = Path(__file__).resolve().parents[3]
    copies = [
        root / "services/resource-service/app/skills/wind_resource.py",
        root / "runtime/services/resource-service/app/skills/wind_resource.py",
    ]
    for path in copies:
        text = path.read_text(encoding="utf-8")
        assert "mean_speed ** 3" not in text, path
        assert "gamma" in text.lower(), path


def pytest_approx(value: float, rel: float = 1e-9):
    class _Approx:
        def __eq__(self, other):
            return abs(other - value) <= rel * abs(value)

    return _Approx()
