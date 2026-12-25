"""NovelMaster Literary-Editor MCP Server (mcp 2.x MCPServer).

Allows external Audio / Video / Storyboard Agents and coding harnesses to treat NovelMaster
as a dedicated literary editor, continuity & anti-slop ledger, global entity-variable store,
and structured A/V handoff provider.

Usage:
  uv run python -m app.mcp_server
  uv run python -m app.mcp_server --transport streamable-http --host 127.0.0.1 --port 8081
"""

from __future__ import annotations

import argparse
import json
from typing import Any

from mcp.server.mcpserver import MCPServer

from app.agents.critics import apply_critic_patches, review_scene_prose
from app.agents.renderer import generate_scene_deliverables
from app.database import init_db, list_projects as db_list_projects, load_project, save_project
from app.models.schemas import EntityTerm, OutputMode, ProjectState
from app.services.anti_slop import scan_ai_slop
from app.services.av_handoff import compile_av_production_package
from app.services.continuity import recompute_foreshadowing_alerts
from app.services.entities import (
    apply_entity_refactor,
    archive_deliverable_snapshot,
    preview_entity_refactor,
    sync_entity_glossary,
)
from app.services.exporter import export_markdown

init_db()

mcp = MCPServer(
    name="novelmaster",
    instructions=(
        "NovelMaster 专职文学编辑与漫剧交接 MCP Server：提供项目管理、章节读写与手写锁保护、"
        "专有名词变量表全局重构（Rename Symbol）、按章连续性状态与伏笔到期账本、"
        "去 AI 味扫描，以及面向下游 TTS / 生图 / I2V 视频工作流的 AV Handoff 结构化资产包。"
    ),
)


def _load_proj(project_id: str) -> ProjectState:
    raw = load_project(project_id)
    if not raw:
        raise ValueError(f"未找到项目：{project_id}")
    return ProjectState.model_validate(raw)


def _save_proj(project: ProjectState) -> None:
    save_project(project.model_dump())


def _get_scene(project: ProjectState, scene_id: str):
    sc = next((s for s in project.scene_cards if s.id == scene_id), None)
    if not sc:
        raise ValueError(f"未找到场景：{scene_id}")
    return sc


def _dump(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2)


# ---------------- MCP Resources ---------------- #

@mcp.resource("novelmaster://projects")
def res_projects() -> str:
    """List all projects in NovelMaster."""
    return _dump(db_list_projects())


@mcp.resource("novelmaster://project/{project_id}/bible")
def res_project_bible(project_id: str) -> str:
    """Full literary & comic-drama bible in Markdown."""
    return export_markdown(_load_proj(project_id))


@mcp.resource("novelmaster://project/{project_id}/entities")
def res_project_entities(project_id: str) -> str:
    """Synchronized proper-noun variable glossary with stable entity_ids."""
    proj = _load_proj(project_id)
    sync_entity_glossary(proj)
    return _dump([e.model_dump() for e in proj.entity_glossary])


@mcp.resource("novelmaster://project/{project_id}/av-handoff")
def res_project_av_handoff(project_id: str) -> str:
    """Structured A/V production package (entity_registry, visual_assets, audio_tracks, video_shots)."""
    return _dump(compile_av_production_package(_load_proj(project_id)))


# ---------------- MCP Tools ---------------- #

@mcp.tool()
def list_projects() -> str:
    """列出 NovelMaster 中所有创作企划摘要（project_id、标题、章数、角色数）。"""
    return _dump(db_list_projects())


