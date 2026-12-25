"""Step 6 Flagship Engine: Epistemic Fog-of-War Character Theater."""

from __future__ import annotations

import asyncio
import json
import uuid
from datetime import datetime, timezone
from typing import Any, AsyncIterator

from app.llm.router import LLMRouter
from app.models.schemas import (
    CharacterProfile,
    ProjectState,
    RebellionProposal,
    SceneCard,
    TheaterTake,
    TheaterTurn,
)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def build_character_epistemic_brief(
    project: ProjectState,
    character_id: str,
    previous_turns: list[TheaterTurn] | None = None,
) -> dict[str, Any]:
    """Strictly isolate what ONE character can see/know inside the Fog-of-War theater.

    Guarantees:
    - Facts marked `unknown` for this character are completely OMITTED (objective_truth never leaked).
    - Facts marked `believed_false` expose ONLY the character's mistaken belief, never the truth.
    - Facts marked `suspected` mention uncertainty without revealing objective_truth verbatim.
    - Facts marked `known` expose objective_truth.
    - Previous turns strip ALL OTHER actors' `internal_subtext`!
    - Private director whispers (`director_whisper`) are ONLY visible to their `target_character_id`.
    """
    char = next((c for c in project.characters if c.id == character_id), None)
    char_name = char.name if char else character_id

    known_facts: list[str] = []
    suspected_clues: list[str] = []
    held_beliefs: list[str] = []

    for fact in project.epistemic_facts:
        status = fact.character_states.get(character_id, "unknown")
        if status == "unknown":
            continue
        elif status == "known":
            known_facts.append(f"【你确知】{fact.label}：{fact.objective_truth}")
        elif status == "suspected":
            suspected_clues.append(f"【你起疑但未坐实】{fact.label}")
        elif status == "believed_false":
            mistaken = fact.false_beliefs.get(character_id) or f"你坚信「{fact.label}」对己方不利或另有隐情。"
            held_beliefs.append(f"【你笃信的判断】{mistaken}")

    visible_history: list[dict[str, str]] = []
    for t in previous_turns or []:
        if t.kind == "director_whisper" and t.target_character_id != character_id:
            continue
        entry: dict[str, str] = {
            "speaker": t.speaker_name,
            "kind": t.kind,
            "external_action": t.external_action,
            "dialogue": t.dialogue,
        }
        # Only reveal internal subtext to the character who thought it
        if t.speaker_id == character_id and t.internal_subtext:
            entry["my_last_subtext"] = t.internal_subtext
        visible_history.append(entry)

    return {
        "character_id": character_id,
        "character_name": char_name,
        "known_facts": known_facts,
        "suspected_clues": suspected_clues,
        "held_beliefs": held_beliefs,
        "visible_history": visible_history,
    }


def ensure_scene_take(project: ProjectState, scene_id: str, mood_directive: str = "克制试探、暗流涌动") -> TheaterTake:
    takes = project.takes_by_scene.setdefault(scene_id, [])
    active_id = project.active_take_by_scene.get(scene_id)
    if active_id:
        existing = next((t for t in takes if t.id == active_id), None)
        if existing:
            return existing
    if takes:
        project.active_take_by_scene[scene_id] = takes[-1].id
        return takes[-1]
    return create_new_take(project, scene_id, mood_directive)


def create_new_take(project: ProjectState, scene_id: str, mood_directive: str = "克制试探、暗流涌动") -> TheaterTake:
    takes = project.takes_by_scene.setdefault(scene_id, [])
    take = TheaterTake(
        id=f"take_{uuid.uuid4().hex[:8]}",
        label=f"Take {len(takes) + 1}",
        mood_directive=mood_directive,
        turns=[],
        completed=False,
        value_turn_achieved=False,
        created_at=_now_iso(),
    )
    takes.append(take)
    project.active_take_by_scene[scene_id] = take.id
    return take


def _get_participants(project: ProjectState, scene: SceneCard) -> list[CharacterProfile]:
    by_id = {c.id: c for c in project.characters}
    parts = [by_id[cid] for cid in scene.participant_ids if cid in by_id]
    if len(parts) < 2:
        for c in project.characters:
            if c not in parts:
                parts.append(c)
            if len(parts) >= 2:
                break
    return parts


