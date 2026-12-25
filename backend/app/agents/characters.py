"""Step 4: Character Arcs (Ghost/Lie/Want/Need) + Visual Concept & Turnaround Sheet Prompts."""

from __future__ import annotations

import json

from app.llm.router import LLMRouter
from app.models.schemas import CharacterProfile, ProjectState, TraitSliders


async def generate_characters(
    project: ProjectState,
    router: LLMRouter | None = None,
) -> tuple[list[CharacterProfile], bool]:
    active_router = router or LLMRouter()
    style = project.visual_style_lock
    locked_notes = [d.locked_canon_note for d in project.research_dossiers if d.locked_canon_note]

    system_prompt = (
        "你是人物弧光设计师兼漫剧角色美术总监。每个核心圆形角色必须具备：\n"
        "- 创伤 Ghost、核心谎言 Lie、外在欲望 Want、内在需求 Need、弧光类型、语言指纹 Idiolect 与关系张力网；\n"
        "- 完整的视觉外貌、考据服饰道具描述、英文一致性定妆锚点 `visual_anchor_en`；\n"
        "- **人物定妆概念图提示词（中英）** 与 **人物三视图+表情差分设定表提示词（中英 Turnaround Sheet）**。"
    )
    user_prompt = f"""项目标题：{project.title}
梗概：{project.selected_logline.logline if project.selected_logline else project.seed_idea}
已锁定考据规则：{json.dumps(locked_notes, ensure_ascii=False)}
画风锁：{style.name} / {style.style_prompt_en}
反向词：{style.negative_prompt}

请输出 JSON 对象 `{{"characters": [...]}}`，严格 3 位核心对手戏角色（符合福斯特圆形人物与特鲁比对手网络）。保持精炼锐利：每项设定 1–2 句，concept_prompt / turnaround_sheet_prompt 各 ≤ 80 词。
字段务必齐全：id, name, role_tier, archetype, background, ghost_wound, core_lie, want, need, arc_type, idiolect, trait_sliders(restraint/candor/empathy/impulsiveness 0-100), relationships(最多2条), private_agenda, appearance_description, costume_and_props, signature_palette, concept_prompt_zh, concept_prompt_en, turnaround_sheet_prompt_zh, turnaround_sheet_prompt_en, negative_prompt, visual_anchor_en(10-18英文词)。"""

    raw, meta = await active_router.call_json(
        role="character",
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        task_name="step4_characters",
        demo_context={
            "seed_idea": project.seed_idea,
            "visual_style_lock": style.model_dump(),
        },
    )
    chars = [CharacterProfile.model_validate(c) for c in (raw or {}).get("characters", [])]
    return chars, bool(meta["used_demo"])


async def tune_character_sliders(
    project: ProjectState,
    character: CharacterProfile,
    sliders: TraitSliders,
    router: LLMRouter | None = None,
) -> tuple[CharacterProfile, bool]:
    active_router = router or LLMRouter()
    system_prompt = "你是人物对白与性格调优师。请根据新的性格滑块数值，重写该角色的语言指纹与微动作倾向，保持其他视觉锚点与 ID 不变。"
    user_prompt = f"""角色原档案：{json.dumps(character.model_dump(), ensure_ascii=False)}
新性格滑块（0-100）：{json.dumps(sliders.model_dump(), ensure_ascii=False)}
- restraint(隐忍度): 高=喜怒不形于色；低=情绪外放
- candor(直白度): 高=说话直接；低=善用潜台词/反问
- empathy(共情度): 高=易受旧情牵绊；低=冷峻计代价
- impulsiveness(冲动度): 高=敢掀桌赌命；低=谋定后动

请返回 JSON `{{"character": {{...完整更新后的CharacterProfile...}}}}`。"""

    raw, meta = await active_router.call_json(
        role="character",
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        task_name="step4_tune",
        demo_context={"character": character.model_dump(), "trait_sliders": sliders.model_dump()},
    )
    data = (raw or {}).get("character") or raw
    data["id"] = character.id
    data["trait_sliders"] = sliders.model_dump()
    return CharacterProfile.model_validate(data), bool(meta["used_demo"])
