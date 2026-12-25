"""Step 1-7 Studio workflow endpoints including Fog-of-War Theater SSE streaming."""

from __future__ import annotations

import json
import uuid
from typing import Any

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.agents.brainstorm import fuse_logline_options, generate_logline_options
from app.agents.characters import generate_characters, tune_character_sliders
from app.agents.critics import apply_critic_patches, review_scene_prose
from app.agents.plotter import (
    analyze_pacing_issues,
    apply_pacing_fix,
    expand_worldline_chapters,
    generate_plot_board,
)
from app.agents.renderer import (
    expand_novel_chapter_prose,
    generate_scene_deliverables,
    rewrite_selection_prose,
)
from app.agents.structure import generate_narrative_structure, reorder_discourse_units
from app.agents.theater import (
    create_new_take,
    ensure_scene_take,
    inject_intervention_and_react,
    resolve_rebellion,
    stream_scene_improv,
    suggest_complications,
)
from app.agents.worldbuilder import generate_world_and_visual_assets
from app.database import list_research_files, save_research_file
from app.models.schemas import (
    CharacterChapterState,
    EntityCategory,
    EntityTerm,
    EpistemicFact,
    ForeshadowingItem,
    LiterarySchoolId,
    NarrativeConfig,
    OutputMode,
    ProseStyleProfile,
    SceneCard,
    TraitSliders,
    VisualStyleLock,
    WorldlineEdge,
)
from app.research.collector import extract_uploaded_file
from app.research.transmuter import lock_transmutation_choice, run_research_pipeline
from app.routers.projects import get_project_or_404, persist_project
from app.services.anti_slop import analyze_style_sample, clean_ai_slop_prose, scan_ai_slop
from app.services.continuity import extract_chapter_continuity, recompute_foreshadowing_alerts
from app.services.entities import (
    apply_entity_refactor,
    archive_deliverable_snapshot,
    preview_entity_refactor,
    sync_entity_glossary,
)
from app.theory.presets import get_visual_style

router = APIRouter(prefix="/api/projects/{project_id}", tags=["studio"])


def _get_scene_or_404(proj, scene_id: str):
    scene = next((s for s in proj.scene_cards if s.id == scene_id), None)
    if not scene:
        raise HTTPException(status_code=404, detail=f"未找到场景：{scene_id}")
    return scene


# ---------------- Step 1 ---------------- #

class Step1BrainstormPayload(BaseModel):
    seed_idea: str = ""
    output_modes: list[OutputMode] | None = None
    literary_school_id: LiterarySchoolId | None = None
    visual_style_id: str | None = None


@router.post("/step1/brainstorm")
async def step1_brainstorm(project_id: str, payload: Step1BrainstormPayload) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    if payload.seed_idea.strip():
        proj.seed_idea = payload.seed_idea.strip()
    if payload.output_modes:
        proj.output_modes = payload.output_modes
    if payload.literary_school_id:
        proj.literary_school_id = payload.literary_school_id
    if payload.visual_style_id:
        proj.visual_style_lock = VisualStyleLock(**get_visual_style(payload.visual_style_id))

    options, used_demo = await generate_logline_options(proj, proj.seed_idea)
    proj.logline_options = options
    proj.last_engine_mode = "demo" if used_demo else "live"
    return {"project": persist_project(proj), "used_demo": used_demo}


class Step1FusePayload(BaseModel):
    option_a_id: str
    option_b_id: str
    user_note: str = ""


@router.post("/step1/fuse")
async def step1_fuse(project_id: str, payload: Step1FusePayload) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    opt_a = next((o for o in proj.logline_options if o.id == payload.option_a_id), None)
    opt_b = next((o for o in proj.logline_options if o.id == payload.option_b_id), None)
    if not opt_a or not opt_b:
        raise HTTPException(status_code=400, detail="请从当前提案卡中选择两张有效卡片进行融合。")

    fused, used_demo = await fuse_logline_options(proj, opt_a, opt_b, payload.user_note)
    proj.logline_options.insert(0, fused)
    proj.selected_logline = fused
    proj.title = fused.title
    proj.last_engine_mode = "demo" if used_demo else "live"
    return {"project": persist_project(proj), "fused": fused.model_dump(), "used_demo": used_demo}


class Step1SelectPayload(BaseModel):
    option_id: str


@router.post("/step1/select")
async def step1_select(project_id: str, payload: Step1SelectPayload) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    chosen = next((o for o in proj.logline_options if o.id == payload.option_id), None)
    if not chosen:
        raise HTTPException(status_code=404, detail="未找到指定提案卡。")
    proj.selected_logline = chosen
    proj.title = chosen.title
    proj.current_step = max(proj.current_step, 2)
    return {"project": persist_project(proj)}


# ---------------- Step 2 ---------------- #

class Step2GeneratePayload(BaseModel):
    narrative_config: NarrativeConfig | None = None


@router.post("/step2/generate")
async def step2_generate(project_id: str, payload: Step2GeneratePayload) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    if payload.narrative_config:
        proj.narrative_config = payload.narrative_config
    fabula, discourse, used_demo = await generate_narrative_structure(proj)
    proj.fabula_events = fabula
    proj.discourse_units = discourse
    proj.current_step = max(proj.current_step, 2)
    proj.last_engine_mode = "demo" if used_demo else "live"
    return {"project": persist_project(proj), "used_demo": used_demo}


class Step2ReorderPayload(BaseModel):
    ordered_ids: list[str]


@router.put("/step2/reorder")
async def step2_reorder(project_id: str, payload: Step2ReorderPayload) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    reorder_discourse_units(proj, payload.ordered_ids)
    return {"project": persist_project(proj)}


