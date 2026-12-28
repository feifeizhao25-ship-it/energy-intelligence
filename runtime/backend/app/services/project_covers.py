"""Map a project's technology, subtype and name onto one dedicated cover image.

Chinese and English enum values are accepted. A subtype always wins over a
coarse family name, so a floating PV plant never receives the ground-mount
cover and an offshore wind farm never receives the ridge cover.
"""

from __future__ import annotations

from typing import Any, Iterable, Optional

COVER_BY_SUBTYPE = {
    "solar_ground": "energy_project_solar_ground.jpg",
    "solar_floating": "energy_project_solar_floating.jpg",
    "wind_offshore": "energy_project_wind_offshore.jpg",
    "wind_ridge": "energy_project_wind_ridge.jpg",
    "storage_racks": "energy_project_storage_racks.jpg",
    "storage_commercial": "energy_project_storage_commercial.jpg",
    "hybrid": "energy_project_hybrid.jpg",
    "hybrid_microgrid": "energy_project_hybrid_microgrid.jpg",
}

COARSE_BY_SUBTYPE = {
    "solar_ground": "solar_pv",
    "solar_floating": "solar_pv",
    "wind_offshore": "wind",
    "wind_ridge": "wind",
    "storage_racks": "storage",
    "storage_commercial": "storage",
    "hybrid": "hybrid",
    "hybrid_microgrid": "hybrid",
}

# More specific phrases first so "海上风电" is not classified as generic wind.
_SUBTYPE_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("hybrid_microgrid", ("hybrid_microgrid", "microgrid", "微电网", "微网")),
    ("solar_floating", ("solar_floating", "floating_pv", "floating", "水面光伏", "漂浮光伏", "渔光", "海上光伏", "floating solar")),
    ("solar_ground", ("solar_ground", "ground_mount", "ground", "地面光伏", "集中式光伏", "农光", "山地光伏")),
    ("wind_offshore", ("wind_offshore", "offshore_wind", "offshore", "海上风电", "海上风")),
    ("wind_ridge", ("wind_ridge", "onshore_wind", "onshore", "ridge", "山地风电", "陆上风电", "陆上风")),
    ("storage_commercial", ("storage_commercial", "commercial_storage", "工商业储能", "用户侧储能", "商业储能")),
    ("storage_racks", ("storage_racks", "utility_storage", "电站储能", "电网侧储能", "独立储能", "电池舱")),
    ("hybrid", ("hybrid", "风光互补", "风光储", "混合")),
)

_FAMILY_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("solar_pv", ("solar_pv", "solar", "pv", "crystalline", "光伏", "太阳能")),
    ("wind", ("wind", "风电", "风力")),
    ("storage", ("storage", "battery", "储能", "电池")),
    ("hybrid", ("hybrid", "混合")),
    ("charging", ("charging", "ev_charging", "充电桩", "充电")),
    ("hydrogen", ("hydrogen", "h2", "氢能", "绿氢")),
)

_FAMILY_DEFAULT_SUBTYPE = {
    "solar_pv": "solar_ground",
    "wind": "wind_ridge",
    "storage": "storage_racks",
    "hybrid": "hybrid",
}


def _blob(*parts: Any) -> str:
    chunks: list[str] = []
    for part in parts:
        if part is None:
            continue
        if isinstance(part, (list, tuple, set)):
            chunks.extend(str(item) for item in part if item is not None)
        else:
            chunks.append(str(part))
    return " ".join(chunks).strip().lower()


def _contains(text: str, needles: Iterable[str]) -> bool:
    return any(needle.lower() in text for needle in needles)


def classify_project(
    technology: Any = None,
    *,
    name: Any = None,
    tags: Any = None,
    subtype: Any = None,
    project_type: Any = None,
) -> dict[str, Optional[str]]:
    """Return coarse type, subtype and dedicated cover filename."""
    text = _blob(subtype, technology, project_type, name, tags)
    chosen: Optional[str] = None
    if text:
        for subtype_id, needles in _SUBTYPE_RULES:
            if _contains(text, needles):
                chosen = subtype_id
                break
        if chosen is None:
            family = None
            for family_id, needles in _FAMILY_RULES:
                if _contains(text, needles):
                    family = family_id
                    break
            if family in _FAMILY_DEFAULT_SUBTYPE:
                chosen = _FAMILY_DEFAULT_SUBTYPE[family]
            elif family in {"charging", "hydrogen"}:
                return {
                    "project_type": family,
                    "subtype": family,
                    "cover_image": None,
                }
    if chosen is None:
        return {"project_type": None, "subtype": None, "cover_image": None}
    return {
        "project_type": COARSE_BY_SUBTYPE[chosen],
        "subtype": chosen,
        "cover_image": COVER_BY_SUBTYPE[chosen],
    }


def annotate_project(payload: dict[str, Any]) -> dict[str, Any]:
    classified = classify_project(
        payload.get("technology"),
        name=payload.get("name"),
        tags=payload.get("tags"),
        subtype=payload.get("subtype"),
        project_type=payload.get("project_type") or payload.get("projectType") or payload.get("type"),
    )
    payload.update(classified)
    return payload
