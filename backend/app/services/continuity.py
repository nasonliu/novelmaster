"""Per-Chapter Character State Timeline & Foreshadowing Due/Overdue Ledger."""

from __future__ import annotations

import json
from typing import Any

from app.llm.router import LLMRouter
from app.models.schemas import CharacterChapterState, ProjectState, SceneCard


def _scene_order_map(project: ProjectState) -> dict[str, int]:
    return {
        sc.id: sc.discourse_order
        for sc in project.scene_cards
        if (sc.worldline_status or "sacred") == "sacred"
    }


def _active_chapter_order(project: ProjectState, override: int | None = None) -> int:
    if override is not None and override > 0:
        return override
    order_map = _scene_order_map(project)
    written_orders = [
        order_map[sid]
        for sid, d in project.deliverables_by_scene.items()
        if sid in order_map and d.novel_prose.strip()
    ]
    if written_orders:
        return max(written_orders)
    return min(order_map.values()) if order_map else 1


def recompute_foreshadowing_alerts(
    project: ProjectState,
    current_chapter_order: int | None = None,
) -> list[dict[str, Any]]:
    """Compute plant/due chapters and alert levels; auto-promote strictly overdue items."""
    order_map = _scene_order_map(project)
    active_ch = _active_chapter_order(project, current_chapter_order)
    alerts: list[dict[str, Any]] = []

    for fs in project.foreshadowing:
        plant_ch = order_map.get(fs.plant_scene_id, 1)
        payoff_ch = order_map.get(fs.payoff_scene_id, 0) if fs.payoff_scene_id else 0
        effective_due = fs.due_chapter if fs.due_chapter > 0 else (payoff_ch if payoff_ch > 0 else plant_ch + 3)

        if fs.status == "paid_off":
            alert_level = "paid_off"
        elif active_ch > effective_due:
            alert_level = "overdue"
            fs.status = "overdue"
        elif active_ch == effective_due:
            alert_level = "due_now"
        elif active_ch + 1 == effective_due:
            alert_level = "upcoming"
        else:
            alert_level = "ok"

        alerts.append(
            {
                "id": fs.id,
                "title": fs.title,
                "status": fs.status,
                "plant_chapter": plant_ch,
                "effective_due_chapter": effective_due,
                "active_chapter": active_ch,
                "alert_level": alert_level,
                "detail_note": fs.detail_note,
                "payoff_note": fs.payoff_note,
            }
        )
    return alerts


def get_latest_character_states_before(
    project: ProjectState,
    chapter_order: int,
) -> list[CharacterChapterState]:
    """Return latest known state per character strictly prior to chapter_order."""
    latest: dict[str, CharacterChapterState] = {}
    ordered = sorted(project.character_states, key=lambda s: s.chapter_order)
    for st in ordered:
        if st.chapter_order < chapter_order:
            key = st.character_id or st.character_name
            if key:
                latest[key] = st
    return list(latest.values())


def build_continuity_prompt_block(project: ProjectState, scene: SceneCard) -> str:
    """Format incoming character states and due/overdue foreshadowing for renderer.py."""
    lines: list[str] = []
    incoming = get_latest_character_states_before(project, scene.discourse_order)
    if incoming:
        lines.append(f"【入场前人物状态快照（截至第 {scene.discourse_order - 1} 章，请严格保持伤势/方位/道具连续性）】")
        for st in incoming:
            inv = f"；随身物：{'、'.join(st.inventory)}" if st.inventory else ""
            lines.append(
                f"- {st.character_name}（上次于第 {st.chapter_order} 章 {st.location or '未注明'}）："
                f"身体={st.physical_status or '正常'}；情绪={st.emotional_state or '平稳'}；"
                f"立场变化={st.stance_changes or '无'}{inv}"
            )

    alerts = recompute_foreshadowing_alerts(project, current_chapter_order=scene.discourse_order)
    urgent = [a for a in alerts if a["alert_level"] in ("overdue", "due_now", "upcoming")]
    if urgent:
        lines.append("【本章伏笔到期与回收提醒】")
        tag_map = {"overdue": "⚠️已逾期须尽快交代", "due_now": "🔔本章到期建议回收", "upcoming": "📌下章到期可做强化"}
        for a in urgent:
            lines.append(f"- {tag_map[a['alert_level']]}「{a['title']}」（埋设第 {a['plant_chapter']} 章 → 预计第 {a['effective_due_chapter']} 章）：{a['detail_note']}")

    return "\n".join(lines)