async def stream_scene_improv(
    project: ProjectState,
    scene: SceneCard,
    take: TheaterTake,
    max_turns: int = 5,
    router: LLMRouter | None = None,
) -> AsyncIterator[dict[str, Any]]:
    """Run Fog-of-War theater improvisation and yield live SSE-ready event dicts."""
    active_router = router or LLMRouter()
    participants = _get_participants(project, scene)
    dossiers = [d for d in project.research_dossiers if d.id in scene.attached_dossier_ids]
    sensory_pool = [s for d in dossiers for s in d.iceberg_sensory_slices][:4]
    anachronism_guards = [g for d in dossiers for g in d.anachronism_guards][:4]

    # Live multi-agent per-turn loop when using real LLM; rich demo batch when in demo mode
    target = active_router.resolve_target("character")
    if target["used_demo"]:
        raw, _ = await active_router.call_json(
            role="character",
            system_prompt="",
            user_prompt="",
            task_name="step6_theater_batch",
            demo_context={
                "seed_idea": project.seed_idea,
                "scene": scene.model_dump(),
                "participants": [p.model_dump() for p in participants],
                "mood_directive": take.mood_directive,
            },
        )
        new_turns = [TheaterTurn.model_validate(t) for t in raw.get("turns", [])]
        take.turns = []
        for turn in new_turns:
            take.turns.append(turn)
            yield {"event": "turn", "data": turn.model_dump()}
            await asyncio.sleep(0.18)

        take.completed = bool(raw.get("completed", True))
        take.value_turn_achieved = bool(raw.get("value_turn_achieved", True))
        reb_raw = raw.get("rebellion")
        if reb_raw and reb_raw.get("triggered"):
            take.rebellion = RebellionProposal.model_validate(reb_raw)
            yield {"event": "rebellion", "data": take.rebellion.model_dump()}
        yield {
            "event": "done",
            "data": {"take_id": take.id, "completed": take.completed, "value_turn_achieved": take.value_turn_achieved, "used_demo": True},
        }
        return

    # Live mode: iterate turns strictly isolating each actor's epistemic brief!
    take.turns = []
    actors = participants[:2] if len(participants) >= 2 else participants
    for idx in range(1, max_turns + 1):
        # At turn 3, inject a subtle researched environmental complication from the Director
        if idx == 3 and sensory_pool:
            dir_turn = TheaterTurn(
                turn_index=len(take.turns) + 1,
                speaker_id="director",
                speaker_name="舞台导演",
                kind="director_event",
                external_action=f"【考据细节扰动】{sensory_pool[0]}",
                dialogue="",
                value_progress_note="导演投喂环境扰动，打破对话僵局",
            )
            take.turns.append(dir_turn)
            yield {"event": "turn", "data": dir_turn.model_dump()}

        actor = actors[(idx - 1) % len(actors)]
        yield {
            "event": "status",
            "data": {"message": f"演员「{actor.name}」正在基于认知盲区与潜台词酝酿第 {idx} 轮接戏..."},
        }
        brief = build_character_epistemic_brief(project, actor.id, take.turns)
        sys_prompt = (
            f"你正在【盲盒剧场】中扮演角色「{actor.name}」（斯坦尼斯拉夫斯基双轨表演）。\n"
            f"底层背景：{actor.background}\n创伤 Ghost：{actor.ghost_wound}\n核心谎言 Lie：{actor.core_lie}\n"
            f"外在欲望 Want：{actor.want}\n私密议程：{actor.private_agenda}\n语言指纹：{actor.idiolect}\n"
            f"表演情绪基调：{take.mood_directive}\n"
            f"时代红线禁忌（严禁出现）：{'；'.join(anachronism_guards) or '保持时代语感一致'}\n"
            "【绝对铁律】你不知道大纲后续，也看不到对方的内心潜台词，只能依据下方【你的认知边界】做出自然反应。"
            "严格输出 JSON：{{\"internal_subtext\": \"真实意图与防备\", \"external_action\": \"克制的微动作与眼神\", \"dialogue\": \"口头台词\", \"value_progress_note\": \"本轮局势变化\"}}。"
        )
        usr_prompt = (
            f"规定情境：{scene.given_circumstances}\n"
            f"可利用感官道具：{json.dumps(sensory_pool, ensure_ascii=False)}\n"
            f"你的认知边界与可见历史：{json.dumps(brief, ensure_ascii=False)}\n"
            f"请给出「{actor.name}」的本轮双轨表演。"
        )
        turn_data, _ = await active_router.call_json(
            role="character",
            system_prompt=sys_prompt,
            user_prompt=usr_prompt,
            task_name="step6_theater_turn",
            demo_context={},
        )
        turn_dict = turn_data if isinstance(turn_data, dict) else {}
        t_obj = TheaterTurn(
            turn_index=len(take.turns) + 1,
            speaker_id=actor.id,
            speaker_name=actor.name,
            kind="character",
            internal_subtext=str(turn_dict.get("internal_subtext") or ""),
            external_action=str(turn_dict.get("external_action") or ""),
            dialogue=str(turn_dict.get("dialogue") or ""),
            value_progress_note=str(turn_dict.get("value_progress_note") or ""),
        )
        take.turns.append(t_obj)
        yield {"event": "turn", "data": t_obj.model_dump()}

    take.completed = True
    take.value_turn_achieved = True
    yield {
        "event": "done",
        "data": {"take_id": take.id, "completed": True, "value_turn_achieved": True, "used_demo": False},
    }


