"""Step 5: Plot Beat Cards (McKee Value Charge), Foreshadowing Ledger & Epistemic Matrix."""

from __future__ import annotations

import json

from app.llm.router import LLMRouter
from app.models.schemas import (
    EpistemicFact,
    ForeshadowingItem,
    PacingIssue,
    ProjectState,
    SceneCard,
    WorldlineEdge,
)
from app.theory.presets import get_school


async def generate_plot_board(
    project: ProjectState,
    router: LLMRouter | None = None,
) -> tuple[list[SceneCard], list[ForeshadowingItem], list[EpistemicFact], list[WorldlineEdge], bool]:
    active_router = router or LLMRouter()
    school = get_school(project.literary_school_id)

    system_prompt = (
        "你是情节节拍导演与认识论账本管家。你基于麦基《故事》为每一场话语单元设计：\n"
        "- 明确的价值电荷翻转（value_start != value_end，禁止无变化水戏）\n"
        "- 张力分数（1-10，呈起伏呼吸感）\n"
        "- 场景算力分级（S=核心高潮/转折戏, A=标准推进戏, B=概要过渡戏）\n"
        "- 草蛇灰线伏笔表与认识论信息雾矩阵（确保至少存在 unknown 与 believed_false 的错位信息差！）\n"
        f"{school['prompt_directive']}"
    )
    user_prompt = f"""话语轨单元：{json.dumps([u.model_dump() for u in project.discourse_units], ensure_ascii=False)}
角色列表：{json.dumps([{"id": c.id, "name": c.name, "want": c.want, "private_agenda": c.private_agenda} for c in project.characters], ensure_ascii=False)}
场景资产 ID：{[s.id for s in project.scene_assets]}
考据卷宗 ID 与主题：{json.dumps([{"id": d.id, "topic": d.topic} for d in project.research_dossiers], ensure_ascii=False)}

请输出 JSON 对象（严格精炼：scene_cards 与话语轨等长，foreshadowing 2–3 条，epistemic_facts 3 条；每条描述 1–2 句即可）：
{{
  "scene_cards": [
    {{
      "id": "scene_1", "discourse_order": 1, "fabula_event_id": "fab_x", "title": "...", "strand": "A线|B线|A/B合流",
      "location_asset_id": "loc_id", "pov_character_id": "char_id", "participant_ids": ["char_id1", "char_id2"],
      "scene_tier": "S|A|B", "value_axis": "信任 ↔ 猜忌", "value_start": "+", "value_end": "-",
      "tension_score": 7, "duration_mode": "scene|summary|pause|ellipsis",
      "given_circumstances": "...", "inciting_pressure": "...",
      "attached_dossier_ids": ["dos_id"], "attached_foreshadowing_ids": ["fs_1"], "objective_summary": "..."
    }}
  ],
  "foreshadowing": [
    {{"id": "fs_1", "title": "...", "plant_scene_id": "scene_1", "reinforce_scene_ids": ["scene_3"], "payoff_scene_id": "scene_6", "status": "planted", "detail_note": "..."}}
  ],
  "epistemic_facts": [
    {{"id": "fact_1", "label": "...", "objective_truth": "...", "character_states": {{"char_id": "unknown|suspected|believed_false|known"}}, "false_beliefs": {{"char_id": "误判内容"}}}}
  ]
}}"""

    raw, meta = await active_router.call_json(
        role="architect",
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        task_name="step5_plot",
        demo_context={
            "discourse_units": [u.model_dump() for u in project.discourse_units],
            "characters": [c.model_dump() for c in project.characters],
            "scene_assets": [s.model_dump() for s in project.scene_assets],
            "research_dossiers": [d.model_dump() for d in project.research_dossiers],
        },
    )
    cards = [SceneCard.model_validate(s) for s in (raw or {}).get("scene_cards", [])]
    foreshadow = [ForeshadowingItem.model_validate(f) for f in (raw or {}).get("foreshadowing", [])]
    facts = [EpistemicFact.model_validate(e) for e in (raw or {}).get("epistemic_facts", [])]
    _reconcile_plot_ids(project, cards, foreshadow, facts)
    edges = layout_and_build_worldline(cards, foreshadow)
    return cards, foreshadow, facts, edges, bool(meta["used_demo"])