@mcp.tool()
def get_project_overview(project_id: str) -> str:
    """读取项目总览：流派、体量配置、世界观规则、角色列表、主线章节与文风配置。"""
    proj = _load_proj(project_id)
    sync_entity_glossary(proj)
    sacred = sorted(
        [s for s in proj.scene_cards if (s.worldline_status or "sacred") == "sacred"],
        key=lambda s: s.discourse_order,
    )
    return _dump(
        {
            "id": proj.id,
            "title": proj.title,
            "literary_school_id": proj.literary_school_id,
            "output_modes": proj.output_modes,
            "book_length": proj.book_length.model_dump(),
            "visual_style_lock": proj.visual_style_lock.model_dump(),
            "prose_style_profile": proj.prose_style_profile.model_dump(),
            "characters": [{"id": c.id, "name": c.name, "archetype": c.archetype} for c in proj.characters],
            "scenes": [
                {
                    "id": s.id,
                    "chapter_order": s.discourse_order,
                    "title": s.title,
                    "has_prose": bool(proj.deliverables_by_scene.get(s.id) and proj.deliverables_by_scene[s.id].novel_prose),
                    "shot_count": len(proj.deliverables_by_scene[s.id].shots) if s.id in proj.deliverables_by_scene else 0,
                    "manual_locked": proj.deliverables_by_scene[s.id].manual_locked if s.id in proj.deliverables_by_scene else False,
                }
                for s in sacred
            ],
            "entity_count": len(proj.entity_glossary),
        }
    )


@mcp.tool()
def get_chapter_deliverable(project_id: str, scene_id: str) -> str:
    """读取指定章节的小说正文、剧本、分镜、手写锁状态与版本快照元信息。"""
    proj = _load_proj(project_id)
    _get_scene(proj, scene_id)
    deliv = proj.deliverables_by_scene.get(scene_id)
    if not deliv:
        return _dump({"scene_id": scene_id, "exists": False})
    return _dump(deliv.model_dump())


@mcp.tool()
def get_av_production_package(project_id: str, scene_id: str = "") -> str:
    """导出面向下游 TTS / 生图 / 视频 Agent 的结构化 AV Handoff 包（含稳定 entity_id 与 audio_tracks / video_shots）。"""
    proj = _load_proj(project_id)
    return _dump(compile_av_production_package(proj, scene_id=scene_id.strip() or None))


@mcp.tool()
def list_entities(project_id: str, category: str = "") -> str:
    """查看并自动同步专有名词变量表（可按 character / location / prop / term / faction 过滤）。"""
    proj = _load_proj(project_id)
    sync_entity_glossary(proj)
    items = proj.entity_glossary
    if category.strip():
        items = [e for e in items if e.category == category.strip()]
    return _dump([e.model_dump() for e in items])


@mcp.tool()
def upsert_entity(
    project_id: str,
    canonical_name: str,
    category: str = "term",
    entity_id: str = "",
    aliases: list[str] | None = None,
    en_name: str = "",
    visual_anchor_en: str = "",
    voice_profile_id: str = "",
    description: str = "",
) -> str:
    """新增或更新专有名词变量（含配音音色 voice_profile_id、英文名与视觉锚点）。"""
    proj = _load_proj(project_id)
    sync_entity_glossary(proj)
    target = next((e for e in proj.entity_glossary if entity_id and e.id == entity_id), None)
    if target is None:
        target = next((e for e in proj.entity_glossary if e.canonical_name == canonical_name.strip()), None)

    if target:
        target.canonical_name = canonical_name.strip()
        target.category = category.strip()  # type: ignore[assignment]
        if aliases is not None:
            target.aliases = [a.strip() for a in aliases if a.strip()]
        if en_name:
            target.en_name = en_name.strip()
        if visual_anchor_en:
            target.visual_anchor_en = visual_anchor_en.strip()
        if voice_profile_id:
            target.voice_profile_id = voice_profile_id.strip()
        if description:
            target.description = description.strip()
        action = "updated"
    else:
        target = EntityTerm(
            id=entity_id.strip() or "",
            category=category.strip(),  # type: ignore[arg-type]
            canonical_name=canonical_name.strip(),
            aliases=[a.strip() for a in (aliases or []) if a.strip()],
            en_name=en_name.strip(),
            visual_anchor_en=visual_anchor_en.strip(),
            voice_profile_id=voice_profile_id.strip(),
            description=description.strip(),
        )
        proj.entity_glossary.append(target)
        action = "created"

    _save_proj(proj)
    return _dump({"action": action, "entity": target.model_dump()})


