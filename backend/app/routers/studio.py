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
from app.agents.renderer import expand_novel_chapter_prose, generate_scene_deliverables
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
    EpistemicFact,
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
    deliv.novel_prose = expanded
    deliv.novel_word_count = len(expanded.replace("\n", "").replace(" ", ""))
    deliv.used_demo = used_demo
    proj.last_engine_mode = "demo" if used_demo else "live"
    return {
        "project": persist_project(proj),
        "deliverable": deliv.model_dump(),
        "used_demo": used_demo,
    }


@router.post("/scenes/{scene_id}/critics/review")
async def critics_review(project_id: str, scene_id: str) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    scene = _get_scene_or_404(proj, scene_id)
    deliv = proj.deliverables_by_scene.get(scene_id)
    if not deliv or not deliv.novel_prose:
        raise HTTPException(status_code=400, detail="请先生成本场小说正文后再启动批评院评审。")
    critics, used_demo = await review_scene_prose(proj, scene, deliv.novel_prose)
    deliv.critics = critics
    return {
        "project": persist_project(proj),
        "critics": [c.model_dump() for c in critics],
        "used_demo": used_demo,
    }


@router.post("/scenes/{scene_id}/critics/patch")
async def critics_patch(project_id: str, scene_id: str) -> dict[str, Any]:
    proj = get_project_or_404(project_id)
    scene = _get_scene_or_404(proj, scene_id)
    deliv = proj.deliverables_by_scene.get(scene_id)
    if not deliv or not deliv.novel_prose:
        raise HTTPException(status_code=400, detail="请先生成小说正文。")
    if not deliv.critics:
        critics, _ = await review_scene_prose(proj, scene, deliv.novel_prose)
        deliv.critics = critics
    patched, used_demo = await apply_critic_patches(proj, scene, deliv.novel_prose, deliv.critics)
    deliv.novel_prose = patched
    deliv.novel_word_count = len(patched.replace("\n", "").replace(" ", ""))
    return {
        "project": persist_project(proj),
        "deliverable": deliv.model_dump(),
        "used_demo": used_demo,
    }
