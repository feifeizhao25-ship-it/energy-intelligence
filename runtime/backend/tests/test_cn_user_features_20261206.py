"""用户功能：通用功率曲线容量因子，以及国内资源响应里的排放因子说明。"""
import pytest

from app.schemas.resource import SolarResourceResponse, WindResourceResponse
from app.services.domestic_resource import solar_response_fields, wind_response_fields
from app.utils.wind_calculations import POWER_CURVE_NOTE_ZH, estimate_capacity_factor, generic_power_curve


def test_generic_curve_is_zero_outside_the_operating_range():
    assert generic_power_curve(2.9, 3, 12, 25) == 0
    assert generic_power_curve(12, 3, 12, 25) == 1
    assert generic_power_curve(25, 3, 12, 25) == 0
    assert 0 < generic_power_curve(6, 3, 12, 25) < 1


def test_capacity_factor_rises_with_mean_speed_and_is_not_a_vendor_curve():
    calm = estimate_capacity_factor(4)
    typical = estimate_capacity_factor(7)
    strong = estimate_capacity_factor(10)
    assert 0 < calm < typical < strong < 0.8
    assert "windpowerlib" in POWER_CURVE_NOTE_ZH
    assert "不是厂商机型" in POWER_CURVE_NOTE_ZH


def test_beijing_wind_response_carries_the_generic_factor():
    fields = wind_response_fields(39.9, 116.41)
    # 响应里的年均风速先做了四舍五入，容量因子用的是舍入前的均值，允许 0.002 的差。
    assert fields["capacity_factor_generic"] == pytest.approx(
        estimate_capacity_factor(fields["mean_speed"], weibull_k=2), abs=0.002
    )
    assert "未与 windpowerlib 对账" in fields["power_curve_note"]
    payload = dict(fields)
    payload.pop("data_source")
    assert WindResourceResponse(**payload).capacity_factor_generic == fields["capacity_factor_generic"]


def test_beijing_solar_response_names_the_provincial_factor():
    fields = solar_response_fields(39.9, 116.41)
    note = fields["emission_factor_note"]
    assert "北京" in note and "省级" in note and "2023" in note
    assert fields["emission_factor_kg_per_kwh"] > 0
    assert SolarResourceResponse(**fields).emission_factor_note == note