# ---------------- Step 3 ---------------- #

@router.post("/step3/generate")
async def step3_generate(project_id: str) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    rules, scenes, props, used_demo_w = await generate_world_and_visual_assets(proj)
    dossiers, used_demo_r = await run_research_pipeline(proj)
    proj.world_rules = rules
    proj.scene_assets = scenes
    proj.prop_assets = props
    proj.research_dossiers = dossiers
    proj.current_step = max(proj.current_step, 3)
    proj.last_engine_mode = "demo" if (used_demo_w or used_demo_r) else "live"
    return {"project": persist_project(proj), "used_demo": used_demo_w or used_demo_r}


@router.post("/research/upload")
async def upload_research_file(project_id: str, file: UploadFile = File(...)) -> dict[str, Any]:
    get_project_or_404(project_id)
    raw = await file.read()
    if len(raw) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="单个参考资料不能超过 10MB。")
    filename = file.filename or "reference.txt"
    if not filename.lower().endswith((".txt", ".md", ".pdf")):
        raise HTTPException(status_code=400, detail="当前支持 .txt、.md 与 .pdf 格式资料。")
    text = extract_uploaded_file(filename, raw)
    if not text.strip():
        raise HTTPException(status_code=400, detail="未能从文件中提取有效文本。")
    meta = save_research_file(
        file_id=f"rf_{uuid.uuid4().hex[:8]}",
        project_id=project_id,
        filename=filename,
        content_text=text,
        size_bytes=len(raw),
    )
    return {"file": meta}


@router.get("/research/files")
async def get_research_files(project_id: str) -> list[dict[str, Any]]:
    get_project_or_404(project_id)
    return list_research_files(project_id, include_content=False)


class Step3ResearchRunPayload(BaseModel):
    topic: str = ""
    realism_dial: int | None = Field(default=None, ge=1, le=5)


@router.post("/step3/research/run")
async def step3_research_run(project_id: str, payload: Step3ResearchRunPayload) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    if payload.realism_dial is not None:
        proj.realism_dial = payload.realism_dial
    dossiers, used_demo = await run_research_pipeline(proj, topic=payload.topic)
    if payload.topic.strip():
        proj.research_dossiers = dossiers + proj.research_dossiers
    else:
        proj.research_dossiers = dossiers
    proj.last_engine_mode = "demo" if used_demo else "live"
    return {"project": persist_project(proj), "used_demo": used_demo}


class Step3SelectDossierPayload(BaseModel):
    option_id: str


@router.post("/step3/dossier/{dossier_id}/select")
async def step3_select_dossier(
    project_id: str, dossier_id: str, payload: Step3SelectDossierPayload
) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    try:
        updated = lock_transmutation_choice(proj, dossier_id, payload.option_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"project": persist_project(proj), "dossier": updated.model_dump()}


# ---------------- Step 4 ---------------- #

@router.post("/step4/generate")
async def step4_generate(project_id: str) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    chars, used_demo = await generate_characters(proj)
    proj.characters = chars
    proj.current_step = max(proj.current_step, 4)
    proj.last_engine_mode = "demo" if used_demo else "live"
    return {"project": persist_project(proj), "used_demo": used_demo}


class Step4TunePayload(BaseModel):
    trait_sliders: TraitSliders


