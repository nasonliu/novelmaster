"""Step 7: Decoupled Multi-Part Pure-Text Novel Engine + Screenplay/AI Comic-Drama Transmuter."""

from __future__ import annotations

import json
import re
from typing import Any

from app.llm.router import LLMRouter
from app.models.schemas import (
    CharacterProfile,
    OutputMode,
    ProjectState,
    SceneCard,
    SceneDeliverable,
    SceneVisualAsset,
    StoryboardSheetPrompt,
    StoryboardShot,
    TheaterTake,
)
from app.services.anti_slop import DEFAULT_AI_SLOP_PHRASES
from app.services.continuity import build_continuity_prompt_block
from app.services.entities import archive_deliverable_snapshot, format_glossary_prompt_block
from app.theory.presets import get_prose_style, get_school


def compose_shot_prompts(
    shot_raw: dict[str, Any],
    project: ProjectState,
    location_asset: SceneVisualAsset | None,
    present_chars: list[CharacterProfile],
) -> StoryboardShot:
    """Deterministically inject locked Style + Scene Anchor + Character Anchors into every shot prompt."""
    style = project.visual_style_lock
    style_en = style.style_prompt_en
    style_zh = style.style_prompt_zh
    neg = style.negative_prompt

    loc_anchor_en = location_asset.visual_anchor_en if location_asset else ""
    char_anchors_en = [c.visual_anchor_en for c in present_chars if c.visual_anchor_en]
    char_names = [c.name for c in present_chars]

    base_en = (shot_raw.get("frame_en") or shot_raw.get("frame_image_prompt_en") or "").strip()
    base_zh = (shot_raw.get("frame_zh") or shot_raw.get("frame_image_prompt_zh") or "").strip()
    end_en = (shot_raw.get("end_en") or shot_raw.get("end_frame_image_prompt_en") or "").strip()

    en_parts = [style_en]
    if base_en:
        en_parts.append(base_en)
    if loc_anchor_en and loc_anchor_en.lower() not in base_en.lower():
        en_parts.append(f"setting anchor: {loc_anchor_en}")
    for anchor in char_anchors_en:
        short_key = anchor.split(",")[0].strip().lower()
        if short_key and short_key not in base_en.lower():
            en_parts.append(f"character anchor: {anchor}")

    zh_parts = [style_zh]
    if base_zh:
        zh_parts.append(base_zh)
    if char_names:
        zh_parts.append(f"出场人物视觉一致：{', '.join(char_names)}")
    if location_asset and location_asset.name not in base_zh:
        zh_parts.append(f"场景锚点：{location_asset.name}")

    end_parts = [style_en, end_en or base_en]
    if loc_anchor_en and loc_anchor_en.lower() not in (end_en or "").lower():
        end_parts.append(f"setting anchor: {loc_anchor_en}")

    return StoryboardShot(
        shot_number=int(shot_raw.get("shot_number", 1)),
        duration_sec=float(shot_raw.get("duration_sec", 4.0)),
        shot_size=str(shot_raw.get("shot_size", "中景")),
        camera_angle=str(shot_raw.get("camera_angle", "平视")),
        camera_movement=str(shot_raw.get("camera_movement", "缓慢推进")),
        visual_focus=str(shot_raw.get("visual_focus", "")),
        storyboard_script_prompt=str(shot_raw.get("storyboard_script_prompt", "")),
        frame_image_prompt_zh="，".join(zh_parts),
        frame_image_prompt_en=", ".join(p for p in en_parts if p),
        end_frame_image_prompt_en=", ".join(p for p in end_parts if p),
        negative_prompt=str(shot_raw.get("negative_prompt") or neg),
        i2v_motion_prompt_zh=str(shot_raw.get("i2v_zh") or shot_raw.get("i2v_motion_prompt_zh") or ""),
        i2v_motion_prompt_en=str(shot_raw.get("i2v_en") or shot_raw.get("i2v_motion_prompt_en") or ""),
        speaker_name=str(shot_raw.get("speaker_name", "")),
        dialogue_line=str(shot_raw.get("dialogue_line", "")),
        voice_direction=str(shot_raw.get("voice_direction", "")),
        narration=str(shot_raw.get("narration", "")),
        sfx=str(shot_raw.get("sfx", "")),
        bgm_mood=str(shot_raw.get("bgm_mood", "")),
        present_character_names=list(shot_raw.get("present") or shot_raw.get("present_character_names") or char_names),
    )


