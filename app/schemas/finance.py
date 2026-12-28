from pydantic import BaseModel, Field
from typing import Optional, List


class SolarFinanceRequest(BaseModel):
    capacity_mw: float = Field(..., gt=0)
    capex_per_w: float = Field(..., gt=0)  # USD/W
    opex_per_kw_yr: float = Field(..., gt=0)  # USD/kW/yr
    electricity_price: float = Field(..., gt=0)  # USD/MWh
    itc_rate: float = Field(default=0.30, ge=0, le=1)  # 30% ITC
    debt_ratio: float = Field(default=0.70, ge=0, le=1)
    interest_rate: float = Field(default=0.06, ge=0, le=0.20)
    tax_rate: float = Field(default=0.21, ge=0, le=0.50)
    degradation_rate: float = Field(default=0.005, ge=0, le=0.05)
    capacity_factor: float = Field(default=0.22, ge=0.10, le=0.35)
    project_life: int = Field(default=25, ge=10, le=40)
    currency: str = Field(default="USD")


class FinancialModelResponse(BaseModel):
    irr: float  # %
    npv: float  # USD
    lcoe: float  # USD/kWh
    payback_years: float
    equity_irr: float
    cashflows: List[float]  # 25-yr annual net cashflow
    sensitivity: dict  # capex/price sensitivity matrix
    dscr_min: Optional[float] = None
    dscr_avg: Optional[float] = None
    dscr_method: str = (
        "DSCR = (revenue - opex - tax) / (interest + principal), computed "
        "per year; dscr_min is the minimum over the project life and "
        "dscr_avg the mean. Null when no year has a debt service "
        "(e.g. debt_ratio = 0)."
    )
    dscr_note: Optional[str] = None
    capacity_factor: Optional[float] = None
    capacity_factor_note: Optional[str] = None
    model_note: Optional[str] = None


class WindFinanceRequest(BaseModel):
    capacity_mw: float = Field(..., gt=0)
    capex_per_kw: float = Field(..., gt=0)  # USD/kW
    opex_per_kw_yr: float = Field(..., gt=0)  # USD/kW/yr
    electricity_price: float = Field(..., gt=0)  # USD/MWh
    wind_capacity_factor: float = Field(default=0.35, ge=0.10, le=0.60)
    debt_ratio: float = Field(default=0.70, ge=0, le=1)
    interest_rate: float = Field(default=0.06, ge=0, le=0.20)
    tax_rate: float = Field(default=0.21, ge=0, le=0.50)
    degradation_rate: float = Field(default=0.005, ge=0, le=0.05)
    project_life: int = Field(default=25, ge=10, le=40)
    currency: str = Field(default="USD")