async def suggest_complications(
    project: ProjectState,
    scene: SceneCard,
    take: TheaterTake,
    router: LLMRouter | None = None,
) -> list[dict[str, str]]:
    active_router = router or LLMRouter()
    dossiers = [d for d in project.research_dossiers if d.id in scene.attached_dossier_ids]
    sensory = [s for d in dossiers for s in d.iceberg_sensory_slices]

    sys_prompt = "你是片场舞台导演。绝不替角色写台词，只设计 3 个结合考据感官细节的突发并发症或私密线索递送方案。"
    usr_prompt = f"""场景：{scene.title}（{scene.given_circumstances}）
感官考据池：{json.dumps(sensory, ensure_ascii=False)}
最近对话：{json.dumps([t.dialogue for t in take.turns[-3:]], ensure_ascii=False)}
返回 JSON `{{"cards": [{{"id": "comp_1", "title": "...", "kind": "director_event|director_whisper", "content": "...", "theory_tag": "..."}}]}}`（严格 3 张）。"""

    raw, _ = await active_router.call_json(
        role="architect",
        system_prompt=sys_prompt,
        user_prompt=usr_prompt,
        task_name="step6_complications",
        demo_context={"scene": scene.model_dump(), "sensory": sensory},
    )
    return list((raw or {}).get("cards", []))[:3]


async def inject_intervention_and_react(
    project: ProjectState,
    scene: SceneCard,
    take: TheaterTake,
    kind: str,
    content: str,
    target_character_id: str | None = None,
    speaker_id: str | None = None,
    router: LLMRouter | None = None,
) -> list[TheaterTurn]:
    """Append a director event, private whisper, or human cameo line, then run character reactions."""
    active_router = router or LLMRouter()
    participants = _get_participants(project, scene)
    added: list[TheaterTurn] = []

    if kind == "human_cameo":
        actor = next((c for c in participants if c.id == speaker_id), participants[0] if participants else None)
        t_in = TheaterTurn(
            turn_index=len(take.turns) + 1,
            speaker_id=actor.id if actor else "human",
            speaker_name=f"{actor.name}（你亲自客串）" if actor else "用户客串",
            kind="human_cameo",
            internal_subtext="由创作者亲自接管本轮表演。",
            external_action="眼神微凝，接过话头——",
            dialogue=content,
            value_progress_note="创作者下场介入",
        )
    elif kind == "director_whisper":
        target_char = next((c for c in participants if c.id == target_character_id), participants[0] if participants else None)
        t_in = TheaterTurn(
            turn_index=len(take.turns) + 1,
            speaker_id="director",
            speaker_name=f"私密线索 → {target_char.name if target_char else '角色'}",
            kind="director_whisper",
            external_action=f"【仅 {target_char.name if target_char else '目标'} 可见】{content}",
            dialogue="",
            target_character_id=target_char.id if target_char else None,
            value_progress_note="注入认识论私密线索",
        )
    else:
        t_in = TheaterTurn(
            turn_index=len(take.turns) + 1,
            speaker_id="director",
            speaker_name="舞台导演",
            kind="director_event",
            external_action=f"【突发并发症】{content}",
            dialogue="",
            value_progress_note="导演强行加压",
        )

    take.turns.append(t_in)
    added.append(t_in)

    raw, _ = await active_router.call_json(
        role="character",
        system_prompt="请根据刚才插入的导演事件或台词，续写 2 轮角色自然反应（保持双轨表演 JSON 数组，字段 `turns`）。",
        user_prompt=f"新增事件：{json.dumps(t_in.model_dump(), ensure_ascii=False)}\n角色列表：{[p.name for p in participants]}",
        task_name="step6_reaction",
        demo_context={
            "participants": [p.model_dump() for p in participants],
            "intervention": t_in.model_dump(),
            "next_index": len(take.turns) + 1,
        },
    )
    for rt in (raw or {}).get("turns", [])[:2]:
        rt["turn_index"] = len(take.turns) + 1
        t_obj = TheaterTurn.model_validate(rt)
        take.turns.append(t_obj)
        added.append(t_obj)
    return added


def resolve_rebellion(
    project: ProjectState,
    scene: SceneCard,
    take: TheaterTake,
    choice: str,
) -> str:
    """Resolve a Character Rebellion proposal by adapting the plot or increasing dramatic pressure."""
    if not take.rebellion:
        return "当前场次没有待处理的角色反叛提案。"

    take.rebellion.resolution = "adapt" if choice == "adapt" else "pressure"
    if choice == "adapt":
        scene.objective_summary += f" [已顺应角色涌现：{take.rebellion.emergent_direction}]"
        return f"已顺应「{take.rebellion.rebel_character_name}」的自然涌现，并回写本场与后续走向备注。"
    else:
        ev = TheaterTurn(
            turn_index=len(take.turns) + 1,
            speaker_id="director",
            speaker_name="舞台导演",
            kind="director_event",
            external_action="【加大必然性压力】门外暗哨陡然撞帘而入，留给双方退让的空间彻底归零，被迫在生死一线间亮出底牌。",
            dialogue="",
            value_progress_note="导演强化外部压力拉回主线",
        )
        take.turns.append(ev)
        return "已注入升级版外部压力事件，强制提高必然性并收束冲突。"