def _strip_meta_headings(text: str) -> str:
    cleaned = re.sub(r"^```(?:markdown|text)?\s*|\s*```$", "", (text or "").strip(), flags=re.IGNORECASE)
    lines = [ln for ln in cleaned.splitlines() if not re.match(r"^\s*(?:#{1,4}\s+|【?第[一二三四]部分】?\s*$)", ln)]
    return "\n".join(lines).strip()


def _level_desc(val: int, low: str, mid: str, high: str) -> str:
    if val < 40:
        return low
    if val > 70:
        return high
    return mid


def _build_style_and_description_block(
    project: ProjectState,
    scene: SceneCard,
    loc_asset: SceneVisualAsset | None,
    style_instruction: str = "",
) -> str:
    sp = project.prose_style_profile
    prose_preset = get_prose_style(sp.preset_id)

    env_txt = _level_desc(sp.environment_depth, "环境点到为止", "环境与行动交织", "充分铺陈空间格局、光影色温、气候湿度与远近声音纵深")
    obj_txt = _level_desc(sp.object_texture, "器物简洁带过", "适度描摹关键器物", "精细写实器物材质、磨损痕迹、行业工序与操作手感")
    era_txt = _level_desc(sp.era_atmosphere, "聚焦核心双人场", "适当交代周围环境", "饱满展现时代制度约束、票证规矩、周围群像烟火与社会呼吸感")
    psy_txt = _level_desc(sp.psychology_depth, "纯外化行为白描", "克制点染内心波动", "深入描摹聚焦人物的心思折返、记忆联想、犹豫误判与潜台词暗流")
    rhythm_txt = _level_desc(sp.sentence_rhythm, "短句冷切有力", "长短句错落有致", "舒缓绵长复句、层次丰厚")
    dial_txt = _level_desc(sp.dialogue_ratio, "叙述与描写主导", "叙述与对白均衡", "高密度对白博弈驱动")

    blocks = [
        f"【选定文风流派】{prose_preset['name']}（{prose_preset.get('category', '')} · {prose_preset.get('reference_flavor', '')}）",
        f"核心指令：{prose_preset['directive']}",
        (
            "【六维描写与语感配比】\n"
            f"- 环境与空间铺陈（{sp.environment_depth}/100）：{env_txt}\n"
            f"- 器物与行业质感（{sp.object_texture}/100）：{obj_txt}\n"
            f"- 时代背景与群像烟火（{sp.era_atmosphere}/100）：{era_txt}\n"
            f"- 心理层次与潜台词（{sp.psychology_depth}/100）：{psy_txt}\n"
            f"- 句式节奏（{sp.sentence_rhythm}/100）：{rhythm_txt}\n"
            f"- 对白占比（{sp.dialogue_ratio}/100）：{dial_txt}"
        ),
    ]

    merged_note = "；".join(x for x in (sp.custom_notes.strip(), style_instruction.strip()) if x)
    if merged_note:
        blocks.append(f"【作者额外定调要求】{merged_note}")

    if sp.locked and sp.style_anchor_excerpt and sp.calibrated_scene_id != scene.id:
        blocks.append(
            "【已锁定第一章文风 DNA 参考范本（请延续其语感、节奏与描写颗粒度，禁止照抄剧情）】\n"
            f"{sp.style_anchor_excerpt}"
        )

    # Anti-Slop red/black lists & sample imitation DNA
    if sp.imitation_summary or sp.imitation_rules:
        im_lines = [f"【样章拆书仿写规则{(' · ' + sp.imitation_sample_title) if sp.imitation_sample_title else ''}】"]
        if sp.imitation_summary:
            im_lines.append(sp.imitation_summary)
        for r in sp.imitation_rules[:5]:
            im_lines.append(f"- {r}")
        blocks.append("\n".join(im_lines))

    if sp.preferred_motifs:
        blocks.append("【红榜鼓励技法/意象】" + "、".join(sp.preferred_motifs[:12]))

    banned = list(dict.fromkeys([p for p, _ in DEFAULT_AI_SLOP_PHRASES[:18]] + list(sp.banned_phrases or [])))
    if banned and sp.anti_slop_strictness > 0:
        blocks.append(f"【去 AI 味黑名单（严格度 {sp.anti_slop_strictness}/100，严禁出现以下套话）】" + "、".join(banned[:28]))

    # Proper-Noun Variable Glossary (global consistency + forbidden former names)
    glossary_block = format_glossary_prompt_block(project)
    if glossary_block:
        blocks.append(glossary_block)

    # Continuity Ledger (incoming character chapter states + due/overdue foreshadowing)
    continuity_block = build_continuity_prompt_block(project, scene)
    if continuity_block:
        blocks.append(continuity_block)

    # Grounded World/Scene/Prop/Dossier context for rich authentic descriptions
    env_assets = []
    if loc_asset:
        env_assets.append(
            f"主场景「{loc_asset.name}」（{loc_asset.era_and_location}）：{loc_asset.scene_description}；"
            f"光影：{loc_asset.lighting_mood}；可自然融入的考据细节：{'、'.join(loc_asset.researched_details)}"
        )
    if project.prop_assets:
        props_line = "；".join(f"「{p.name}」：{p.prop_description}" for p in project.prop_assets[:3])
        env_assets.append(f"关键道具：{props_line}")
    if project.world_rules:
        rules_line = "；".join(f"「{r.title}」：{r.rule_statement}（后果：{r.social_consequence}）" for r in project.world_rules[:3])
        env_assets.append(f"世界与制度规则：{rules_line}")
    if env_assets:
        blocks.append("【必须自然织入的环境、器物与时代背景素材（严禁生硬科普）】\n" + "\n".join(env_assets))

    # Previous chapter closing continuity
    sacred = sorted(
        [s for s in project.scene_cards if (s.worldline_status or "sacred") == "sacred"],
        key=lambda x: x.discourse_order,
    )
    idx = next((i for i, s in enumerate(sacred) if s.id == scene.id), -1)
    if idx > 0:
        prev_deliv = project.deliverables_by_scene.get(sacred[idx - 1].id)
        if prev_deliv and prev_deliv.novel_prose:
            blocks.append(
                f"【上一章（{sacred[idx - 1].title}）结尾 400 字（用于自然衔接气氛与线索）】\n"
                f"{prev_deliv.novel_prose[-400:]}"
            )

    return "\n\n".join(blocks)


