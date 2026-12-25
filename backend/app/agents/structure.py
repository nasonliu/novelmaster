"""Step 2: Dual-track Narratology Architect (Fabula vs. Syuzhet / Discourse)."""

from __future__ import annotations

import json

from app.llm.router import LLMRouter
from app.models.schemas import DiscourseUnit, FabulaEvent, ProjectState
from app.theory.presets import get_school


async def generate_narrative_structure(
    project: ProjectState,
    router: LLMRouter | None = None,
) -> tuple[list[FabulaEvent], list[DiscourseUnit], bool]:
    active_router = router or LLMRouter()
    school = get_school(project.literary_school_id)
    cfg = project.narrative_config

    system_prompt = (
        "你是精通热奈特《叙事话语》与俄国形式主义的结构大师。你严格区分：\n"
        "1. 故事层（Fabula）：事件按真实时间与因果顺叙排列；\n"
        "2. 话语层（Syuzhet / Discourse）：读者真正看到的剪辑顺序，灵活运用多视点(Multi-POV)、"
        "明暗双线、古今双时空、开篇倒叙强钩子、碎片插叙、环形结构与时距变速(概要/场景/停顿/省略)。\n"
        f"{school['prompt_directive']}"
    )
    user_prompt = f"""选定提案：{json.dumps(project.selected_logline.model_dump() if project.selected_logline else {}, ensure_ascii=False)}
灵感种子：{project.seed_idea}
叙事结构参数：
- 视角模式：{cfg.pov_mode}
- 时间线技法（必须切实体现！）：{cfg.timeline_modes}
- 故事骨架：{cfg.structure_skeleton}
- 规划核心场次/集数：{cfg.episode_count}

请输出 JSON 对象（严格控制精炼度：fabula_events 6–8 条，discourse_units 严格 {cfg.episode_count} 条；每条 summary 不超过 70 字，rationale 不超过 55 字）：
{{
  "fabula_events": [
    {{"id": "fab_1", "chrono_order": 1, "time_label": "真实时间", "strand": "A线/B线/A/B合流", "title": "...", "summary": "精炼因果概述", "key_characters": ["角色1"], "causal_trigger": "前因"}}
  ],
  "discourse_units": [
    {{"id": "disc_1", "discourse_order": 1, "fabula_event_id": "fab_x", "label": "第1场 · ...", "narrative_device": "开篇倒叙/B线平行切入/碎片插叙/正叙等", "pov_character_name": "本场视角角色", "duration_mode": "summary|scene|pause|ellipsis", "rationale": "简明剪辑理由"}}
  ]
}}"""

    raw, meta = await active_router.call_json(
        role="architect",
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        task_name="step2_structure",
        demo_context={
            "seed_idea": project.seed_idea,
            "selected_logline": project.selected_logline.model_dump() if project.selected_logline else {},
            "narrative_config": cfg.model_dump(),
        },
    )
    fabula = [FabulaEvent.model_validate(e) for e in (raw or {}).get("fabula_events", [])]
    discourse = [DiscourseUnit.model_validate(u) for u in (raw or {}).get("discourse_units", [])]
    return fabula, discourse, bool(meta["used_demo"])


def reorder_discourse_units(
    project: ProjectState,
    ordered_ids: list[str],
) -> list[DiscourseUnit]:
    """Reorder the Discourse track without mutating canonical Fabula chronological order."""
    by_id = {u.id: u for u in project.discourse_units}
    reordered: list[DiscourseUnit] = []
    for uid in ordered_ids:
        if uid in by_id:
            reordered.append(by_id.pop(uid))
    reordered.extend(by_id.values())
    for idx, unit in enumerate(reordered, start=1):
        unit.discourse_order = idx
    project.discourse_units = reordered
    return reordered
