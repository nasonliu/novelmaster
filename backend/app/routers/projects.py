"""Project CRUD and export endpoints."""

from __future__ import annotations

import json
import uuid
from typing import Any
from urllib.parse import quote

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field

from app.database import delete_project, list_projects, load_project, save_project
from app.models.schemas import (
    BookLengthConfig,
    LiterarySchoolId,
    NarrativeConfig,
    OutputMode,
    ProjectState,
    VisualStyleLock,
)
from app.services.activity import activity_tracker
from app.services.av_handoff import compile_av_production_package
from app.services.exporter import export_json, export_markdown, export_storyboard_csv
from app.theory.presets import get_visual_style

router = APIRouter(prefix="/api/projects", tags=["projects"])


def get_project_or_404(project_id: str) -> ProjectState:
    raw = load_project(project_id)
    if not raw:
        raise HTTPException(status_code=404, detail=f"未找到项目：{project_id}")
    return ProjectState.model_validate(raw)


def persist_project(project: ProjectState) -> dict[str, Any]:
    return save_project(project.model_dump())


@router.get("")
async def get_all_projects() -> list[dict[str, Any]]:
    return list_projects()


class CreateProjectPayload(BaseModel):
    title: str = "新叙事企划"
    seed_idea: str = ""
    output_modes: list[OutputMode] = Field(default_factory=lambda: ["novel", "comic_drama"])
    literary_school_id: LiterarySchoolId = "mckee_cinema"
    visual_style_id: str = "guofeng_impasto"
    realism_dial: int = Field(default=3, ge=1, le=5)


@router.post("")
async def create_project(payload: CreateProjectPayload) -> dict[str, Any]:
    style = get_visual_style(payload.visual_style_id)
    proj = ProjectState(
        id=f"proj_{uuid.uuid4().hex[:8]}",
        title=payload.title.strip() or "新叙事企划",
        seed_idea=payload.seed_idea.strip(),
        output_modes=payload.output_modes or ["novel", "comic_drama"],
        literary_school_id=payload.literary_school_id,
        realism_dial=payload.realism_dial,
        visual_style_lock=VisualStyleLock(**style),
    )
    return persist_project(proj)


@router.get("/{project_id}")
async def get_project(project_id: str) -> dict[str, Any]:
    return get_project_or_404(project_id).model_dump()


class PatchProjectPayload(BaseModel):
    title: str | None = None
    seed_idea: str | None = None
    current_step: int | None = Field(default=None, ge=1, le=7)
    output_modes: list[OutputMode] | None = None
    literary_school_id: LiterarySchoolId | None = None
    realism_dial: int | None = Field(default=None, ge=1, le=5)
    visual_style_id: str | None = None
    narrative_config: NarrativeConfig | None = None
    book_length: BookLengthConfig | None = None


@router.patch("/{project_id}")
async def patch_project(project_id: str, payload: PatchProjectPayload) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    if payload.title is not None:
        proj.title = payload.title.strip() or proj.title
    if payload.seed_idea is not None:
        proj.seed_idea = payload.seed_idea
    if payload.current_step is not None:
        proj.current_step = payload.current_step
    if payload.output_modes is not None and payload.output_modes:
        proj.output_modes = payload.output_modes
    if payload.literary_school_id is not None:
        proj.literary_school_id = payload.literary_school_id
    if payload.realism_dial is not None:
        proj.realism_dial = payload.realism_dial
    if payload.visual_style_id is not None:
        proj.visual_style_lock = VisualStyleLock(**get_visual_style(payload.visual_style_id))
    if payload.narrative_config is not None:
        proj.narrative_config = payload.narrative_config
    if payload.book_length is not None:
        proj.book_length = payload.book_length
    return persist_project(proj)


@router.delete("/{project_id}")
async def remove_project(project_id: str) -> dict[str, Any]:
    deleted = delete_project(project_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"未找到项目：{project_id}")
    return {"deleted": True, "id": project_id}


@router.get("/{project_id}/activity")
async def get_project_activity(project_id: str) -> dict[str, Any]:
    return activity_tracker.get_snapshot(project_id)


@router.post("/{project_id}/activity/cancel")
async def cancel_project_activity(project_id: str) -> dict[str, Any]:
    return activity_tracker.cancel_run(project_id)


@router.get("/{project_id}/export")
async def export_project(
    project_id: str,
    format: str = Query(default="markdown", pattern="^(markdown|json|storyboard_csv|av_handoff)$"),
    scene_id: str | None = Query(default=None),
) -> Response:
    proj = get_project_or_404(project_id)
    safe_title = quote(proj.title or "novelmaster")

    if format == "markdown":
        content = export_markdown(proj).encode("utf-8")
        return Response(
            content=content,
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": f"attachment; filename*=UTF-8''{safe_title}.md"},
        )
    if format == "storyboard_csv":
        content = export_storyboard_csv(proj)
        return Response(
            content=content,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f"attachment; filename*=UTF-8''{safe_title}_storyboard.csv"},
        )
    if format == "av_handoff":
        payload = compile_av_production_package(proj, scene_id=scene_id)
        content = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        return Response(
            content=content,
            media_type="application/json; charset=utf-8",
            headers={"Content-Disposition": f"attachment; filename*=UTF-8''{safe_title}_av_handoff.json"},
        )
    content = export_json(proj).encode("utf-8")
    return Response(
        content=content,
        media_type="application/json; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{safe_title}.json"},
    )