def _prepare_scene_context(project: ProjectState, scene: SceneCard, take: TheaterTake | None):
    loc_asset = next((s for s in project.scene_assets if s.id == scene.location_asset_id), None)
    if not loc_asset and project.scene_assets:
        loc_asset = project.scene_assets[0]

    by_id = {c.id: c for c in project.characters}
    by_name = {c.name: c for c in project.characters}
    participants = [by_id[cid] for cid in scene.participant_ids if cid in by_id] or project.characters[:2]
    pov_char = by_id.get(scene.pov_character_id) or (participants[0] if participants else None)
    pov_name = pov_char.name if pov_char else "主角"

    filtered_script = []
    for t in (take.turns if take else []):
        entry: dict[str, Any] = {
            "speaker": t.speaker_name,
            "kind": t.kind,
            "external_action": t.external_action,
            "dialogue": t.dialogue,
        }
        if t.speaker_id == (pov_char.id if pov_char else ""):
            entry["pov_internal_feeling"] = t.internal_subtext
        filtered_script.append(entry)

    dossiers = [d for d in project.research_dossiers if d.id in scene.attached_dossier_ids]
    if not dossiers:
        dossiers = project.research_dossiers[:2]
    facts = [vf.fact for d in dossiers for vf in d.verified_facts][:4]
    sensory_slices = [s for d in dossiers for s in d.iceberg_sensory_slices][:5]
    guards = [g for d in dossiers for g in d.anachronism_guards][:5]

    return loc_asset, by_name, participants, pov_name, filtered_script, facts, sensory_slices, guards


