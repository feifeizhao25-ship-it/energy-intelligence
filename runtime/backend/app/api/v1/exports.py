"""可研初稿与办公文件导出。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user_id
from app.core.subscription import consume_report_quota, report_format_included
from app.models.user import User
from app.services.feasibility_export import build_draft, render_docx, render_pdf
from app.services.office_export import build_snapshot, render_pptx, render_xlsx
from sqlalchemy import select

router = APIRouter(prefix="/exports")


class FeasibilityExportRequest(BaseModel):
    format: str = Field(..., pattern="^(docx|pdf)$")
    name: str = ""
    project_type: str = "光伏"
    province: str = ""
    lat: float | None = None
    lng: float | None = None
    capacity: str | float | None = None
    capacity_unit: str = "千瓦"
    electricity_price: str | float | None = None
    capex: str | float | None = None
    opex: str | float | None = None
    metrics: dict = Field(default_factory=dict)


class OfficeExportRequest(BaseModel):
    format: str = Field(..., pattern="^(xlsx|pptx|docx|pdf)$")
    kind: str = Field(default="solar", pattern="^(solar|wind|storage)$")
    name: str = ""
    province: str = ""
    solar: dict | None = None
    wind: dict | None = None
    storage: dict | None = None
    self_use_ratio: float | None = None
    self_use_price: float | None = None
    feed_in_price: float | None = None


@router.post("/office")
async def export_office(
    body: OfficeExportRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    if body.format in {"docx", "pdf"}:
        draft = build_draft({
            "name": body.name,
            "project_type": "光伏" if body.kind == "solar" else "风电" if body.kind == "wind" else "储能",
            "province": body.province,
        })
        if body.format == "docx":
            payload = render_docx(draft)
            media = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            filename = "feasibility-draft.docx"
        else:
            payload = render_pdf(draft)
            media = "application/pdf"
            filename = "feasibility-draft.pdf"
        return Response(
            content=payload,
            media_type=media,
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Cache-Control": "private, no-store",
            },
        )
    user = await db.scalar(select(User).where(User.id == user_id))
    if user is None:
        raise HTTPException(status_code=401, detail="请先登录后再导出报告")
    if not report_format_included(user, body.format):
        label = "Excel" if body.format == "xlsx" else "PPT"
        raise HTTPException(status_code=403, detail=f"当前套餐不含 {label} 导出")
    snapshot = await _office_snapshot(body, user_id, db)
    try:
        await consume_report_quota(user, db)
    except Exception as error:
        from app.core.subscription import QuotaExceeded

        if isinstance(error, QuotaExceeded):
            raise HTTPException(status_code=429, detail="本月报告导出额度已用尽") from error
        raise
    if body.format == "xlsx":
        payload = render_xlsx(snapshot)
        media = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        filename = "nengjian.xlsx"
    else:
        payload = render_pptx(snapshot)
        media = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
        filename = "nengjian.pptx"
    return Response(
        content=payload,
        media_type=media,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "private, no-store",
        },
    )


async def _office_snapshot(body: OfficeExportRequest, user_id: str, db: AsyncSession) -> dict:
    from app.api.v1.finance import _user_is_global, power_metrics, storage_model, storage_response
    from app.schemas.finance import SolarFinanceRequest, StorageFinanceRequest, WindFinanceRequest
    from app.services.finance_sensitivity import solar_sensitivity, storage_sensitivity, wind_sensitivity

    en = await _user_is_global(db, user_id)
    title = body.name.strip() or "测算项目"
    if body.kind == "storage":
        if not body.storage:
            raise HTTPException(status_code=422, detail="请提供储能测算参数")
        req = StorageFinanceRequest(**body.storage)
        shown = storage_response(req, en)
        model = storage_model(req)
        monthly = [round(float(model["initial_discharged"]) / 12.0, 4) for _ in range(12)]
        sensitivity = storage_sensitivity(req, en=en)
        metrics = {
            "irr": shown.irr,
            "npv": shown.npv,
            "lcoe": shown.lcos,
            "payback_years": shown.payback_years,
        }
        assumptions = [
            ("省份", body.province or "未填写"),
            ("功率（兆瓦）", req.power_mw),
            ("容量（兆瓦时）", req.capacity_mwh),
            ("年循环次数", req.cycles_per_year),
            ("峰时电价", req.peak_price_per_mwh),
            ("谷时电价", req.offpeak_price_per_mwh),
            ("单位投资", req.capex_per_kwh),
            ("项目寿命（年）", req.project_life),
        ]
        notes = ["逐月放电量按年放电量均分，不是现场逐月实测。"]
        cashflows = [float(value) for value in model["cashflows"]]
        return build_snapshot(
            title=title, kind="储能", assumptions=assumptions, monthly=monthly,
            cashflows=cashflows, metrics=metrics, sensitivity=sensitivity, notes=notes,
        )

    if body.kind == "wind":
        if not body.wind:
            raise HTTPException(status_code=422, detail="请提供风电测算参数")
        req = WindFinanceRequest(**body.wind)
        metrics_raw = power_metrics(req, wind=True, en=en)
        sensitivity = wind_sensitivity(req, en=en)
        assumptions = [
            ("省份", body.province or "未填写"),
            ("装机容量（兆瓦）", req.capacity_mw),
            ("单位投资", req.capex_per_kw),
            ("年运维", req.opex_per_kw_yr),
            ("电价", req.electricity_price),
            ("容量因子", req.wind_capacity_factor),
            ("项目寿命（年）", req.project_life),
        ]
        kind_label = "风电"
    else:
        if not body.solar:
            raise HTTPException(status_code=422, detail="请提供光伏测算参数")
        req = SolarFinanceRequest(**body.solar)
        metrics_raw = power_metrics(req, wind=False, en=en)
        sensitivity = solar_sensitivity(
            req, en=en, self_use_ratio=body.self_use_ratio,
            self_use_price=body.self_use_price, feed_in_price=body.feed_in_price,
        )
        assumptions = [
            ("省份", body.province or "未填写"),
            ("装机容量（兆瓦）", req.capacity_mw),
            ("单位投资", req.capex_per_w),
            ("年运维", req.opex_per_kw_yr),
            ("电价", req.electricity_price),
            ("容量因子", req.capacity_factor),
            ("项目寿命（年）", req.project_life),
        ]
        kind_label = "光伏"

    metrics = {
        "irr": metrics_raw.get("irr"),
        "npv": metrics_raw.get("npv"),
        "lcoe": metrics_raw.get("lcoe"),
        "payback_years": metrics_raw.get("payback_years"),
        "annual_generation_mwh": metrics_raw.get("annual_generation_mwh"),
    }
    cashflows = [float(value) for value in metrics_raw["equity_cashflows_with_investment"]]
    monthly = list(metrics_raw.get("monthly_generation_mwh") or [])
    notes = [metrics_raw.get("monthly_generation_note") or "逐月发电量来自财务测算接口。"]
    try:
        return build_snapshot(
            title=title, kind=kind_label, assumptions=assumptions, monthly=monthly,
            cashflows=cashflows, metrics=metrics, sensitivity=sensitivity, notes=notes,
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@router.post("/feasibility")
async def export_feasibility(
    body: FeasibilityExportRequest,
    user_id: str = Depends(get_current_user_id),
):
    del user_id
    if body.format not in {"docx", "pdf"}:
        raise HTTPException(status_code=400, detail="请选择 Word 或 PDF")
    draft = build_draft(body.model_dump())
    if body.format == "docx":
        payload = render_docx(draft)
        media = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        filename = "feasibility-draft.docx"
    else:
        payload = render_pdf(draft)
        media = "application/pdf"
        filename = "feasibility-draft.pdf"
    return Response(
        content=payload,
        media_type=media,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "private, no-store",
        },
    )