def layout_and_build_worldline(
    cards: list[SceneCard],
    foreshadowing: list[ForeshadowingItem],
) -> list[WorldlineEdge]:
    """Assign clean TVA timeline coordinates and generate initial causal/branch/foreshadow edges."""
    sacred = sorted([c for c in cards if c.worldline_status == "sacred"], key=lambda c: c.discourse_order)
    branches = [c for c in cards if c.worldline_status != "sacred"]

    for idx, sc in enumerate(sacred):
        if sc.graph_x is None:
            sc.graph_x = 80.0 + idx * 290.0
        if sc.graph_y is None:
            strand = sc.strand or "A线"
            if "合流" in strand or "A/B" in strand:
                sc.graph_y = 220.0
            elif "B" in strand:
                sc.graph_y = 350.0
            else:
                sc.graph_y = 90.0

    by_id = {c.id: c for c in cards}
    for b_idx, br in enumerate(branches):
        parent = by_id.get(br.parent_scene_id)
        if br.graph_x is None:
            br.graph_x = (parent.graph_x + 250.0) if (parent and parent.graph_x is not None) else 200.0 + b_idx * 250.0
        if br.graph_y is None:
            br.graph_y = (parent.graph_y + 170.0) if (parent and parent.graph_y is not None) else 470.0

    edges: list[WorldlineEdge] = []
    for i in range(len(sacred) - 1):
        edges.append(
            WorldlineEdge(
                id=f"edge_causal_{i+1}",
                source_id=sacred[i].id,
                target_id=sacred[i + 1].id,
                edge_type="causal",
                label="主线推进",
            )
        )
    for br in branches:
        if br.parent_scene_id in by_id:
            edges.append(
                WorldlineEdge(
                    id=f"edge_branch_{br.id}",
                    source_id=br.parent_scene_id,
                    target_id=br.id,
                    edge_type="branch",
                    label="Nexus分叉",
                )
            )
    for fs in foreshadowing:
        if fs.plant_scene_id in by_id and fs.payoff_scene_id in by_id and fs.plant_scene_id != fs.payoff_scene_id:
            edges.append(
                WorldlineEdge(
                    id=f"edge_fs_{fs.id}",
                    source_id=fs.plant_scene_id,
                    target_id=fs.payoff_scene_id,
                    edge_type="foreshadow",
                    label=f"伏笔：{fs.title[:10]}",
                )
            )
    return edges


def _reconcile_plot_ids(
    project: ProjectState,
    cards: list[SceneCard],
    foreshadow: list[ForeshadowingItem],
    facts: list[EpistemicFact],
) -> None:
    """Resolve character names, location names, and dossier topics emitted by live LLMs into canonical IDs."""
    char_by_id = {c.id: c for c in project.characters}
    char_name_to_id = {c.name: c.id for c in project.characters}
    all_char_ids = [c.id for c in project.characters]

    loc_ids = {s.id for s in project.scene_assets}
    loc_name_to_id = {s.name: s.id for s in project.scene_assets}
    default_loc_id = project.scene_assets[0].id if project.scene_assets else ""

    dos_ids = {d.id for d in project.research_dossiers}
    dos_topic_to_id = {d.topic: d.id for d in project.research_dossiers}

    def _resolve_char(val: str) -> str:
        if val in char_by_id:
            return val
        if val in char_name_to_id:
            return char_name_to_id[val]
        for cname, cid in char_name_to_id.items():
            if cname and (cname in val or val in cname):
                return cid
        return val

    for idx, sc in enumerate(cards, start=1):
        if not sc.id:
            sc.id = f"scene_{idx}"
        if not sc.discourse_order or sc.discourse_order < 1:
            sc.discourse_order = idx
        if sc.pov_character_id:
            resolved_pov = _resolve_char(sc.pov_character_id)
            sc.pov_character_id = resolved_pov if resolved_pov in char_by_id else (all_char_ids[0] if all_char_ids else "")
        elif all_char_ids:
            sc.pov_character_id = all_char_ids[0]

        resolved_parts: list[str] = []
        for pid in sc.participant_ids:
            rp = _resolve_char(pid)
            if rp in char_by_id and rp not in resolved_parts:
                resolved_parts.append(rp)
        if len(resolved_parts) < min(2, len(all_char_ids)):
            for cid in all_char_ids:
                if cid not in resolved_parts:
                    resolved_parts.append(cid)
                if len(resolved_parts) >= min(2, len(all_char_ids)):
                    break
        sc.participant_ids = resolved_parts

        if sc.location_asset_id not in loc_ids:
            if sc.location_asset_id in loc_name_to_id:
                sc.location_asset_id = loc_name_to_id[sc.location_asset_id]
            else:
                sc.location_asset_id = default_loc_id

        resolved_dos: list[str] = []
        for did in sc.attached_dossier_ids:
            if did in dos_ids and did not in resolved_dos:
                resolved_dos.append(did)
            elif did in dos_topic_to_id and dos_topic_to_id[did] not in resolved_dos:
                resolved_dos.append(dos_topic_to_id[did])
        sc.attached_dossier_ids = resolved_dos

    scene_ids = {s.id for s in cards}
    for fs_idx, fs in enumerate(foreshadow, start=1):
        if not fs.id:
            fs.id = f"fs_{fs_idx}"
        if fs.plant_scene_id not in scene_ids and cards:
            fs.plant_scene_id = cards[0].id
        if fs.payoff_scene_id and fs.payoff_scene_id not in scene_ids and cards:
            fs.payoff_scene_id = cards[-1].id

    for f_idx, fact in enumerate(facts, start=1):
        if not fact.id:
            fact.id = f"fact_{f_idx}"
        new_states = {}
        for k, st in fact.character_states.items():
            rk = _resolve_char(k)
            new_states[rk] = st
        fact.character_states = new_states

        new_false = {}
        for k, fb in fact.false_beliefs.items():
            rk = _resolve_char(k)
            new_false[rk] = fb
        fact.false_beliefs = new_false