async def generate_novel_chapter_prose(
    project: ProjectState,
    scene: SceneCard,
    take: TheaterTake | None,
    style_instruction: str = "",
    router: LLMRouter | None = None,
) -> tuple[str, bool]:
    """Pure-text multi-part streaming novel chapter generator honoring chapter_word_target and rich descriptions."""
    active_router = router or LLMRouter()
    school = get_school(project.literary_school_id)
    (
        loc_asset,
        _by_name,
        participants,
        pov_name,
        filtered_script,
        facts,
        sensory_slices,
        guards,
    ) = _prepare_scene_context(project, scene, take)

    style_and_desc = _build_style_and_description_block(project, scene, loc_asset, style_instruction)
    target_words = max(800, int(project.book_length.chapter_word_target or 3000))

    if target_words <= 1800:
        part_targets = [target_words]
    elif target_words <= 3800:
        p1 = int(target_words * 0.5)
        part_targets = [p1, target_words - p1]
    else:
        p1 = int(target_words * 0.34)
        p2 = int(target_words * 0.33)
        part_targets = [p1, p2, target_words - p1 - p2]

    char_brief = json.dumps(
        [
            {
                "name": c.name,
                "archetype": c.archetype,
                "appearance": c.appearance_description,
                "costume": c.costume_and_props,
                "idiolect": c.idiolect,
                "want": c.want,
            }
            for c in participants
        ],
        ensure_ascii=False,
    )

    system_prompt = (
        "你是顶级长篇中文小说家。你严格输出**纯文学正文**（不要输出 JSON、不要输出小节标题、不要输出任何“第一部分/字数说明/创作注释”）。\n"
        "铁律：\n"
        "1. 严格守住聚焦视角（POV）：绝不偷写非 POV 角色的内心独白；\n"
        "2. 拒绝干瘪剧本杀对白：必须有丰厚的空间环境、气候光线、气味声音、器物磨损、行业流程、周围群像烟火与心理层次；\n"
        "3. 考据必须化为人物动作与感官体验（展示而非告知，禁止百科式讲解）；\n"
        f"4. 遵循文学流派规则：{school['prompt_directive']}"
    )

    total_parts = len(part_targets)
    written_parts: list[str] = []
    used_demo = False

    for idx, p_words in enumerate(part_targets, start=1):
        task_name = f"step7_novel_part{idx}"
        if total_parts == 1:
            stage_goal = (
                f"一次性写完本章完整正文，目标约 **{p_words} 字**（请务必写足篇幅与细节，不要压缩成几百字梗概）。"
                "结构：开篇铺陈环境空间与时代氛围 → 器物试探与对话交锋 → 价值电荷翻转与余韵/悬念章尾。"
            )
        elif idx == 1:
            stage_goal = (
                f"本章全长目标 {target_words} 字，现在写 **第 1/{total_parts} 段（目标约 {p_words} 字）**。\n"
                "本段重点：**重笔铺陈时代环境、空间纵深、光影气候、周围群像声响、器物细节与制度压迫感**，"
                "自然引入主角与对手的初步碰面和试探，**停在冲突即将升级的临界点，严禁提前收束本章或写结尾**！"
            )
        elif idx < total_parts:
            stage_goal = (
                f"现在无缝续写本章 **第 {idx}/{total_parts} 段（目标约 {p_words} 字）**。\n"
                "严格承接上文末尾语境与情绪，**禁止重复上文已写过的句子**。"
                "本段重点：借关键器物或环境异变推进核心博弈、拉深心理折返与潜台词暗流，将张力推向高点，停在转折悬崖边。"
            )
        else:
            stage_goal = (
                f"现在无缝续写本章 **第 {idx}/{total_parts} 段（收尾段，目标约 {p_words} 字）**。\n"
                "严格承接上文末尾语境，**禁止重复上文**。"
                f"本段重点：完成麦基价值电荷翻转（{scene.value_axis}: {scene.value_start} → {scene.value_end}），"
                "让环境光影与器物细节回扣开篇，在人物余震与章尾悬念处收束。"
            )

        prev_tail = ("\n\n".join(written_parts))[-1000:] if written_parts else ""
        prev_block = f"【已写上文末尾（请从此处无缝续写，禁止重复）】\n{prev_tail}\n\n" if prev_tail else ""

        user_prompt = (
            f"章节：{scene.title}（全书规划第 {scene.discourse_order} 章 / 预计 {project.book_length.planned_chapters} 章）\n"
            f"聚焦视角 POV：{pov_name}\n"
            f"规定情境：{scene.given_circumstances}\n"
            f"冲突导火索：{scene.inciting_pressure}\n"
            f"价值翻转目标：{scene.value_axis}（{scene.value_start} → {scene.value_end}）\n\n"
            f"{style_and_desc}\n\n"
            f"【出场人物外貌、服饰与语言指纹】\n{char_brief}\n\n"
            f"【考据事实与冰山五感切片】\n事实：{json.dumps(facts, ensure_ascii=False)}\n感官切片：{json.dumps(sensory_slices, ensure_ascii=False)}\n时代红线禁忌：{json.dumps(guards, ensure_ascii=False)}\n\n"
            f"【盲盒剧场表演素材（供改编扩写，切忌照抄成剧本）】\n{json.dumps(filtered_script, ensure_ascii=False)}\n\n"
            f"{prev_block}"
            f"【本段任务】\n{stage_goal}\n请直接输出纯小说正文："
        )

        text, meta = await _call_text_safe(
            active_router,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            task_name=task_name,
            demo_context={
                "scene": scene.model_dump(),
                "location_asset": loc_asset.model_dump() if loc_asset else {},
                "pov_name": pov_name,
            },
            max_tokens=max(4096, int(p_words * 2.5)),
        )
        used_demo = used_demo or bool(meta["used_demo"])
        cleaned = _strip_meta_headings(text)
        if cleaned:
            written_parts.append(cleaned)

    return "\n\n".join(written_parts).strip(), used_demo