@mcp.tool()
def refactor_entity_name(
    project_id: str,
    entity_id: str,
    new_name: str,
    dry_run: bool = True,
    new_en_name: str = "",
    scopes: list[str] | None = None,
) -> str:
    """专有名词全局改名重构（类似 IDE Rename Symbol）。默认 dry_run=True 仅预检影响范围与冲突警告；设为 False 执行全局同步并自动保存快照。"""
    proj = _load_proj(project_id)
    en_opt = new_en_name.strip() or None
    if dry_run:
        return _dump(
            preview_entity_refactor(proj, entity_id, new_name, new_en_name=en_opt, scopes=scopes)
        )
    report = apply_entity_refactor(proj, entity_id, new_name, new_en_name=en_opt, scopes=scopes)
    _save_proj(proj)
    return _dump(report)


@mcp.tool()
def get_continuity_ledger(project_id: str, current_chapter_order: int = 0) -> str:
    """获取按章演化的角色状态快照时间线与伏笔到期/逾期预警账本。"""
    proj = _load_proj(project_id)
    alerts = recompute_foreshadowing_alerts(
        proj,
        current_chapter_order=current_chapter_order if current_chapter_order > 0 else None,
    )
    return _dump(
        {
            "character_states": [s.model_dump() for s in sorted(proj.character_states, key=lambda x: x.chapter_order)],
            "foreshadowing_alerts": alerts,
        }
    )


@mcp.tool()
def update_foreshadowing_status(
    project_id: str,
    foreshadowing_id: str,
    status: str,
    due_chapter: int = 0,
    payoff_note: str = "",
) -> str:
    """更新指定伏笔的状态（planted / reinforced / paid_off / overdue）、到期章与回收备注。"""
    proj = _load_proj(project_id)
    target = next((f for f in proj.foreshadowing if f.id == foreshadowing_id), None)
    if not target:
        raise ValueError(f"未找到伏笔：{foreshadowing_id}")
    if status not in ("planted", "reinforced", "paid_off", "overdue"):
        raise ValueError("status 必须是 planted / reinforced / paid_off / overdue 之一。")
    target.status = status  # type: ignore[assignment]
    if due_chapter > 0:
        target.due_chapter = due_chapter
    if payoff_note.strip():
        target.payoff_note = payoff_note.strip()
    alerts = recompute_foreshadowing_alerts(proj)
    _save_proj(proj)
    return _dump({"foreshadowing": target.model_dump(), "alerts": alerts})


@mcp.tool()
def scan_chapter_anti_slop(project_id: str, scene_id: str) -> str:
    """扫描指定章节正文中的 AI 套话黑名单命中与已改名专名旧名残留。"""
    proj = _load_proj(project_id)
    _get_scene(proj, scene_id)
    deliv = proj.deliverables_by_scene.get(scene_id)
    if not deliv or not deliv.novel_prose:
        return _dump({"scene_id": scene_id, "total_hits": 0, "slop_score": 0, "hits": [], "former_name_leaks": []})
    sync_entity_glossary(proj)
    report = scan_ai_slop(
        deliv.novel_prose,
        extra_banned=proj.prose_style_profile.banned_phrases,
        entity_glossary=proj.entity_glossary,
    )
    return _dump({"scene_id": scene_id, **report})