@router.post("/step4/character/{char_id}/tune")
async def step4_tune_character(
    project_id: str, char_id: str, payload: Step4TunePayload
) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    idx = next((i for i, c in enumerate(proj.characters) if c.id == char_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="未找到指定角色。")
    updated, used_demo = await tune_character_sliders(proj, proj.characters[idx], payload.trait_sliders)
    proj.characters[idx] = updated
    proj.last_engine_mode = "demo" if used_demo else "live"
    return {"project": persist_project(proj), "character": updated.model_dump(), "used_demo": used_demo}


# ---------------- Step 5 ---------------- #

@router.post("/step5/generate")
async def step5_generate(project_id: str) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    cards, fs, facts, edges, used_demo = await generate_plot_board(proj)
    proj.scene_cards = cards
    proj.foreshadowing = fs
    proj.epistemic_facts = facts
    proj.worldline_edges = edges
    proj.current_step = max(proj.current_step, 5)
    proj.last_engine_mode = "demo" if used_demo else "live"
    issues = analyze_pacing_issues(proj)
    return {
        "project": persist_project(proj),
        "issues": [i.model_dump() for i in issues],
        "used_demo": used_demo,
    }


class Step5OptimizePayload(BaseModel):
    fix_action: str | None = None
    target_scene_id: str | None = None


@router.post("/step5/optimize")
async def step5_optimize(project_id: str, payload: Step5OptimizePayload) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    message = ""
    if payload.fix_action:
        message = apply_pacing_fix(proj, payload.fix_action, payload.target_scene_id)
        persist_project(proj)
    issues = analyze_pacing_issues(proj)
    return {
        "project": proj.model_dump(),
        "issues": [i.model_dump() for i in issues],
        "message": message or f"诊断完成：发现 {len(issues)} 条节奏与结构建议。",
    }


class Step5EpistemicPayload(BaseModel):
    epistemic_facts: list[EpistemicFact]


@router.put("/step5/epistemic")
async def step5_update_epistemic(project_id: str, payload: Step5EpistemicPayload) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    proj.epistemic_facts = payload.epistemic_facts
    return {"project": persist_project(proj)}


# ---------------- TVA Worldline Graph ---------------- #

class WorldlineGraphPayload(BaseModel):
    scene_cards: list[SceneCard]
    worldline_edges: list[WorldlineEdge]
    sync_order_by_x: bool = False


@router.put("/worldline/graph")
async def worldline_save_graph(project_id: str, payload: WorldlineGraphPayload) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    old_by_id = {c.id: c for c in proj.scene_cards}

    for sc in payload.scene_cards:
        old = old_by_id.get(sc.id)
        if old and sc.id in proj.deliverables_by_scene:
            plot_changed = (
                old.title != sc.title
                or old.given_circumstances != sc.given_circumstances
                or old.inciting_pressure != sc.inciting_pressure
                or old.value_start != sc.value_start
                or old.value_end != sc.value_end
                or old.pov_character_id != sc.pov_character_id
            )
            if plot_changed:
                sc.outdated = True

    if payload.sync_order_by_x:
        sacred = [c for c in payload.scene_cards if c.worldline_status == "sacred"]
        sacred.sort(key=lambda c: (c.graph_x if c.graph_x is not None else c.discourse_order * 290.0))
        for idx, c in enumerate(sacred, start=1):
            c.discourse_order = idx

    proj.scene_cards = payload.scene_cards
    proj.worldline_edges = payload.worldline_edges
    return {"project": persist_project(proj)}


class WorldlineNodeAddPayload(BaseModel):
    title: str
    strand: str = "A线"
    after_scene_id: str = ""
    given_circumstances: str = ""
    inciting_pressure: str = ""
    graph_x: float | None = None
    graph_y: float | None = None


@router.post("/worldline/node")
async def worldline_add_node(project_id: str, payload: WorldlineNodeAddPayload) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    sacred = sorted([c for c in proj.scene_cards if c.worldline_status == "sacred"], key=lambda c: c.discourse_order)
    after = next((c for c in sacred if c.id == payload.after_scene_id), sacred[-1] if sacred else None)

    new_id = f"scene_{uuid.uuid4().hex[:6]}"
    insert_order = (after.discourse_order + 1) if after else 1
    for c in sacred:
        if c.discourse_order >= insert_order:
            c.discourse_order += 1

    new_x = payload.graph_x if payload.graph_x is not None else ((after.graph_x + 260.0) if (after and after.graph_x is not None) else 80.0 + len(sacred) * 290.0)
    new_y = payload.graph_y if payload.graph_y is not None else (after.graph_y if (after and after.graph_y is not None) else 150.0)

    new_scene = SceneCard(
        id=new_id,
        discourse_order=insert_order,
        title=payload.title.strip() or f"新增场次 {insert_order}",
        strand=payload.strand or "A线",
        location_asset_id=proj.scene_assets[0].id if proj.scene_assets else "",
        pov_character_id=proj.characters[0].id if proj.characters else "",
        participant_ids=[c.id for c in proj.characters[:2]],
        scene_tier="A",
        value_axis="信任 ↔ 猜忌",
        value_start="+",
        value_end="-",
        tension_score=6,
        duration_mode="scene",
        given_circumstances=payload.given_circumstances.strip() or "新插入的时间线节点，待细化规定情境。",
        inciting_pressure=payload.inciting_pressure.strip() or "突发阻碍改变原本进程。",
        attached_dossier_ids=[d.id for d in proj.research_dossiers[:1]],
        graph_x=new_x,
        graph_y=new_y,
        worldline_status="sacred",
        parent_scene_id=after.id if after else "",
    )
    proj.scene_cards.append(new_scene)

    if after:
        # Splice causal edge if inserted between after -> old_next
        spliced = False
        for edge in proj.worldline_edges:
            if edge.edge_type == "causal" and edge.source_id == after.id:
                old_target = edge.target_id
                edge.target_id = new_id
                proj.worldline_edges.append(
                    WorldlineEdge(source_id=new_id, target_id=old_target, edge_type="causal", label="主线推进")
                )
                spliced = True
                break
        if not spliced:
            proj.worldline_edges.append(
                WorldlineEdge(source_id=after.id, target_id=new_id, edge_type="causal", label="主线推进")
            )

    return {"project": persist_project(proj), "scene": new_scene.model_dump()}


class WorldlineForkPayload(BaseModel):
    source_scene_id: str
    branch_idea: str = ""


@router.post("/worldline/fork")
async def worldline_fork_branch(project_id: str, payload: WorldlineForkPayload) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    src = _get_scene_or_404(proj, payload.source_scene_id)
    idea = payload.branch_idea.strip() or f"若在「{src.title}」做出相反抉择，隐秘线索提前曝光。"
    br_id = f"branch_{uuid.uuid4().hex[:6]}"
    branch_scene = SceneCard(
        id=br_id,
        discourse_order=src.discourse_order + 1,
        title=f"分叉线 · {idea[:16]}",
        strand="Nexus分叉",
        location_asset_id=src.location_asset_id,
        pov_character_id=src.pov_character_id,
        participant_ids=list(src.participant_ids),
        scene_tier="S",
        value_axis=src.value_axis,
        value_start=src.value_end,
        value_end=src.value_start,
        tension_score=min(10, src.tension_score + 1),
        duration_mode="scene",
        given_circumstances=idea,
        inciting_pressure="分叉节点触发的连锁蝴蝶效应，逼出全新走向。",
        attached_dossier_ids=list(src.attached_dossier_ids),
        graph_x=(src.graph_x if src.graph_x is not None else 120.0) + 250.0,
        graph_y=(src.graph_y if src.graph_y is not None else 160.0) + 175.0,
        worldline_status="branch",
        parent_scene_id=src.id,
    )
    proj.scene_cards.append(branch_scene)
    proj.worldline_edges.append(
        WorldlineEdge(
            source_id=src.id,
            target_id=br_id,
            edge_type="branch",
            label="Nexus分叉",
        )
    )
    return {"project": persist_project(proj), "scene": branch_scene.model_dump()}


@router.post("/worldline/adopt/{scene_id}")
async def worldline_adopt_branch(project_id: str, scene_id: str) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    branch = _get_scene_or_404(proj, scene_id)
    if branch.worldline_status == "sacred":
        return {"project": proj.model_dump(), "message": "该节点已位于主时间线上。"}

    parent_id = branch.parent_scene_id
    # Prune old sacred successor edge from parent if any
    if parent_id:
        for edge in proj.worldline_edges:
            if edge.source_id == parent_id and edge.target_id != branch.id and edge.edge_type == "causal":
                old_next = next((c for c in proj.scene_cards if c.id == edge.target_id), None)
                if old_next and old_next.worldline_status == "sacred":
                    old_next.worldline_status = "pruned"
                edge.edge_type = "branch"
                edge.label = "已剪枝支线"
            if edge.source_id == parent_id and edge.target_id == branch.id:
                edge.edge_type = "causal"
                edge.label = "已采纳主线"

    branch.worldline_status = "sacred"
    branch.strand = "A线"
    # Re-number sacred timeline by discourse_order then graph_x
    sacred = [c for c in proj.scene_cards if c.worldline_status == "sacred"]
    sacred.sort(key=lambda c: (c.graph_x if c.graph_x is not None else c.discourse_order * 290.0))
    for idx, c in enumerate(sacred, start=1):
        c.discourse_order = idx
    return {"project": persist_project(proj), "message": f"已将「{branch.title}」升格为神圣主时间线！"}


class WorldlineExpandPayload(BaseModel):
    add_count: int = Field(default=4, ge=2, le=8)


@router.post("/worldline/expand")
async def worldline_expand(project_id: str, payload: WorldlineExpandPayload) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    new_cards, _new_edges, used_demo = await expand_worldline_chapters(proj, add_count=payload.add_count)
    proj.last_engine_mode = "demo" if used_demo else "live"
    return {
        "project": persist_project(proj),
        "added_count": len(new_cards),
        "used_demo": used_demo,
    }


@router.delete("/worldline/node/{scene_id}")
async def worldline_delete_node(project_id: str, scene_id: str) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    target = _get_scene_or_404(proj, scene_id)
    sacred_count = sum(1 for c in proj.scene_cards if c.worldline_status == "sacred")
    if target.worldline_status == "sacred" and sacred_count <= 1:
        raise HTTPException(status_code=400, detail="主时间线至少需保留 1 个场景节点。")
    proj.scene_cards = [c for c in proj.scene_cards if c.id != scene_id]
    proj.worldline_edges = [e for e in proj.worldline_edges if e.source_id != scene_id and e.target_id != scene_id]
    sacred = sorted([c for c in proj.scene_cards if c.worldline_status == "sacred"], key=lambda c: c.discourse_order)
    for idx, c in enumerate(sacred, start=1):
        c.discourse_order = idx
    return {"project": persist_project(proj)}


# ---------------- Prose Style Calibration (Chapter-1 Gate) ---------------- #

@router.put("/style")
async def update_prose_style(project_id: str, payload: ProseStyleProfile) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    proj.prose_style_profile = payload
    return {"project": persist_project(proj)}


class StyleLockPayload(BaseModel):
    scene_id: str


@router.post("/style/lock")
async def lock_prose_style(project_id: str, payload: StyleLockPayload) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    deliv = proj.deliverables_by_scene.get(payload.scene_id)
    if not deliv or not deliv.novel_prose.strip():
        raise HTTPException(status_code=400, detail="请先生成本章节小说试读正文，再锁定全书文风 DNA。")
    proj.prose_style_profile.locked = True
    proj.prose_style_profile.calibrated_scene_id = payload.scene_id
    proj.prose_style_profile.style_anchor_excerpt = deliv.novel_prose.strip()[:280]
    return {"project": persist_project(proj)}


@router.post("/style/unlock")
async def unlock_prose_style(project_id: str) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    proj.prose_style_profile.locked = False
    return {"project": persist_project(proj)}


# ---------------- Step 6 Theater ---------------- #

class TakeCreatePayload(BaseModel):
    mood_directive: str = "克制试探、暗流涌动"


@router.post("/scenes/{scene_id}/theater/take")
async def theater_create_take(
    project_id: str, scene_id: str, payload: TakeCreatePayload
) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    _get_scene_or_404(proj, scene_id)
    take = create_new_take(proj, scene_id, payload.mood_directive)
    proj.current_step = max(proj.current_step, 6)
    return {"project": persist_project(proj), "take": take.model_dump()}


class TakeActivePayload(BaseModel):
    take_id: str


@router.put("/scenes/{scene_id}/theater/active")
async def theater_set_active(
    project_id: str, scene_id: str, payload: TakeActivePayload
) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    takes = proj.takes_by_scene.get(scene_id, [])
    if not any(t.id == payload.take_id for t in takes):
        raise HTTPException(status_code=404, detail="未找到指定 Take。")
    proj.active_take_by_scene[scene_id] = payload.take_id
    return {"project": persist_project(proj)}


class TheaterStreamPayload(BaseModel):
    take_id: str | None = None
    mood_directive: str = "克制试探、暗流涌动"
    max_turns: int = Field(default=5, ge=2, le=10)


@router.post("/scenes/{scene_id}/theater/stream")
async def theater_stream(
    project_id: str, scene_id: str, payload: TheaterStreamPayload
) -> StreamingResponse:
    proj = get_project_or_404(project_id)
    scene = _get_scene_or_404(proj, scene_id)
    if payload.take_id:
        takes = proj.takes_by_scene.setdefault(scene_id, [])
        take = next((t for t in takes if t.id == payload.take_id), None)
        if not take:
            take = create_new_take(proj, scene_id, payload.mood_directive)
        else:
            proj.active_take_by_scene[scene_id] = take.id
            if payload.mood_directive:
                take.mood_directive = payload.mood_directive
    else:
        take = ensure_scene_take(proj, scene_id, payload.mood_directive)

    proj.current_step = max(proj.current_step, 6)

    async def event_generator():
        try:
            async for evt in stream_scene_improv(proj, scene, take, max_turns=payload.max_turns):
                yield f"event: {evt['event']}\ndata: {json.dumps(evt['data'], ensure_ascii=False)}\n\n"
            persist_project(proj)
        except Exception as exc:
            yield f"event: error\ndata: {json.dumps({'message': str(exc)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/scenes/{scene_id}/theater/complications")