async def _call_text_safe(
    active_router: LLMRouter,
    *,
    system_prompt: str,
    user_prompt: str,
    task_name: str,
    demo_context: dict[str, Any],
    max_tokens: int,
) -> tuple[str, dict[str, Any]]:
    return await active_router.call_text(
        role="writer",
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        task_name=task_name,
        demo_context=demo_context,
        max_tokens=max_tokens,
    )


async def expand_novel_chapter_prose(
    project: ProjectState,
    scene: SceneCard,
    existing_prose: str,
    focus: str = "full",
    target_words: int | None = None,
    router: LLMRouter | None = None,
) -> tuple[str, bool]:
    """Enrich an existing novel chapter with deeper environment, objects, era atmosphere, or psychology."""
    active_router = router or LLMRouter()
    loc_asset = next((s for s in project.scene_assets if s.id == scene.location_asset_id), None)
    if not loc_asset and project.scene_assets:
        loc_asset = project.scene_assets[0]
    goal_words = max(1200, int(target_words or project.book_length.chapter_word_target or 3000))
    focus_map = {
        "environment": "重点补足环境与空间铺陈：气候湿度、光影色温、建筑结构、远近声音层次与氛围转场",
        "objects": "重点深挖器物与时代背景：器物材质磨损、气味触感、行业工序流程、票证规矩与周围群像烟火",
        "psychology": "重点拉长心理暗流与潜台词：聚焦角色的心思折返、记忆联想、动作停顿、欲言又止与情绪余震",
        "full": "全面深度扩写丰满：均衡强化环境氛围、器物行业肌理、时代群像背景与人物心理潜台词",
    }
    focus_directive = focus_map.get(focus, focus_map["full"])
    style_block = _build_style_and_description_block(project, scene, loc_asset)

    system_prompt = (
        "你是资深长篇文学精修与扩写主编。请保留原作所有剧情节点、人物关系与核心对话逻辑，"
        "对正文做有机丰满与场景织密，直接输出**扩写后的完整纯小说正文**（严禁加注释、小标题或字数说明）。"
    )
    user_prompt = (
        f"章节：{scene.title}\n"
        f"扩写重点：{focus_directive}\n"
        f"目标字数：约 **{goal_words} 字**（当前约 {len(existing_prose.replace(chr(10), '').replace(' ', ''))} 字）\n\n"
        f"{style_block}\n\n"
        f"【待扩写原稿】\n{existing_prose}\n\n"
        "请直接输出扩写后的完整纯小说正文："
    )
    text, meta = await active_router.call_text(
        role="writer",
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        task_name="step7_novel_expand",
        demo_context={"existing_prose": existing_prose, "focus": focus},
        max_tokens=max(4096, int(goal_words * 2.5)),
    )
    return _strip_meta_headings(text), bool(meta["used_demo"])


