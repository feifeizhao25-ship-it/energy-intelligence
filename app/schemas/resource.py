from pydantic import BaseModel, Field, model_validator
from typing import Optional, List


class SolarResourceRequest(BaseModel):
    lat: float = Field(..., ge=-90, le=90, description="Latitude (WGS84)")
    lng: float = Field(..., ge=-180, le=180, description="Longitude (WGS84)")
    project_id: str = Field(..., description="Project ID (required)")

    @model_validator(mode="before")
    @classmethod
    def _require_project_id(cls, data):
        if isinstance(data, dict) and not data.get("project_id"):
            raise ValueError("project_id is required")
        return data


class SolarResourceResponse(BaseModel):
    lat: float
    lng: float
    ghi: float  # kWh/m²/yr
    dni: float
    dhi: float
    peak_sun_hours: float
    optimal_tilt: float
    avg_temperature: float
    resource_class: str  # I/II/III/IV
    score: float  # 0-100
    data_source: str
    monthly_ghi: List[float]
    timezone: Optional[str] = None  # IANA timezone derived from lat/lng by Open-Meteo
    suggested_capacity_factor: Optional[float] = None  # from annual GHI, PR 0.80 assumed


class WindResourceRequest(BaseModel):
    lat: float = Field(..., ge=-90, le=90)
    lng: float = Field(..., ge=-180, le=180)
    hub_height: int = Field(default=100, description="Hub height in meters")
    project_id: str = Field(..., description="Project ID (required)")

    @model_validator(mode="before")
    @classmethod
    def _require_project_id(cls, data):
        if isinstance(data, dict) and not data.get("project_id"):
            raise ValueError("project_id is required")
        return data


class WindResourceResponse(BaseModel):
    lat: float
    lng: float
    mean_speed: float  # m/s at hub height
    weibull_k: float
    weibull_c: float
    wind_power_density: float  # W/m²
    turbulence_intensity: float
    resource_class: str
    score: float
    monthly_speed: List[float]
    timezone: Optional[str] = None  # IANA timezone derived from lat/lng by Open-Meteo