async def theater_complications(project_id: str, scene_id: str) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    scene = _get_scene_or_404(proj, scene_id)
    take = ensure_scene_take(proj, scene_id)
    cards = await suggest_complications(proj, scene, take)
    return {"cards": cards}


class TheaterIntervenePayload(BaseModel):
    kind: str = Field(pattern="^(director_event|director_whisper|human_cameo)$")
    content: str
    target_character_id: str | None = None
    speaker_id: str | None = None


@router.post("/scenes/{scene_id}/theater/intervene")
async def theater_intervene(
    project_id: str, scene_id: str, payload: TheaterIntervenePayload
) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    scene = _get_scene_or_404(proj, scene_id)
    take = ensure_scene_take(proj, scene_id)
    added = await inject_intervention_and_react(
        proj,
        scene,
        take,
        kind=payload.kind,
        content=payload.content.strip(),
        target_character_id=payload.target_character_id,
        speaker_id=payload.speaker_id,
    )
    return {
        "project": persist_project(proj),
        "added_turns": [t.model_dump() for t in added],
    }


class TheaterRebellionPayload(BaseModel):
    choice: str = Field(pattern="^(adapt|pressure)$")


@router.post("/scenes/{scene_id}/theater/rebellion")
async def theater_rebellion(
    project_id: str, scene_id: str, payload: TheaterRebellionPayload
) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    scene = _get_scene_or_404(proj, scene_id)
    take = ensure_scene_take(proj, scene_id)
    msg = resolve_rebellion(proj, scene, take, payload.choice)
    return {"project": persist_project(proj), "message": msg}


