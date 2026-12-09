"""
Skill 基础类型 — SkillMeta / SkillWrapper / SkillStatus / SkillExecutionResult。

恢复说明：app/skills/registry.py 依赖本模块，恢复碎片中丢失。
按 registry 的实际调用面重建。
"""

from __future__ import annotations

import inspect
import json
from pathlib import Path
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, Optional


class SkillStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMEOUT = "timeout"


_REVIEW_REGISTER_PATH = Path(__file__).with_name("review_register.json")
NO_EXTERNAL_SCORE_ZH = "没有外部打分。文献只保留技能里已经写明的出处。"
_review_register: Optional[Dict[str, Any]] = None


def review_register() -> Dict[str, Any]:
    """Human review records: {skill_id: {references: [...], reviewed_by, reviewed_at}}.

    The file starts empty on purpose. An entry is added only when a named person has actually reviewed that
    skill; nothing is filled in automatically, so an unreviewed skill is shown as unreviewed."""
    global _review_register
    if _review_register is None:
        try:
            raw = json.loads(_REVIEW_REGISTER_PATH.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raw = {}
        _review_register = raw if isinstance(raw, dict) else {}
    return _review_register


@dataclass
class SkillMeta:
    skill_id: str
    name: str
    description: str
    category: str
    service: str = ""
    source_file: str = ""
    input_schema_class: Optional[str] = None
    output_schema_class: Optional[str] = None
    tags: list = field(default_factory=list)
    references: list = field(default_factory=list)
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[str] = None

    def __post_init__(self) -> None:
        entry = review_register().get(self.skill_id)
        if isinstance(entry, dict):
            if not self.references:
                self.references = [dict(r) if isinstance(r, dict) else r for r in entry.get("references") or []]
            self.reviewed_by = self.reviewed_by or entry.get("reviewed_by") or None
            self.reviewed_at = self.reviewed_at or entry.get("reviewed_at") or None

    def to_dict(self) -> Dict[str, Any]:
        """Catalog entry for GET /skills; the router called this method but it did not exist (HTTP 500)."""
        return {
            "skill_id": self.skill_id,
            "name": self.name,
            "description": self.description,
            "category": self.category,
            "service": self.service,
            "source_file": self.source_file,
            "input_schema_class": self.input_schema_class,
            "output_schema_class": self.output_schema_class,
            "tags": list(self.tags),
            "references": [dict(r) if isinstance(r, dict) else r for r in self.references],
            "reviewed_by": self.reviewed_by,
            "reviewed_at": self.reviewed_at,
            "review_status": "reviewed" if self.reviewed_by and self.reviewed_at else "unreviewed",
            "external_score": None,
            "external_score_note": NO_EXTERNAL_SCORE_ZH,
        }


@dataclass
class SkillExecutionResult:
    skill_id: str
    status: SkillStatus
    data: Any = None
    error: Optional[str] = None
    error_code: Optional[str] = None
    execution_time_ms: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "skill_id": self.skill_id,
            "status": self.status.value,
            "data": self.data,
            "error": self.error,
            "error_code": self.error_code,
            "execution_time_ms": self.execution_time_ms,
            "external_score": None,
            "external_score_note": NO_EXTERNAL_SCORE_ZH,
        }


class SkillWrapper:
    """统一包装新风格实例（async execute）与旧风格可调用对象。"""

    def __init__(
        self,
        instance: Any = None,
        callable_func: Optional[Callable] = None,
    ) -> None:
        if instance is None and callable_func is None:
            raise ValueError("SkillWrapper 需要 instance 或 callable_func")
        self._instance = instance
        self._callable = callable_func
        self._meta_fields: Dict[str, Any] = {}

    # ── 元信息 ────────────────────────────────────────────────────────────
    @property
    def name(self) -> str:
        if "name" in self._meta_fields:
            return self._meta_fields["name"]
        if self._instance is not None:
            return getattr(self._instance, "name", type(self._instance).__name__)
        return getattr(self._callable, "__name__", "unknown")

    @property
    def description(self) -> str:
        if "description" in self._meta_fields:
            return self._meta_fields["description"]
        if self._instance is not None:
            return getattr(self._instance, "description", "")
        return inspect.getdoc(self._callable) or ""

    def set_meta_fields(self, **fields: Any) -> None:
        self._meta_fields.update(fields)

    def get_schema(self) -> Dict[str, Any]:
        """Input/output JSON schema for GET /skills/{id}; the router called this but it did not exist (HTTP 500)."""
        getter = getattr(self._instance, "get_schema", None) if self._instance is not None else None
        if callable(getter):
            try:
                value = getter()
                if isinstance(value, dict):
                    return value
            except Exception:
                pass
        out: Dict[str, Any] = {"input": None, "output": None}
        for key, attrs in (("input", ("input_schema", "InputSchema")), ("output", ("output_schema", "OutputSchema"))):
            for attr in attrs:
                model = getattr(self._instance, attr, None) if self._instance is not None else None
                dump = getattr(model, "model_json_schema", None)
                if callable(dump):
                    try:
                        out[key] = dump()
                        break
                    except Exception:
                        continue
        if out["input"] is None and self._callable is not None:
            try:
                sig = inspect.signature(self._callable)
                out["input"] = {
                    "type": "object",
                    "properties": {n: {"required": p.default is inspect.Parameter.empty} for n, p in sig.parameters.items()},
                }
            except (TypeError, ValueError):
                pass
        return out

    # ── 校验与执行 ─────────────────────────────────────────────────────────
    def validate(self, params: Dict[str, Any]) -> bool:
        validator = getattr(self._instance, "validate", None) if self._instance else None
        if callable(validator):
            try:
                return bool(validator(params))
            except Exception:
                return False
        return isinstance(params, dict)

    async def execute(self, params: Dict[str, Any]) -> Any:
        target = None
        if self._instance is not None:
            target = getattr(self._instance, "execute", None)
        if target is None:
            target = self._callable
        if target is None:
            raise RuntimeError("SkillWrapper 没有可执行目标")

        if inspect.iscoroutinefunction(target):
            return await target(params)
        result = target(params)
        if inspect.isawaitable(result):
            return await result
        return result