async def rewrite_selection_prose(
    project: ProjectState,
    scene: SceneCard,
    full_prose: str,
    selected_text: str,
    mode: str = "custom",
    instruction: str = "",
    router: LLMRouter | None = None,
) -> tuple[str, str, bool]:
    """Rewrite only a selected span inside full_prose and return (rewritten_span, candidate_full_prose, used_demo)."""
    active_router = router or LLMRouter()
    target = (selected_text or "").strip()
    if not target:
        raise ValueError("请先选中需要局部改写的文本片段。")
    if target not in full_prose:
        raise ValueError("所选片段在当前正文中未找到，请先保存最新手动修改后重试。")

    mode_map = {
        "environment": "强化环境空间、光影色温、气候与声音纵深",
        "objects": "深挖器物材质磨损、行业工序与时代背景肌理",
        "psychology": "深化聚焦人物内心折返、动作停顿与潜台词暗流",
        "anti_slop": "彻底清除 AI 套话与翻译腔，改为克制精准的具象白描",
        "custom": instruction.strip() or "润色节奏与文气，增强画面感",
    }
    goal = mode_map.get(mode, mode_map["custom"])
    if instruction.strip() and mode != "custom":
        goal = f"{goal}；补充要求：{instruction.strip()}"

    glossary_block = format_glossary_prompt_block(project)
    idx = full_prose.find(target)
    ctx_before = full_prose[max(0, idx - 220): idx]
    ctx_after = full_prose[idx + len(target): min(len(full_prose), idx + len(target) + 220)]

    system_prompt = (
        "你是顶级小说精修编辑。你只能改写用户【选中片段】，严禁输出上下文、引号包裹或任何解释，"
        "确保无缝嵌回前后文并严格使用本书现用专有名词。"
    )
    user_prompt = (
        f"章节：{scene.title}\n"
        f"改写目标：{goal}\n"
        f"{glossary_block}\n\n"
        f"【上文语境（仅参考，勿重复输出）】\n{ctx_before}\n\n"
        f"【待改写选中片段（仅输出改写后的此段）】\n{target}\n\n"
        f"【下文语境（仅参考，勿重复输出）】\n{ctx_after}\n\n"
        "请直接输出改写后的片段纯文本："
    )
    text, meta = await active_router.call_text(
        role="writer",
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        task_name="step7_selection_rewrite",
        demo_context={"selected_text": target, "mode": mode, "instruction": instruction},
        max_tokens=max(1024, int(len(target) * 3.0)),
    )
    span = _strip_meta_headings(text) or target
    candidate_full = full_prose.replace(target, span, 1)
    return span, candidate_full, bool(meta["used_demo"])