async def expand_worldline_chapters(
    project: ProjectState,
    add_count: int = 4,
    router: LLMRouter | None = None,
) -> tuple[list[SceneCard], list[WorldlineEdge], bool]:
    """Rolling worldline expansion: append add_count new sacred chapters after the current tail."""
    active_router = router or LLMRouter()
    school = get_school(project.literary_school_id)
    sacred = sorted(
        [c for c in project.scene_cards if (c.worldline_status or "sacred") == "sacred"],
        key=lambda c: c.discourse_order,
    )
    tail_scenes = sacred[-3:]
    start_order = (sacred[-1].discourse_order + 1) if sacred else 1
    max_x = max((c.graph_x or 80.0 for c in sacred), default=-210.0)
    clamped = max(2, min(8, int(add_count)))

    system_prompt = (
        "你是长篇小说总编剧，负责滚雪球式续排后续世界线章节。\n"
        f"{school['prompt_directive']}"
    )
    user_prompt = f"""项目：{project.title}（全书规划 {project.book_length.planned_chapters} 章 / 约 {project.book_length.target_total_words} 字）
最近已排章节：
{json.dumps([{"order": s.discourse_order, "title": s.title, "summary": s.objective_summary, "strand": s.strand, "end_value": s.value_end} for s in tail_scenes], ensure_ascii=False)}
待回收伏笔：{json.dumps([f.title for f in project.foreshadowing if f.status != 'paid_off'], ensure_ascii=False)}
角色 ID 与名字：{json.dumps([{"id": c.id, "name": c.name} for c in project.characters], ensure_ascii=False)}
场景资产 ID：{[(s.id, s.name) for s in project.scene_assets]}

请紧接第 {start_order - 1} 章之后，续排 **严格 {clamped} 个新章节**（discourse_order 从 {start_order} 到 {start_order + clamped - 1}），每章有清晰麦基价值翻转、冲突升级与起伏呼吸感。
返回 JSON 对象 `{{"scene_cards": [{{id, discourse_order, title, strand, location_asset_id, pov_character_id, participant_ids, scene_tier, value_axis, value_start, value_end, tension_score, duration_mode, given_circumstances, inciting_pressure, attached_dossier_ids, objective_summary}}]}}`。"""

    raw, meta = await active_router.call_json(
        role="architect",
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        task_name="step5_worldline_expand",
        demo_context={
            "start_order": start_order,
            "add_count": clamped,
            "default_pov_id": project.characters[0].id if project.characters else "char_1",
            "default_loc_id": project.scene_assets[0].id if project.scene_assets else "loc_1",
            "char_ids": [c.id for c in project.characters],
        },
    )
    new_cards = [SceneCard.model_validate(s) for s in (raw or {}).get("scene_cards", [])][:clamped]
    _reconcile_plot_ids(project, new_cards, [], [])

    existing_ids = {c.id for c in project.scene_cards}
    new_edges: list[WorldlineEdge] = []
    prev_id = sacred[-1].id if sacred else ""

    for idx, sc in enumerate(new_cards):
        if sc.id in existing_ids or not sc.id:
            sc.id = f"scene_{start_order + idx}"
        existing_ids.add(sc.id)
        sc.discourse_order = start_order + idx
        sc.worldline_status = "sacred"
        sc.graph_x = max_x + (idx + 1) * 290.0
        strand = sc.strand or "A线"
        sc.graph_y = 220.0 if ("合流" in strand or "A/B" in strand) else (350.0 if "B" in strand else 90.0)
        if prev_id:
            new_edges.append(
                WorldlineEdge(
                    source_id=prev_id,
                    target_id=sc.id,
                    edge_type="causal",
                    label="续章推进",
                )
            )
        prev_id = sc.id

    project.scene_cards.extend(new_cards)
    project.worldline_edges.extend(new_edges)
    return new_cards, new_edges, bool(meta["used_demo"])


