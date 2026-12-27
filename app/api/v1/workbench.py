"""Personalised home workbench: GET /api/v1/home/workbench.

The railway-eq branch shipped no home/workbench router at all, so the App's
``getWorkbench()`` always got a 404 and the home screen showed
"Could not load right now". This module implements the endpoint the App
expects, in the same async style as ``app/api/v1/users.py`` and with the
same ``success()`` envelope ({code, message, data}) the App parses:
``data`` carries ``hero`` {greeting, headline, subtext}, ``cards``
[{id, kind, title, body, reason, href, data}], ``streak`` (int),
``note``, ``personalized`` and ``preferences``. Counts and cards are built
from the signed-in user's own projects, financial models and resource
assessments; nothing is fabricated from other users' data.
"""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user_id
from app.models.database import FinancialModel, Project, ResourceAssessment
from app.models.user import User
from app.utils.response import success

router = APIRouter(prefix="/home", tags=["home"])

_PREFS_KEY = "home_personalization"


class PreferencesBody(BaseModel):
    enabled: bool = True
    role: str | None = None
    focus: list[str] | None = None


def _read_prefs(user: User) -> dict:
    quota = user.usage_quota or {}
    prefs = quota.get(_PREFS_KEY)
    return dict(prefs) if isinstance(prefs, dict) else {}


async def _get_user_or_404(user_id: str, db: AsyncSession) -> User:
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user


def _greeting(name: str | None) -> str:
    hour = datetime.now(timezone.utc).hour
    if hour < 12:
        base = "Good morning"
    elif hour < 18:
        base = "Good afternoon"
    else:
        base = "Good evening"
    first = (name or "").strip().split(" ")[0] if name else ""
    return f"{base}, {first}" if first else base


@router.get("/workbench")
async def get_workbench(
    tz: str | None = Query(default=None),
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Home workbench for the signed-in user.

    ``tz`` is accepted (the App sends its UTC offset, e.g. "UTC+08:00")
    but is not needed to build the payload, so it is ignored.
    """
    user = await _get_user_or_404(user_id, db)
    prefs = _read_prefs(user)
    enabled = prefs.get("enabled", True)
    if not isinstance(enabled, bool):
        enabled = True
    role = prefs.get("role")
    focus = prefs.get("focus")

    project_ids = select(Project.id).where(Project.user_id == user_id)
    project_count = (
        await db.execute(select(func.count()).select_from(Project).where(Project.user_id == user_id))
    ).scalar_one()
    model_count = (
        await db.execute(
            select(func.count()).select_from(FinancialModel).where(FinancialModel.project_id.in_(project_ids))
        )
    ).scalar_one()
    assessment_count = (
        await db.execute(
            select(func.count())
            .select_from(ResourceAssessment)
            .where(ResourceAssessment.project_id.in_(project_ids))
        )
    ).scalar_one()
    recent = (
        await db.execute(
            select(Project)
            .where(Project.user_id == user_id)
            .order_by(Project.created_at.desc())
            .limit(3)
        )
    ).scalars().all()

    greeting = _greeting(user.name)
    if project_count:
        headline = f"You have {project_count} project{'s' if project_count != 1 else ''} in your pipeline"
        subtext = (
            f"{model_count} financial model{'s' if model_count != 1 else ''} and "
            f"{assessment_count} resource assessment{'s' if assessment_count != 1 else ''} so far."
        )
    else:
        headline = "Start your first renewable energy project"
        subtext = "Add a solar, wind or storage project and EnergyIQ will build its workbench around it."

    cards: list[dict] = [
        {
            "id": "projects-overview",
            "kind": "pipeline",
            "title": headline,
            "body": subtext,
            "reason": "Based on your projects",
            "href": "/projects",
            "data": {
                "project_count": project_count,
                "model_count": model_count,
                "assessment_count": assessment_count,
            },
        }
    ]
    for project in recent:
        details = " \u00b7 ".join(
            part
            for part in [
                project.technology or None,
                project.location or None,
                f"{project.capacity_mw} MW" if project.capacity_mw is not None else None,
            ]
            if part
        )
        cards.append(
            {
                "id": f"project-{project.id}",
                "kind": "review",
                "title": project.name,
                "body": details or (project.status or ""),
                "reason": "Recently updated",
                "href": f"/projects/{project.id}",
                "data": {"project_id": str(project.id), "status": project.status},
            }
        )
    if not recent:
        cards.append(
            {
                "id": "setup-first-project",
                "kind": "setup",
                "title": "Create your first project",
                "body": "Add a project to see its financial model and resource assessment here.",
                "reason": "Get started",
                "href": "/projects",
                "data": {},
            }
        )

    if enabled:
        note = "Personalised from your projects and saved preferences."
    else:
        note = "Personalisation is off. Turn it on to see suggestions based on your projects."
    return success(
        data={
            "personalized": enabled,
            "lang": "en",
            "preferences": {"enabled": enabled, "role": role, "focus": focus},
            "personalization": {"enabled": enabled, "note": note},
            "greeting": greeting,
            "hero": {"greeting": greeting, "headline": headline, "subtext": subtext},
            "cards": cards,
            "streak": 0,
            "note": note,
            "disclaimer": "Educational estimates only; not investment advice.",
            "date": datetime.now(timezone.utc).date().isoformat(),
        }
    )


@router.put("/workbench/preferences")
async def update_workbench_preferences(
    body: PreferencesBody,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Persist the App's personalised-home toggle (and optional role/focus)."""
    user = await _get_user_or_404(user_id, db)
    prefs = {"enabled": body.enabled, "role": body.role, "focus": body.focus}
    user.usage_quota = {**(user.usage_quota or {}), _PREFS_KEY: prefs}
    await db.commit()
    return success(data=prefs)