async def generate_scene_deliverables(
    project: ProjectState,
    scene: SceneCard,
    take: TheaterTake | None,
    modes: list[OutputMode] | None = None,
    style_instruction: str = "",
    router: LLMRouter | None = None,
) -> SceneDeliverable:
    active_router = router or LLMRouter()
    requested_modes = modes or project.output_modes or ["novel", "screenplay", "comic_drama"]
    school = get_school(project.literary_school_id)
    (
        loc_asset,
        by_name,
        participants,
        pov_name,
        filtered_script,
        _facts,
        sensory_slices,
        guards,
    ) = _prepare_scene_context(project, scene, take)

    existing = project.deliverables_by_scene.get(scene.id)
    if existing and "novel" in requested_modes and existing.novel_prose:
        archive_deliverable_snapshot(existing, "ai_generate", "AI 重新生成本章前自动快照")
    used_demo = False

    # 1. Pure-text multi-part streaming novel generation (decoupled from JSON!)
    if "novel" in requested_modes:
        novel_prose, n_demo = await generate_novel_chapter_prose(
            project,
            scene,
            take,
            style_instruction=style_instruction,
            router=active_router,
        )
        used_demo = used_demo or n_demo
    else:
        novel_prose = existing.novel_prose if existing else ""

    # 2. Screenplay + AI Comic-Drama Storyboard JSON call ONLY when requested
    need_av = "screenplay" in requested_modes or "comic_drama" in requested_modes
    screenplay = existing.screenplay_text if existing else ""
    comic_title = existing.comic_drama_title if existing else scene.title
    hook_3s = existing.opening_hook_3s if existing else ""
    cliff = existing.cliffhanger_ending if existing else ""
    grid_obj = existing.storyboard_grid_prompt if existing else None
    shots: list[StoryboardShot] = existing.shots if existing else []

    if need_av:
        av_system = (
            "你是电影编剧与 AI 漫剧分镜总导演。请把本场剧情与剧场素材转译为：\n"
            "1. 标准剧本（镜前可见动作 △ + 规范台词）；\n"
            "2. AI 漫剧分镜包（开篇 3 秒视觉钩子、集尾悬念卡点、4 格总览分镜图提示词 Grid Sheet 与 5 个连贯分镜，含首帧/尾帧生图提示词、图生视频 I2V 动态提示词、音效 SFX、配音情绪、BGM）。\n"
            f"{school['prompt_directive']}"
        )
        av_user = f"""目标输出：{[m for m in requested_modes if m != 'novel']}
场景标题：{scene.title}
价值翻转：{scene.value_axis}（{scene.value_start} → {scene.value_end}）
规定情境：{scene.given_circumstances}
压力导火索：{scene.inciting_pressure}
考据冰山细节切片：{json.dumps(sensory_slices, ensure_ascii=False)}
时代红线禁忌：{json.dumps(guards, ensure_ascii=False)}
主画风锁：{project.visual_style_lock.style_prompt_en}
场景视觉锚点：{loc_asset.visual_anchor_en if loc_asset else ''}
人物视觉锚点：{json.dumps([{"name": c.name, "anchor": c.visual_anchor_en} for c in participants], ensure_ascii=False)}
剧场表演素材：{json.dumps(filtered_script, ensure_ascii=False)}

请返回 JSON 对象（shots 严格 5 镜，每条提示词 ≤ 65 词）：
screenplay_text, comic_drama_title, opening_hook_3s, cliffhanger_ending,
storyboard_grid_prompt({{panel_count, grid_prompt_zh, grid_prompt_en, negative_prompt}}),
shots（数组，每项含 shot_number, duration_sec, shot_size, camera_angle, camera_movement, visual_focus, storyboard_script_prompt, frame_zh, frame_en, end_en, i2v_zh, i2v_en, speaker_name, dialogue_line, voice_direction, narration, sfx, bgm_mood, present）。"""

        raw, meta = await active_router.call_json(
            role="storyboard" if "comic_drama" in requested_modes else "writer",
            system_prompt=av_system,
            user_prompt=av_user,
            task_name="step7_deliverables",
            demo_context={
                "seed_idea": project.seed_idea,
                "scene": scene.model_dump(),
                "visual_style_lock": project.visual_style_lock.model_dump(),
                "location_asset": loc_asset.model_dump() if loc_asset else {},
                "participants": [p.model_dump() for p in participants],
                "pov_name": pov_name,
            },
            max_tokens=6144,
        )
        used_demo = used_demo or bool(meta["used_demo"])

        if "screenplay" in requested_modes:
            screenplay = str((raw or {}).get("screenplay_text", ""))
        if "comic_drama" in requested_modes:
            comic_title = str((raw or {}).get("comic_drama_title") or scene.title)
            hook_3s = str((raw or {}).get("opening_hook_3s", ""))
            cliff = str((raw or {}).get("cliffhanger_ending", ""))
            if (raw or {}).get("storyboard_grid_prompt"):
                grid_obj = StoryboardSheetPrompt.model_validate(raw["storyboard_grid_prompt"])
            new_shots: list[StoryboardShot] = []
            for s_raw in (raw or {}).get("shots", []):
                present_names = s_raw.get("present") or s_raw.get("present_character_names") or []
                matched_chars = [by_name[n] for n in present_names if n in by_name]
                if not matched_chars and present_names:
                    matched_chars = participants[:1]
                new_shots.append(compose_shot_prompts(s_raw, project, loc_asset, matched_chars))
            shots = new_shots

    return SceneDeliverable(
        scene_id=scene.id,
        source_take_id=take.id if take else "",
        novel_prose=novel_prose,
        novel_word_count=len(novel_prose.replace("\n", "").replace(" ", "")),
        screenplay_text=screenplay,
        comic_drama_title=comic_title,
        opening_hook_3s=hook_3s,
        cliffhanger_ending=cliff,
        storyboard_grid_prompt=grid_obj,
        shots=shots,
        critics=existing.critics if (existing and "novel" not in requested_modes) else [],
        used_demo=used_demo,
        manual_edited=existing.manual_edited if (existing and "novel" not in requested_modes) else False,
        manual_locked=existing.manual_locked if existing else False,
        revisions=list(existing.revisions) if existing else [],
    )