def analyze_pacing_issues(project: ProjectState) -> list[PacingIssue]:
    """Deterministic literary diagnostics for McKee value charge, tension rhythm, and Chekhov's guns."""
    issues: list[PacingIssue] = []
    cards = sorted(project.scene_cards, key=lambda c: c.discourse_order)

    for c in cards:
        if c.value_start == c.value_end:
            issues.append(
                PacingIssue(
                    id=f"flat_{c.id}",
                    severity="warning",
                    category="麦基价值电荷",
                    title=f"「{c.title}」价值未发生翻转",
                    detail=f"当前起止均为 {c.value_start}，属于疑似无效水戏，建议翻转终结电荷或压缩为 Tier B 概要。",
                    target_scene_id=c.id,
                    fix_label="自动翻转终结电荷",
                    fix_action="flip_value",
                )
            )

    # Check 3 consecutive flat/high tension scenes
    for i in range(len(cards) - 2):
        window = cards[i : i + 3]
        if all(s.tension_score >= 8 for s in window):
            issues.append(
                PacingIssue(
                    id=f"fatigue_{window[1].id}",
                    severity="tip",
                    category="节奏呼吸感",
                    title=f"第 {window[0].discourse_order}-{window[2].discourse_order} 场连续高压",
                    detail="连续三场张力 ≥8 易引起审美疲劳，建议将中段一场调整为略低张力的蓄势反衬戏。",
                    target_scene_id=window[1].id,
                    fix_label="下调中段张力蓄势",
                    fix_action="lower_tension",
                )
            )

    # Check overdue foreshadowing
    card_ids = {c.id for c in cards}
    for fs in project.foreshadowing:
        if fs.status == "overdue" or (fs.status == "planted" and fs.payoff_scene_id not in card_ids):
            issues.append(
                PacingIssue(
                    id=f"fs_{fs.id}",
                    severity="warning",
                    category="契诃夫之枪",
                    title=f"伏笔「{fs.title}」尚未绑定回收场次",
                    detail="已埋设的伏笔缺少明确回收点，可能在长篇中悬空。",
                    target_scene_id=cards[-1].id if cards else None,
                    fix_label="绑定至终局场次回收",
                    fix_action=f"bind_fs:{fs.id}",
                )
            )

    # Check epistemic asymmetry
    has_asymmetry = any(
        len(set(f.character_states.values())) > 1 for f in project.epistemic_facts
    )
    if project.epistemic_facts and not has_asymmetry:
        issues.append(
            PacingIssue(
                id="epi_flat",
                severity="tip",
                category="认识论信息雾",
                title="全员认知过于透明",
                detail="所有角色对核心秘密的认知一致，缺少戏剧反讽与试探张力。",
                fix_label="一键制造认知盲区",
                fix_action="add_blindspot",
            )
        )

    return issues


def apply_pacing_fix(project: ProjectState, issue_action: str, target_scene_id: str | None) -> str:
    """Apply a single clickable pacing optimization fix."""
    if issue_action == "flip_value" and target_scene_id:
        for c in project.scene_cards:
            if c.id == target_scene_id:
                c.value_end = "-" if c.value_start == "+" else "+"
                return f"已将「{c.title}」价值电荷调整为 {c.value_start} → {c.value_end}。"

    if issue_action == "lower_tension" and target_scene_id:
        for c in project.scene_cards:
            if c.id == target_scene_id:
                c.tension_score = max(4, c.tension_score - 2)
                c.duration_mode = "summary" if c.scene_tier == "B" else c.duration_mode
                return f"已将「{c.title}」张力调整为 {c.tension_score}/10，拉开节奏呼吸感。"

    if issue_action.startswith("bind_fs:") and project.scene_cards:
        fs_id = issue_action.split(":", 1)[1]
        for fs in project.foreshadowing:
            if fs.id == fs_id:
                fs.payoff_scene_id = project.scene_cards[-1].id
                fs.status = "reinforced"
                return f"已将伏笔「{fs.title}」绑定至「{project.scene_cards[-1].title}」回收。"

    if issue_action == "add_blindspot" and project.epistemic_facts and len(project.characters) >= 2:
        fact = project.epistemic_facts[0]
        fact.character_states[project.characters[0].id] = "believed_false"
        fact.false_beliefs[project.characters[0].id] = f"误以为「{fact.label}」只是对方的无心疏忽。"
        return f"已为「{project.characters[0].name}」注入误判盲区。"

    return "未找到对应优化动作，保持原状。"
