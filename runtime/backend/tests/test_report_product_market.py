"""国内报告和 EnergyIQ 报告使用各自的产品名。"""
from app.routers.reports import TEMPLATES, report_product


def test_report_product_follows_the_market():
    assert report_product("cn") == "新能源智库"
    assert report_product(None) == "新能源智库"
    assert report_product("global") == "EnergyIQ"
    assert "EnergyIQ" not in report_product("cn")
    assert "新能源智库" not in report_product("global")


def test_domestic_template_names_do_not_use_the_international_brand():
    for info in TEMPLATES.values():
        assert "EnergyIQ" not in info.name
        assert "新能源智库" not in info.name_en