# ---------------- Step 7 Deliverables & Critics ---------------- #

class DeliverablesPayload(BaseModel):
    modes: list[OutputMode] | None = None
    style_instruction: str = ""


@router.post("/scenes/{scene_id}/deliverables/generate")
async def generate_deliverables(
    project_id: str, scene_id: str, payload: DeliverablesPayload
) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    scene = _get_scene_or_404(proj, scene_id)
    take = ensure_scene_take(proj, scene_id) if proj.takes_by_scene.get(scene_id) else None
    if payload.style_instruction.strip():
        cur_note = proj.prose_style_profile.custom_notes.strip()
        if payload.style_instruction.strip() not in cur_note:
            proj.prose_style_profile.custom_notes = "；".join(
                x for x in (cur_note, payload.style_instruction.strip()) if x
            )
    deliverable = await generate_scene_deliverables(
        proj,
        scene,
        take,
        modes=payload.modes,
        style_instruction=payload.style_instruction,
    )
    proj.deliverables_by_scene[scene_id] = deliverable
    scene.outdated = False
    proj.current_step = 7
    proj.last_engine_mode = "demo" if deliverable.used_demo else "live"
    return {
        "project": persist_project(proj),
        "deliverable": deliverable.model_dump(),
    }


class ExpandDeliverablePayload(BaseModel):
    focus: str = Field(default="full", pattern="^(environment|objects|psychology|full)$")
    target_words: int | None = Field(default=None, ge=1000, le=8000)
    as_candidate: bool | None = None


@router.post("/scenes/{scene_id}/deliverables/expand")
async def expand_deliverable_prose(
    project_id: str, scene_id: str, payload: ExpandDeliverablePayload
) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    scene = _get_scene_or_404(proj, scene_id)
    deliv = proj.deliverables_by_scene.get(scene_id)
    if not deliv or not deliv.novel_prose.strip():
        raise HTTPException(status_code=400, detail="请先生成本章小说正文后再执行深度扩写。")
    expanded, used_demo = await expand_novel_chapter_prose(
        proj,
        scene,
        deliv.novel_prose,
        focus=payload.focus,
        target_words=payload.target_words,
    )
    use_cand = payload.as_candidate if payload.as_candidate is not None else deliv.manual_locked
    if use_cand:
        deliv.pending_candidate_prose = expanded
        deliv.pending_candidate_label = f"深度扩写候选稿（{payload.focus}）"
    else:
        archive_deliverable_snapshot(deliv, "ai_expand", f"深度扩写（{payload.focus}）")
        deliv.novel_prose = expanded
        deliv.novel_word_count = len(expanded.replace("\n", "").replace(" ", ""))
    deliv.used_demo = used_demo
    proj.last_engine_mode = "demo" if used_demo else "live"
    return {
        "project": persist_project(proj),
        "deliverable": deliv.model_dump(),
        "as_candidate": use_cand,
        "used_demo": used_demo,
    }


@router.post("/scenes/{scene_id}/critics/review")
async def critics_review(project_id: str, scene_id: str) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    scene = _get_scene_or_404(proj, scene_id)
    deliv = proj.deliverables_by_scene.get(scene_id)
    if not deliv or not deliv.novel_prose:
        raise HTTPException(status_code=400, detail="请先生成本场小说正文后再启动批评院评审。")
    sync_entity_glossary(proj)
    critics, used_demo = await review_scene_prose(proj, scene, deliv.novel_prose)
    deliv.critics = critics
    return {
        "project": persist_project(proj),
        "critics": [c.model_dump() for c in critics],
        "used_demo": used_demo,
    }


