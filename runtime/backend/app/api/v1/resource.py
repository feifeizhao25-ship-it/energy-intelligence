import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user_id
from app.models.database import ResourceAssessment, Project
from app.schemas.resource import (
    SolarResourceRequest, SolarResourceResponse,
    WindResourceRequest, WindResourceResponse,
)
from app.services.domestic_resource import resource_layer_points
from app.services.map_tiles import public_map_status
from app.services.resource_service import fetch_solar_resource, fetch_wind_resource
from app.services.site_assessment import assess_site, assess_sites
from app.services.tencent_geocode import TencentGeocodeError, geocode_address, reverse_geocode
from pydantic import BaseModel, Field

router = APIRouter(prefix="/resource")


@router.get("/map-tiles")
async def resource_map_tiles():
    """国内底图是否可显示。密钥只从环境变量读取，响应里不出现。"""
    return public_map_status()


@router.get("/layers")
async def resource_layers():
    """辐照与风速图层。数据来自省级离线样本，并标明非现场勘测。"""
    return resource_layer_points()


def _geocode_http(exc: TencentGeocodeError) -> HTTPException:
    return HTTPException(status_code=exc.http_status, detail={"message": exc.message, "code": exc.code})


@router.get("/geocode")
async def resource_geocode(
    address: str = Query(..., min_length=1),
    user_id: str = Depends(get_current_user_id),
):
    """地点搜索。走服务端腾讯地理编码，密钥不出服务端。"""
    del user_id
    try:
        return await geocode_address(address)
    except TencentGeocodeError as exc:
        raise _geocode_http(exc) from exc


@router.get("/reverse")
async def resource_reverse(
    lat: float = Query(...),
    lng: float = Query(...),
    user_id: str = Depends(get_current_user_id),
):
    """逆地理编码。走服务端腾讯接口，密钥不出服务端。"""
    del user_id
    try:
        return await reverse_geocode(lat, lng)
    except TencentGeocodeError as exc:
        raise _geocode_http(exc) from exc


@router.get("/project-markers")
async def resource_project_markers(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """已保存且带真实坐标的项目。缺坐标或 0,0 不画点，也不编造位置。"""
    result = await db.execute(select(Project).where(Project.user_id == user_id))
    markers = []
    for project in result.scalars().all():
        lat = project.latitude
        lng = project.longitude
        if lat is None or lng is None:
            continue
        if abs(float(lat)) < 1e-9 and abs(float(lng)) < 1e-9:
            continue
        if not (-90 <= float(lat) <= 90 and -180 <= float(lng) <= 180):
            continue
        markers.append({
            "id": project.id,
            "name": project.name,
            "lat": round(float(lat), 6),
            "lng": round(float(lng), 6),
            "technology": project.technology or "",
        })
    return {"markers": markers, "empty_message": "没有已保存坐标的项目" if not markers else ""}


class SitePoint(BaseModel):
    lat: float
    lng: float
    name: str = ""
    province: str = ""
    city: str = ""


class SiteAssessmentRequest(BaseModel):
    lat: float | None = None
    lng: float | None = None
    name: str = ""
    province: str = ""
    city: str = ""
    points: list[SitePoint] = Field(default_factory=list)


@router.post("/site-assessment")
async def site_assessment(
    body: SiteAssessmentRequest,
    user_id: str = Depends(get_current_user_id),
):
    """选址辅助初评。须登录。不返回现场勘测数值。"""
    del user_id
    try:
        if body.points:
            return assess_sites([point.model_dump() for point in body.points])
        if body.lat is None or body.lng is None:
            raise HTTPException(status_code=400, detail="请提供选点经纬度")
        return assess_site(body.lat, body.lng, province=body.province, city=body.city, name=body.name)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


async def _owned_project_id(
    project_id: str | None,
    user_id: str,
    db: AsyncSession,
) -> str | None:
    """Return an owned project id, or keep an ad-hoc lookup ephemeral."""
    if not project_id:
        return None
    result = await db.execute(
        select(Project.id).where(Project.id == project_id, Project.user_id == user_id)
    )
    if result.scalar_one_or_none() is None:
        raise HTTPException(status_code=404, detail="项目不存在或无权访问")
    return project_id


@router.post("/solar", response_model=SolarResourceResponse)
async def solar_resource(
    body: SolarResourceRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Assess solar resource and save to database."""
    result = await fetch_solar_resource(body)
    project_id = await _owned_project_id(body.project_id, user_id, db)
    if project_id:
        db.add(ResourceAssessment(
            id=str(uuid.uuid4()), project_id=project_id, technology="solar",
            latitude=body.lat, longitude=body.lng, data_source=result.data_source,
            ghi=result.ghi, dni=result.dni, dhi=result.dhi, wind_speed=None,
            resource_class=result.resource_class, score=result.score,
            created_at=datetime.now(timezone.utc),
        ))
        await db.flush()
    return result


@router.post("/wind", response_model=WindResourceResponse)
async def wind_resource(
    body: WindResourceRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Assess wind resource and save to database."""
    result = await fetch_wind_resource(body)
    project_id = await _owned_project_id(body.project_id, user_id, db)
    if project_id:
        db.add(ResourceAssessment(
            id=str(uuid.uuid4()), project_id=project_id, technology="wind",
            latitude=body.lat, longitude=body.lng, data_source="open_meteo",
            ghi=None, dni=None, dhi=None, wind_speed=result.mean_speed,
            resource_class=result.resource_class, score=result.score,
            created_at=datetime.now(timezone.utc),
        ))
        await db.flush()
    return result


@router.get("/{assessment_id}")
async def get_resource_assessment(
    assessment_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Get saved resource assessment from database."""
    result = await db.execute(
        select(ResourceAssessment).where(ResourceAssessment.id == assessment_id)
    )
    assessment = result.scalar_one_or_none()
    if not assessment:
        raise HTTPException(status_code=404, detail="评估记录不存在")

    proj_result = await db.execute(
        select(Project.id).where(Project.id == assessment.project_id, Project.user_id == user_id)
    )
    if proj_result.scalar_one_or_none() is None:
        raise HTTPException(status_code=404, detail="评估记录不存在")

    return {
        "id": assessment.id,
        "project_id": assessment.project_id,
        "technology": assessment.technology,
        "latitude": assessment.latitude,
        "longitude": assessment.longitude,
        "ghi": assessment.ghi,
        "dni": assessment.dni,
        "dhi": assessment.dhi,
        "wind_speed": assessment.wind_speed,
        "resource_class": assessment.resource_class,
        "score": assessment.score,
        "data_source": assessment.data_source,
        "created_at": assessment.created_at.isoformat() if assessment.created_at else None,
    }
