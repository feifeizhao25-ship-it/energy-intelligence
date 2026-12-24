"""可研初稿与办公文件导出。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field

from app.core.dependencies import get_current_user_id
from app.services.feasibility_export import build_draft, render_docx, render_pdf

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


@router.post("/office")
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