class CriticPatchPayload(BaseModel):
    as_candidate: bool | None = None


@router.post("/scenes/{scene_id}/critics/patch")
async def critics_patch(
    project_id: str, scene_id: str, payload: CriticPatchPayload | None = None
) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    scene = _get_scene_or_404(proj, scene_id)
    deliv = proj.deliverables_by_scene.get(scene_id)
    if not deliv or not deliv.novel_prose:
        raise HTTPException(status_code=400, detail="请先生成小说正文。")
    if not deliv.critics:
        critics, _ = await review_scene_prose(proj, scene, deliv.novel_prose)
        deliv.critics = critics
    patched, used_demo = await apply_critic_patches(proj, scene, deliv.novel_prose, deliv.critics)
    as_cand_flag = payload.as_candidate if payload else None
    use_cand = as_cand_flag if as_cand_flag is not None else deliv.manual_locked
    if use_cand:
        deliv.pending_candidate_prose = patched
        deliv.pending_candidate_label = "批评院定向精修候选稿"
    else:
        archive_deliverable_snapshot(deliv, "ai_patch", "批评院定向精修")
        deliv.novel_prose = patched
        deliv.novel_word_count = len(patched.replace("\n", "").replace(" ", ""))
    return {
        "project": persist_project(proj),
        "deliverable": deliv.model_dump(),
        "as_candidate": use_cand,
        "used_demo": used_demo,
    }


# ---------------- Manual Edit, Safe Diff Lock, Selection Rewrite & Rollback ---------------- #

class ManualDeliverablePayload(BaseModel):
    novel_prose: str | None = None
    screenplay_text: str | None = None
    manual_locked: bool | None = None
    summary: str = "手动修改"


@router.put("/scenes/{scene_id}/deliverables/manual")
async def save_manual_deliverable(
    project_id: str, scene_id: str, payload: ManualDeliverablePayload
) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    _get_scene_or_404(proj, scene_id)
    deliv = proj.deliverables_by_scene.get(scene_id)
    if not deliv:
        raise HTTPException(status_code=404, detail="请先生成本场交付物后再手动编辑。")

    prose_changed = payload.novel_prose is not None and payload.novel_prose != deliv.novel_prose
    script_changed = payload.screenplay_text is not None and payload.screenplay_text != deliv.screenplay_text
    if prose_changed or script_changed:
        archive_deliverable_snapshot(deliv, "manual_edit", payload.summary or "手动修改保存")
        deliv.manual_edited = True
    if payload.novel_prose is not None:
        deliv.novel_prose = payload.novel_prose
        deliv.novel_word_count = len(deliv.novel_prose.replace("\n", "").replace(" ", ""))
    if payload.screenplay_text is not None:
        deliv.screenplay_text = payload.screenplay_text
    if payload.manual_locked is not None:
        deliv.manual_locked = payload.manual_locked
    return {"project": persist_project(proj), "deliverable": deliv.model_dump()}


class SelectionRewritePayload(BaseModel):
    selected_text: str
    mode: str = Field(default="custom", pattern="^(environment|objects|psychology|anti_slop|custom)$")
    instruction: str = ""


@router.post("/scenes/{scene_id}/deliverables/rewrite-selection")
async def rewrite_deliverable_selection(
    project_id: str, scene_id: str, payload: SelectionRewritePayload
) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    scene = _get_scene_or_404(proj, scene_id)
    deliv = proj.deliverables_by_scene.get(scene_id)
    if not deliv or not deliv.novel_prose.strip():
        raise HTTPException(status_code=400, detail="请先生成本章小说正文。")
    span, candidate_full, used_demo = await rewrite_selection_prose(
        proj,
        scene,
        deliv.novel_prose,
        payload.selected_text,
        mode=payload.mode,
        instruction=payload.instruction,
    )
    deliv.pending_candidate_prose = candidate_full
    deliv.pending_candidate_label = f"划词局部改写（{payload.mode}）"
    proj.last_engine_mode = "demo" if used_demo else "live"
    return {
        "project": persist_project(proj),
        "rewritten_span": span,
        "deliverable": deliv.model_dump(),
        "used_demo": used_demo,
    }


class ResolveCandidatePayload(BaseModel):
    action: str = Field(pattern="^(accept|reject)$")


@router.post("/scenes/{scene_id}/deliverables/candidate/resolve")
async def resolve_deliverable_candidate(
    project_id: str, scene_id: str, payload: ResolveCandidatePayload
) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    _get_scene_or_404(proj, scene_id)
    deliv = proj.deliverables_by_scene.get(scene_id)
    if not deliv or not deliv.pending_candidate_prose:
        raise HTTPException(status_code=400, detail="当前没有待审阅的候选修改稿。")
    if payload.action == "accept":
        label = deliv.pending_candidate_label or "采纳 AI 候选稿"
        archive_deliverable_snapshot(deliv, "ai_selection_rewrite", f"采纳前快照 · {label}")
        deliv.novel_prose = deliv.pending_candidate_prose
        deliv.novel_word_count = len(deliv.novel_prose.replace("\n", "").replace(" ", ""))
    deliv.pending_candidate_prose = ""
    deliv.pending_candidate_label = ""
    return {"project": persist_project(proj), "deliverable": deliv.model_dump()}