@mcp.tool()
async def generate_chapter_literary(
    project_id: str,
    scene_id: str,
    modes: list[str] | None = None,
    style_instruction: str = "",
) -> str:
    """生成指定章节的小说正文、剧本与/或 AI 漫剧分镜提示词（自动注入文风 DNA、连续性账本与专名变量表）。"""
    proj = _load_proj(project_id)
    scene = _get_scene(proj, scene_id)
    takes = proj.takes_by_scene.get(scene_id) or []
    active_take_id = proj.active_take_by_scene.get(scene_id)
    take = next((t for t in takes if t.id == active_take_id), takes[-1] if takes else None)
    valid_modes: list[OutputMode] = [
        m for m in (modes or proj.output_modes or ["novel", "screenplay", "comic_drama"])
        if m in ("novel", "screenplay", "comic_drama")
    ]  # type: ignore[assignment]
    deliv = await generate_scene_deliverables(
        proj,
        scene,
        take,
        modes=valid_modes or ["novel"],
        style_instruction=style_instruction,
    )
    proj.deliverables_by_scene[scene_id] = deliv
    scene.outdated = False
    _save_proj(proj)
    return _dump(deliv.model_dump())


@mcp.tool()
def save_manual_chapter_edit(
    project_id: str,
    scene_id: str,
    novel_prose: str = "",
    screenplay_text: str = "",
    manual_locked: bool | None = None,
    summary: str = "MCP 手动修订",
) -> str:
    """保存人工/外部编辑修订的正文或剧本，自动归档旧版本快照并可选锁定防 AI 覆盖。"""
    proj = _load_proj(project_id)
    _get_scene(proj, scene_id)
    deliv = proj.deliverables_by_scene.get(scene_id)
    if not deliv:
        raise ValueError("该章节尚未生成交付物，请先调用 generate_chapter_literary。")
    archive_deliverable_snapshot(deliv, "manual_edit", summary)
    if novel_prose:
        deliv.novel_prose = novel_prose
        deliv.novel_word_count = len(novel_prose.replace("\n", "").replace(" ", ""))
        deliv.manual_edited = True
    if screenplay_text:
        deliv.screenplay_text = screenplay_text
        deliv.manual_edited = True
    if manual_locked is not None:
        deliv.manual_locked = manual_locked
    _save_proj(proj)
    return _dump({"scene_id": scene_id, "novel_word_count": deliv.novel_word_count, "manual_locked": deliv.manual_locked, "revisions_count": len(deliv.revisions)})


@mcp.tool()
async def review_and_patch_chapter(
    project_id: str,
    scene_id: str,
    apply_patch: bool = False,
) -> str:
    """运行四维文学批评评审团（含去 AI 味扫描）；apply_patch=True 时若开启手写锁则写入候选 Diff 稿，不覆盖原稿。"""
    proj = _load_proj(project_id)
    scene = _get_scene(proj, scene_id)
    deliv = proj.deliverables_by_scene.get(scene_id)
    if not deliv or not deliv.novel_prose:
        raise ValueError("请先生成章节正文后再审稿。")
    critics, used_demo = await review_scene_prose(proj, scene, deliv.novel_prose)
    deliv.critics = critics
    patched_to_candidate = False
    if apply_patch:
        patched, _ = await apply_critic_patches(proj, scene, deliv.novel_prose, critics)
        if deliv.manual_locked:
            deliv.pending_candidate_prose = patched
            deliv.pending_candidate_label = "批评院定向精修候选稿"
            patched_to_candidate = True
        else:
            archive_deliverable_snapshot(deliv, "ai_patch", "MCP 批评院定向精修")
            deliv.novel_prose = patched
            deliv.novel_word_count = len(patched.replace("\n", "").replace(" ", ""))
    _save_proj(proj)
    return _dump(
        {
            "scene_id": scene_id,
            "critics": [c.model_dump() for c in critics],
            "apply_patch": apply_patch,
            "patched_to_candidate": patched_to_candidate,
            "novel_word_count": deliv.novel_word_count,
            "used_demo": used_demo,
        }
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="NovelMaster Literary-Editor MCP Server")
    parser.add_argument("--transport", choices=["stdio", "streamable-http", "sse"], default="stdio")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8081)
    args = parser.parse_args()
    if args.transport == "stdio":
        mcp.run(transport="stdio")
    else:
        mcp.run(transport=args.transport, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
