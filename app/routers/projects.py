"""
Projects API — 红线测试（附录 D）契约版。

恢复说明：历史碎片中 app/api/v1/projects.py 的契约（裸 ProjectResponse、
capacity_mw、solar|wind|hybrid 枚举）与红线测试不符。本路由按测试的真实
契约重建：统一信封 {"code","message","data"}、capacity_kw、location 对象、
technology 自由文本（如 "crystalline"）。
"""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user_id
from app.database import get_db
from app.models.database import FinancialModel, Project
from app.utils.response import success
from fastapi.responses import Response
from app.api.v1.finance import solar_finance, wind_finance
from app.schemas.finance import SolarFinanceRequest, WindFinanceRequest
from app.services.project_report_pdf import build_project_finance_report_pdf

router = APIRouter(prefix="/projects")


class LocationIn(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    address: Optional[str] = None
    timezone: Optional[str] = None


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    location: LocationIn
    capacity_kw: float = Field(..., gt=0)
    technology: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None

    @field_validator("name")
    @classmethod
    def no_raw_html(cls, v: str) -> str:
        # R7 红线：拒绝未转义的 HTML/脚本输入
        if "<" in v or ">" in v:
            raise ValueError("项目名称不允许包含 HTML 标签字符")
        return v


def _to_response(project: Project) -> Dict[str, Any]:
    return {
        "id": project.id,
        "name": project.name,
        "description": project.description,
        "technology": project.technology,
        "capacity_kw": (project.capacity_mw or 0) * 1000,
        "location": {
            "latitude": project.latitude,
            "longitude": project.longitude,
            "address": project.location,
        },
        "status": project.status,
        "created_at": project.created_at.isoformat() if project.created_at else None,
        "updated_at": project.updated_at.isoformat() if project.updated_at else None,
    }


async def _get_owned(project_id: str, user_id: str, db: AsyncSession) -> Project:
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.user_id == user_id)
    )
    project = result.scalar_one_or_none()
    if project is None:
        # R11 红线：他人项目一律 404，不暴露存在性
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.post("", status_code=201)
async def create_project(
    body: ProjectCreate,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    project = Project(
        id=str(uuid.uuid4()),
        user_id=user_id,
        name=body.name,
        description=body.description,
        technology=body.technology,
        location=body.location.address,
        latitude=body.location.latitude,
        longitude=body.location.longitude,
        capacity_mw=body.capacity_kw / 1000,
        status="draft",
        created_at=now,
        updated_at=now,
    )
    db.add(project)
    await db.flush()
    await db.refresh(project)
    return success(data=_to_response(project), message="created")


@router.get("")
async def list_projects(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Project).where(Project.user_id == user_id).order_by(Project.created_at.desc())
    )
    projects: List[Project] = list(result.scalars().all())
    return success(data=[_to_response(p) for p in projects])


@router.get("/{project_id}")
async def get_project(
    project_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    project = await _get_owned(project_id, user_id, db)
    return success(data=_to_response(project))


@router.delete("/{project_id}")
async def delete_project(
    project_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    project = await _get_owned(project_id, user_id, db)
    await db.delete(project)
    return success(data={"id": project_id}, message="deleted")


@router.get("/{project_id}/assessments")
async def get_assessments(
    project_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """评估结果汇总。评估引擎未接入时返回空结果集，绝不编造数值。"""
    await _get_owned(project_id, user_id, db)
    return success(data={"project_id": project_id, "results": {}})


# ---------------------------------------------------------------------------
# GET /projects/{project_id}/report.pdf
# ---------------------------------------------------------------------------
@router.get("/{project_id}/report.pdf")
async def project_report_pdf(
    project_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Download a PDF finance report for one of the current user's projects.

    The numbers come from the saved FinancialModel: the inputs are rebuilt
    from the stored model and recomputed by the existing /finance/solar or
    /finance/wind calculation, so the PDF matches the JSON API exactly.
    """
    project = await _get_owned(project_id, user_id, db)

    result = await db.execute(
        select(FinancialModel)
        .where(FinancialModel.project_id == project_id)
        .order_by(FinancialModel.created_at.desc())
        .limit(1)
    )
    model = result.scalar_one_or_none()
    if model is None:
        raise HTTPException(
            status_code=404,
            detail=(
                f"Project {project_id} has no saved financial model. "
                "Save a model first with POST /api/v1/finance/models/{project_id}."
            ),
        )

    technology = (project.technology or "").lower()
    if "wind" in technology:
        if model.capex_per_w is None:
            raise HTTPException(
                status_code=400,
                detail=(
                    "This wind model was saved before capital cost was stored. "
                    "Save the model again with POST "
                    f"/api/v1/finance/models/{project_id}."
                ),
            )
        body = WindFinanceRequest(
            capacity_mw=model.capacity_mw,
            capex_per_kw=model.capex_per_w * 1000,
            opex_per_kw_yr=model.opex_per_kw_yr,
            electricity_price=model.electricity_price,
            wind_capacity_factor=model.capacity_factor,
        )
        computed = await wind_finance(body, user_id)
    elif any(k in technology for k in ("solar", "crystalline", "pv", "photovoltaic")):
        body = SolarFinanceRequest(
            capacity_mw=model.capacity_mw,
            capex_per_w=model.capex_per_w,
            opex_per_kw_yr=model.opex_per_kw_yr,
            electricity_price=model.electricity_price,
            capacity_factor=model.capacity_factor,
        )
        computed = await solar_finance(body, user_id)
    else:
        raise HTTPException(
            status_code=400,
            detail=f"PDF reports are not supported for technology '{technology}'.",
        )

    inputs = body.model_dump()
    project_info = {
        "name": project.name,
        "technology": project.technology,
        "location": project.location,
        "capacity_mw": project.capacity_mw,
        "scenario_name": model.scenario_name,
        "model_created_at": (
            model.created_at.isoformat() if model.created_at else None
        ),
    }
    pdf_bytes = build_project_finance_report_pdf(project_info, inputs, computed)
    filename = f"energyiq-project-{project.id}-report.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