@router.post("/scenes/{scene_id}/deliverables/rollback/{revision_id}")
async def rollback_deliverable_revision(
    project_id: str, scene_id: str, revision_id: str
) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    _get_scene_or_404(proj, scene_id)
    deliv = proj.deliverables_by_scene.get(scene_id)
    if not deliv:
        raise HTTPException(status_code=404, detail="未找到章节交付物。")
    snap = next((r for r in deliv.revisions if r.id == revision_id), None)
    if not snap:
        raise HTTPException(status_code=404, detail="未找到指定版本快照。")
    archive_deliverable_snapshot(deliv, "rollback", f"回滚至「{snap.summary}」前快照")
    deliv.novel_prose = snap.novel_prose
    deliv.novel_word_count = len(deliv.novel_prose.replace("\n", "").replace(" ", ""))
    if snap.screenplay_text:
        deliv.screenplay_text = snap.screenplay_text
    deliv.pending_candidate_prose = ""
    deliv.pending_candidate_label = ""
    return {"project": persist_project(proj), "deliverable": deliv.model_dump()}


# ---------------- Continuity Ledger (Character States & Foreshadowing Alerts) ---------------- #

@router.get("/continuity")
async def get_continuity(project_id: str, current_chapter_order: int | None = None) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    alerts = recompute_foreshadowing_alerts(proj, current_chapter_order=current_chapter_order)
    return {
        "character_states": [
            s.model_dump() for s in sorted(proj.character_states, key=lambda x: (x.chapter_order, x.character_name))
        ],
        "foreshadowing": [f.model_dump() for f in proj.foreshadowing],
        "foreshadowing_alerts": alerts,
    }


class ContinuityStatesPayload(BaseModel):
    character_states: list[CharacterChapterState]


@router.put("/continuity/states")
async def save_continuity_states(project_id: str, payload: ContinuityStatesPayload) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    proj.character_states = payload.character_states
    alerts = recompute_foreshadowing_alerts(proj)
    return {"project": persist_project(proj), "foreshadowing_alerts": alerts}


class ContinuityForeshadowPayload(BaseModel):
    foreshadowing: list[ForeshadowingItem]


@router.put("/continuity/foreshadowing")
async def save_continuity_foreshadowing(project_id: str, payload: ContinuityForeshadowPayload) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    proj.foreshadowing = payload.foreshadowing
    alerts = recompute_foreshadowing_alerts(proj)
    return {"project": persist_project(proj), "foreshadowing_alerts": alerts}


@router.post("/scenes/{scene_id}/continuity/extract")
async def extract_scene_continuity(project_id: str, scene_id: str) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    scene = _get_scene_or_404(proj, scene_id)
    deliv = proj.deliverables_by_scene.get(scene_id)
    if not deliv or not deliv.novel_prose.strip():
        raise HTTPException(status_code=400, detail="请先生成本章正文后再提取连续性状态。")
    states, fs_updates, used_demo = await extract_chapter_continuity(proj, scene, deliv.novel_prose)
    alerts = recompute_foreshadowing_alerts(proj, current_chapter_order=scene.discourse_order)
    return {
        "project": persist_project(proj),
        "extracted_states": [s.model_dump() for s in states],
        "foreshadowing_updates": fs_updates,
        "foreshadowing_alerts": alerts,
        "used_demo": used_demo,
    }


# ---------------- Anti-Slop Red/Black List & Sample Style Imitation ---------------- #

class AnalyzeSamplePayload(BaseModel):
    sample_text: str
    sample_title: str = ""
    apply_to_profile: bool = True


@router.post("/style/analyze-sample")
async def style_analyze_sample(project_id: str, payload: AnalyzeSamplePayload) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    analysis, used_demo = await analyze_style_sample(
        proj, payload.sample_text, sample_title=payload.sample_title
    )
    if payload.apply_to_profile:
        sp = proj.prose_style_profile
        for field in (
            "preset_id",
            "sentence_rhythm",
            "sensory_density",
            "dialogue_ratio",
            "environment_depth",
            "object_texture",
            "era_atmosphere",
            "psychology_depth",
        ):
            if field in analysis and analysis[field] is not None:
                setattr(sp, field, analysis[field])
        sp.imitation_summary = str(analysis.get("imitation_summary") or sp.imitation_summary)
        sp.imitation_rules = list(analysis.get("imitation_rules") or sp.imitation_rules)
        sp.imitation_sample_title = str(analysis.get("imitation_sample_title") or payload.sample_title)
        sp.preferred_motifs = list(dict.fromkeys(sp.preferred_motifs + list(analysis.get("preferred_motifs") or [])))
        sp.banned_phrases = list(dict.fromkeys(sp.banned_phrases + list(analysis.get("banned_phrases") or [])))
        if analysis.get("style_anchor_excerpt"):
            sp.style_anchor_excerpt = str(analysis["style_anchor_excerpt"])
    return {"project": persist_project(proj), "analysis": analysis, "used_demo": used_demo}


@router.post("/scenes/{scene_id}/anti-slop/scan")
async def anti_slop_scan(project_id: str, scene_id: str) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    _get_scene_or_404(proj, scene_id)
    deliv = proj.deliverables_by_scene.get(scene_id)
    if not deliv or not deliv.novel_prose:
        return {"scene_id": scene_id, "total_hits": 0, "slop_score": 0, "hits": [], "former_name_leaks": []}
    sync_entity_glossary(proj)
    report = scan_ai_slop(
        deliv.novel_prose,
        extra_banned=proj.prose_style_profile.banned_phrases,
        entity_glossary=proj.entity_glossary,
    )
    return {"scene_id": scene_id, **report}


class AntiSlopCleanPayload(BaseModel):
    as_candidate: bool = True