async def extract_chapter_continuity(
    project: ProjectState,
    scene: SceneCard,
    prose: str,
    router: LLMRouter | None = None,
) -> tuple[list[CharacterChapterState], list[dict[str, Any]], bool]:
    """Extract per-chapter CharacterChapterState snapshots and foreshadowing updates from written prose."""
    active_router = router or LLMRouter()
    char_by_id = {c.id: c for c in project.characters}
    participants = [char_by_id[cid] for cid in scene.participant_ids if cid in char_by_id] or project.characters[:3]

    system_prompt = (
        "你是长篇小说连续性账本管家。请从本章定稿正文中客观提取：\n"
        "1. 每个出场人物截至本章末尾的状态快照（位置、身体/衣着状态、情绪、立场变化、随身关键道具）；\n"
        "2. 已有伏笔在本章是否被「强化(reinforced)」或「回收(paid_off)」。严禁杜撰正文没有发生的事。"
    )
    user_prompt = f"""章节：第 {scene.discourse_order} 章 · {scene.title}（scene_id={scene.id}）
候选角色：{json.dumps([{"id": c.id, "name": c.name} for c in participants], ensure_ascii=False)}
现有伏笔：{json.dumps([{"id": f.id, "title": f.title, "status": f.status, "plant_scene_id": f.plant_scene_id, "payoff_scene_id": f.payoff_scene_id} for f in project.foreshadowing], ensure_ascii=False)}

本章正文：
{prose[:6000]}

返回 JSON 对象：
{{"character_states": [{{"character_id": "...", "character_name": "...", "location": "...", "physical_status": "...", "emotional_state": "...", "stance_changes": "...", "inventory": ["..."], "note": "..."}}],
 "foreshadowing_updates": [{{"id": "fs_x", "status": "reinforced|paid_off", "payoff_note": "..."}}]}}"""

    raw, meta = await active_router.call_json(
        role="architect",
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        task_name="step7_continuity_extract",
        demo_context={
            "scene": scene.model_dump(),
            "characters": [c.model_dump() for c in participants],
            "foreshadowing": [f.model_dump() for f in project.foreshadowing],
        },
    )

    extracted: list[CharacterChapterState] = []
    name_to_id = {c.name: c.id for c in project.characters}
    for item in (raw or {}).get("character_states", []):
        if not isinstance(item, dict):
            continue
        cid = str(item.get("character_id") or "")
        cname = str(item.get("character_name") or "")
        if cid not in char_by_id and cname in name_to_id:
            cid = name_to_id[cname]
        if not cname and cid in char_by_id:
            cname = char_by_id[cid].name
        st = CharacterChapterState(
            scene_id=scene.id,
            chapter_order=scene.discourse_order,
            character_id=cid,
            character_name=cname,
            location=str(item.get("location") or ""),
            physical_status=str(item.get("physical_status") or ""),
            emotional_state=str(item.get("emotional_state") or ""),
            stance_changes=str(item.get("stance_changes") or ""),
            inventory=[str(x).strip() for x in (item.get("inventory") or []) if str(x).strip()],
            note=str(item.get("note") or ""),
        )
        extracted.append(st)

    # Upsert by (scene_id, character_id or character_name)
    for st in extracted:
        match_idx = next(
            (
                i
                for i, cur in enumerate(project.character_states)
                if cur.scene_id == scene.id
                and ((st.character_id and cur.character_id == st.character_id) or cur.character_name == st.character_name)
            ),
            None,
        )
        if match_idx is not None:
            st.id = project.character_states[match_idx].id
            project.character_states[match_idx] = st
        else:
            project.character_states.append(st)

    fs_updates: list[dict[str, Any]] = []
    fs_map = {f.id: f for f in project.foreshadowing}
    for upd in (raw or {}).get("foreshadowing_updates", []):
        if not isinstance(upd, dict):
            continue
        fid = str(upd.get("id") or "")
        new_st = str(upd.get("status") or "").strip().lower()
        target = fs_map.get(fid)
        if target and new_st in ("reinforced", "paid_off"):
            target.status = new_st  # type: ignore[assignment]
            note = str(upd.get("payoff_note") or "").strip()
            if note:
                target.payoff_note = note
            if new_st == "reinforced" and scene.id not in target.reinforce_scene_ids:
                target.reinforce_scene_ids.append(scene.id)
            if new_st == "paid_off":
                target.payoff_scene_id = scene.id
            fs_updates.append({"id": fid, "title": target.title, "status": new_st, "payoff_note": note})

    recompute_foreshadowing_alerts(project, current_chapter_order=scene.discourse_order)
    return extracted, fs_updates, bool(meta["used_demo"])