@router.post("/scenes/{scene_id}/anti-slop/clean")
async def anti_slop_clean(
    project_id: str, scene_id: str, payload: AntiSlopCleanPayload | None = None
) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    scene = _get_scene_or_404(proj, scene_id)
    deliv = proj.deliverables_by_scene.get(scene_id)
    if not deliv or not deliv.novel_prose.strip():
        raise HTTPException(status_code=400, detail="请先生成本章小说正文。")
    sync_entity_glossary(proj)
    report = scan_ai_slop(
        deliv.novel_prose,
        extra_banned=proj.prose_style_profile.banned_phrases,
        entity_glossary=proj.entity_glossary,
    )
    cleaned, used_demo = await clean_ai_slop_prose(proj, scene, deliv.novel_prose, report)
    as_cand = payload.as_candidate if payload else True
    if as_cand or deliv.manual_locked:
        deliv.pending_candidate_prose = cleaned
        deliv.pending_candidate_label = "去 AI 味与旧名净化候选稿"
    else:
        archive_deliverable_snapshot(deliv, "anti_slop_clean", "去 AI 味净化")
        deliv.novel_prose = cleaned
        deliv.novel_word_count = len(cleaned.replace("\n", "").replace(" ", ""))
    after_report = scan_ai_slop(
        cleaned,
        extra_banned=proj.prose_style_profile.banned_phrases,
        entity_glossary=proj.entity_glossary,
    )
    return {
        "project": persist_project(proj),
        "before_report": report,
        "after_report": after_report,
        "used_demo": used_demo,
    }


# ---------------- Proper-Noun Variable Glossary & Global Refactor ---------------- #

@router.get("/entities")
async def list_project_entities(project_id: str) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    sync_entity_glossary(proj)
    return {
        "entities": [e.model_dump() for e in proj.entity_glossary],
        "project": persist_project(proj),
    }


class EntityCreatePayload(BaseModel):
    category: EntityCategory = "term"
    canonical_name: str
    aliases: list[str] = Field(default_factory=list)
    en_name: str = ""
    visual_anchor_en: str = ""
    voice_profile_id: str = ""
    description: str = ""
    locked: bool = True


@router.post("/entities")
async def create_project_entity(project_id: str, payload: EntityCreatePayload) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    sync_entity_glossary(proj)
    clean_name = payload.canonical_name.strip()
    if not clean_name:
        raise HTTPException(status_code=400, detail="专名变量名称不能为空。")
    ent = EntityTerm(
        category=payload.category,
        canonical_name=clean_name,
        aliases=[a.strip() for a in payload.aliases if a.strip()],
        en_name=payload.en_name.strip(),
        visual_anchor_en=payload.visual_anchor_en.strip(),
        voice_profile_id=payload.voice_profile_id.strip(),
        description=payload.description.strip(),
        locked=payload.locked,
    )
    proj.entity_glossary.append(ent)
    return {"entity": ent.model_dump(), "project": persist_project(proj)}


class EntityUpdatePayload(BaseModel):
    category: EntityCategory | None = None
    canonical_name: str | None = None
    aliases: list[str] | None = None
    en_name: str | None = None
    visual_anchor_en: str | None = None
    voice_profile_id: str | None = None
    description: str | None = None
    locked: bool | None = None


@router.put("/entities/{entity_id}")
async def update_project_entity(
    project_id: str, entity_id: str, payload: EntityUpdatePayload
) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    sync_entity_glossary(proj)
    ent = next((e for e in proj.entity_glossary if e.id == entity_id), None)
    if not ent:
        raise HTTPException(status_code=404, detail=f"未找到专名变量：{entity_id}")
    if payload.category is not None:
        ent.category = payload.category
    if payload.canonical_name is not None and payload.canonical_name.strip():
        ent.canonical_name = payload.canonical_name.strip()
    if payload.aliases is not None:
        ent.aliases = [a.strip() for a in payload.aliases if a.strip()]
    if payload.en_name is not None:
        ent.en_name = payload.en_name.strip()
    if payload.visual_anchor_en is not None:
        ent.visual_anchor_en = payload.visual_anchor_en.strip()
    if payload.voice_profile_id is not None:
        ent.voice_profile_id = payload.voice_profile_id.strip()
    if payload.description is not None:
        ent.description = payload.description.strip()
    if payload.locked is not None:
        ent.locked = payload.locked
    return {"entity": ent.model_dump(), "project": persist_project(proj)}


@router.delete("/entities/{entity_id}")
async def delete_project_entity(project_id: str, entity_id: str) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    before = len(proj.entity_glossary)
    proj.entity_glossary = [e for e in proj.entity_glossary if e.id != entity_id]
    if len(proj.entity_glossary) == before:
        raise HTTPException(status_code=404, detail=f"未找到专名变量：{entity_id}")
    return {"deleted": True, "project": persist_project(proj)}


class EntityRefactorPayload(BaseModel):
    new_name: str
    new_en_name: str | None = None
    alias_map: dict[str, str] | None = None
    scopes: list[str] | None = None


@router.post("/entities/{entity_id}/refactor/preview")
async def entity_refactor_preview(
    project_id: str, entity_id: str, payload: EntityRefactorPayload
) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    try:
        return preview_entity_refactor(
            proj,
            entity_id,
            payload.new_name,
            new_en_name=payload.new_en_name,
            alias_map=payload.alias_map,
            scopes=payload.scopes,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/entities/{entity_id}/refactor/apply")
async def entity_refactor_apply(
    project_id: str, entity_id: str, payload: EntityRefactorPayload
) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    try:
        report = apply_entity_refactor(
            proj,
            entity_id,
            payload.new_name,
            new_en_name=payload.new_en_name,
            alias_map=payload.alias_map,
            scopes=payload.scopes,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"report": report, "project": persist_project(proj)}
