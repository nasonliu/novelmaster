"""Comprehensive Pydantic v2 schemas for NovelMaster (叙事工坊)."""

from __future__ import annotations

import re
import uuid
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field, field_validator


def _coerce_str(val: Any) -> str:
    if val is None:
        return ""
    if isinstance(val, str):
        return val
    if isinstance(val, list):
        return "、".join(_coerce_str(x) for x in val if x is not None and str(x).strip())
    if isinstance(val, dict):
        return "；".join(f"{k}:{_coerce_str(v)}" for k, v in val.items() if v is not None)
    return str(val)


def _norm_duration(val: Any) -> str:
    s = str(val or "").strip().lower()
    if s in ("summary", "pause", "ellipsis", "scene"):
        return s
    if "概要" in s or "summary" in s:
        return "summary"
    if "停顿" in s or "慢镜头" in s or "pause" in s:
        return "pause"
    if "省略" in s or "ellipsis" in s:
        return "ellipsis"
    return "scene"


def _norm_polarity(val: Any) -> str:
    s = str(val or "").strip()
    if s in ("+", "-"):
        return s
    if "-" in s or "负" in s or "跌" in s:
        return "-"
    return "+"

OutputMode = Literal["novel", "screenplay", "comic_drama"]
LiterarySchoolId = Literal[
    "mckee_cinema",
    "oriental_tapestry",
    "bakhtin_polyphony",
    "hardboiled_mystery",
    "historical_realism",
]
PovMode = Literal["single_limited", "multi_pov", "rashomon_unreliable", "omniscient"]
TimelineMode = Literal[
    "chronological",
    "dual_strand",
    "parallel_eras",
    "in_medias_res",
    "intercalated_flashbacks",
    "circular",
]
StructureSkeleton = Literal[
    "mckee_three_act",
    "kishotenketsu",
    "classical_episodic",
    "short_drama_hooks",
]
DurationMode = Literal["summary", "scene", "pause", "ellipsis"]
RoleTier = Literal["round_lead", "round_support", "flat_npc"]
ArcType = Literal["positive_change", "fall_tragedy", "flat_impact", "disillusionment"]
EpistemicStatus = Literal["unknown", "suspected", "believed_false", "known"]
ForeshadowStatus = Literal["planted", "reinforced", "paid_off", "overdue"]
SceneTier = Literal["S", "A", "B"]
Polarity = Literal["+", "-"]
EntityCategory = Literal["character", "location", "prop", "term", "faction"]


class VisualStyleLock(BaseModel):
    id: str = "guofeng_impasto"
    name: str = "新国风电影厚涂"
    aspect_ratio: str = "16:9"
    style_prompt_zh: str = "新国风电影厚涂插画质感，宋明工笔骨法融合电影体积光，低饱和青灰与冷墨蓝基底，胶片颗粒与细腻材质肌理"
    style_prompt_en: str = (
        "Chinese cinematic painterly impasto illustration, Song-Ming refined linework, "
        "volumetric rim lighting, muted slate-indigo and ink-blue palette, subtle 35mm film grain, "
        "ultra-detailed fabric and architectural textures"
    )
    negative_prompt: str = (
        "lowres, blurry, watermark, signature, extra fingers, deformed hands, bad anatomy, "
        "modern clothing, neon cyberpunk clutter, plastic skin, text overlay, speech bubble"
    )


class LoglineOption(BaseModel):
    id: str
    title: str
    logline: str
    core_conflict: str
    moral_dilemma: str
    protagonist_hook: str
    visual_selling_point: str
    genre_tags: list[str] = Field(default_factory=list)
    theory_notes: str = ""


class NarrativeConfig(BaseModel):
    pov_mode: PovMode = "multi_pov"
    timeline_modes: list[TimelineMode] = Field(
        default_factory=lambda: ["in_medias_res", "dual_strand"]
    )
    structure_skeleton: StructureSkeleton = "mckee_three_act"
    episode_count: int = Field(default=6, ge=3, le=16)


class FabulaEvent(BaseModel):
    id: str = ""
    chrono_order: int = 1
    time_label: str = ""
    strand: str = "A线"
    title: str
    summary: str = ""
    key_characters: list[str] = Field(default_factory=list)
    causal_trigger: str = ""

    @field_validator("id", mode="before")
    @classmethod
    def _default_id(cls, v: Any) -> str:
        s = str(v or "").strip()
        return s or f"fab_{uuid.uuid4().hex[:6]}"

    @field_validator("chrono_order", mode="before")
    @classmethod
    def _coerce_chrono(cls, v: Any) -> int:
        try:
            return max(1, int(round(float(v))))
        except (TypeError, ValueError):
            return 1

    @field_validator("key_characters", mode="before")
    @classmethod
    def _coerce_chars(cls, v: Any) -> list[str]:
        if isinstance(v, str):
            return [x.strip() for x in re.split(r"[,，、;/]", v) if x.strip()]
        if isinstance(v, list):
            return [str(x).strip() for x in v if str(x).strip()]
        return []


class DiscourseUnit(BaseModel):
    id: str = ""
    discourse_order: int = 1
    fabula_event_id: str = ""
    label: str
    narrative_device: str = "正叙推进"
    pov_character_name: str = ""
    duration_mode: DurationMode = "scene"
    rationale: str = ""

    @field_validator("id", mode="before")
    @classmethod
    def _default_id(cls, v: Any) -> str:
        s = str(v or "").strip()
        return s or f"disc_{uuid.uuid4().hex[:6]}"

    @field_validator("discourse_order", mode="before")
    @classmethod
    def _coerce_order(cls, v: Any) -> int:
        try:
            return max(1, int(round(float(v))))
        except (TypeError, ValueError):
            return 1

    @field_validator("duration_mode", mode="before")
    @classmethod
    def _validate_duration(cls, v: Any) -> str:
        return _norm_duration(v)


class WorldRule(BaseModel):
    id: str
    domain: str
    title: str
    rule_statement: str
    social_consequence: str
    iceberg_hidden_layer: str = ""


class VerifiedFact(BaseModel):
    fact: str
    source: str = "文献常识 / 模型整理"
    confidence: Literal["high", "medium", "inferred"] = "medium"

    @field_validator("confidence", mode="before")
    @classmethod
    def _validate_confidence(cls, v: Any) -> str:
        s = str(v or "").strip().lower()
        return s if s in ("high", "medium", "inferred") else "medium"


class TransmutationOption(BaseModel):
    id: str = ""
    label: str
    realism_level: int = Field(default=3, ge=1, le=5)
    description: str = ""
    adaptation_technique: str = ""
    canonical_result: str = ""

    @field_validator("id", mode="before")
    @classmethod
    def _default_id(cls, v: Any) -> str:
        s = str(v or "").strip()
        return s or f"opt_{uuid.uuid4().hex[:6]}"

    @field_validator("realism_level", mode="before")
    @classmethod
    def _clamp_realism(cls, v: Any) -> int:
        try:
            n = int(round(float(v)))
        except (TypeError, ValueError):
            n = 3
        return max(1, min(5, n))


class ResearchDossier(BaseModel):
    id: str = ""
    topic: str
    category: str = "器物与礼制"
    gap_question: str = ""
    verified_facts: list[VerifiedFact] = Field(default_factory=list)
    anachronism_guards: list[str] = Field(default_factory=list)
    transmutation_options: list[TransmutationOption] = Field(default_factory=list)
    selected_option_id: Optional[str] = None
    locked_canon_note: str = ""
    iceberg_sensory_slices: list[str] = Field(default_factory=list)
    source_mode: str = "demo"

    @field_validator("verified_facts", mode="before")
    @classmethod
    def _coerce_facts(cls, v: Any) -> Any:
        if not isinstance(v, list):
            return []
        return [{"fact": item} if isinstance(item, str) else item for item in v]


class SceneVisualAsset(BaseModel):
    id: str = ""
    name: str
    era_and_location: str = ""
    scene_description: str = ""
    lighting_mood: str = ""
    researched_details: list[str] = Field(default_factory=list)
    concept_prompt_zh: str = ""
    concept_prompt_en: str = ""
    negative_prompt: str = ""
    visual_anchor_en: str = ""

    @field_validator("id", mode="before")
    @classmethod
    def _default_id(cls, v: Any) -> str:
        s = str(v or "").strip()
        return s or f"loc_{uuid.uuid4().hex[:6]}"


class PropVisualAsset(BaseModel):
    id: str = ""
    name: str
    narrative_function: str = ""
    prop_description: str = ""
    concept_prompt_zh: str = ""
    concept_prompt_en: str = ""
    negative_prompt: str = ""
    visual_anchor_en: str = ""

    @field_validator("id", mode="before")
    @classmethod
    def _default_id(cls, v: Any) -> str:
        s = str(v or "").strip()
        return s or f"prop_{uuid.uuid4().hex[:6]}"


class TraitSliders(BaseModel):
    restraint: int = Field(default=65, ge=0, le=100)
    candor: int = Field(default=35, ge=0, le=100)
    empathy: int = Field(default=55, ge=0, le=100)
    impulsiveness: int = Field(default=30, ge=0, le=100)

    @field_validator("restraint", "candor", "empathy", "impulsiveness", mode="before")
    @classmethod
    def _clamp_trait(cls, v: Any) -> int:
        try:
            n = int(round(float(v)))
        except (TypeError, ValueError):
            n = 50
        return max(0, min(100, n))


class RelationshipEdge(BaseModel):
    target_name: str = "关联角色"
    attitude: str = ""
    tension_source: str = ""


class CharacterProfile(BaseModel):
    id: str
    name: str
    role_tier: RoleTier = "round_lead"
    archetype: str = ""
    background: str = ""
    ghost_wound: str = ""
    core_lie: str = ""
    want: str = ""
    need: str = ""
    arc_type: ArcType = "positive_change"
    idiolect: str = ""
    trait_sliders: TraitSliders = Field(default_factory=TraitSliders)
    relationships: list[RelationshipEdge] = Field(default_factory=list)
    private_agenda: str = ""
    appearance_description: str = ""
    costume_and_props: str = ""
    signature_palette: str = ""
    concept_prompt_zh: str = ""
    concept_prompt_en: str = ""
    turnaround_sheet_prompt_zh: str = ""
    turnaround_sheet_prompt_en: str = ""
    negative_prompt: str = ""
    visual_anchor_en: str = ""

    @field_validator("signature_palette", "appearance_description", "costume_and_props", "idiolect", "background", "ghost_wound", "core_lie", "want", "need", "private_agenda", "concept_prompt_zh", "concept_prompt_en", "turnaround_sheet_prompt_zh", "turnaround_sheet_prompt_en", "negative_prompt", "visual_anchor_en", mode="before")
    @classmethod
    def _coerce_char_strings(cls, v: Any) -> str:
        return _coerce_str(v)

    @field_validator("relationships", mode="before")
    @classmethod
    def _coerce_relationships(cls, v: Any) -> Any:
        if not isinstance(v, list):
            return []
        out = []
        for item in v:
            if isinstance(item, str):
                out.append({"target_name": "关联角色", "attitude": item, "tension_source": ""})
            elif isinstance(item, dict):
                out.append(item)
        return out

    @field_validator("role_tier", mode="before")
    @classmethod
    def _validate_role_tier(cls, v: Any) -> str:
        s = str(v or "").strip().lower()
        return s if s in ("round_lead", "round_support", "flat_npc") else "round_support"

    @field_validator("arc_type", mode="before")
    @classmethod
    def _validate_arc_type(cls, v: Any) -> str:
        s = str(v or "").strip().lower()
        return (
            s
            if s in ("positive_change", "fall_tragedy", "flat_impact", "disillusionment")
            else "positive_change"
        )


class ForeshadowingItem(BaseModel):
    id: str = ""
    title: str = "未命名伏笔"
    plant_scene_id: str = ""
    reinforce_scene_ids: list[str] = Field(default_factory=list)
    payoff_scene_id: str = ""
    due_chapter: int = 0
    payoff_note: str = ""
    status: ForeshadowStatus = "planted"
    detail_note: str = ""

    @field_validator("status", mode="before")
    @classmethod
    def _validate_status(cls, v: Any) -> str:
        s = str(v or "").strip().lower()
        return s if s in ("planted", "reinforced", "paid_off", "overdue") else "planted"


class CharacterChapterState(BaseModel):
    id: str = Field(default_factory=lambda: f"st_{uuid.uuid4().hex[:6]}")
    scene_id: str = ""
    chapter_order: int = 1
    character_id: str = ""
    character_name: str = ""
    location: str = ""
    physical_status: str = ""
    emotional_state: str = ""
    stance_changes: str = ""
    inventory: list[str] = Field(default_factory=list)
    note: str = ""

    @field_validator("id", mode="before")
    @classmethod
    def _default_state_id(cls, v: Any) -> str:
        s = str(v or "").strip()
        return s or f"st_{uuid.uuid4().hex[:6]}"


class EntityTerm(BaseModel):
    id: str = Field(default_factory=lambda: f"ent_{uuid.uuid4().hex[:6]}")
    category: EntityCategory = "term"
    canonical_name: str
    aliases: list[str] = Field(default_factory=list)
    former_names: list[str] = Field(default_factory=list)
    en_name: str = ""
    visual_anchor_en: str = ""
    voice_profile_id: str = ""
    description: str = ""
    linked_asset_id: str = ""
    locked: bool = True

    @field_validator("id", mode="before")
    @classmethod
    def _default_entity_id(cls, v: Any) -> str:
        s = str(v or "").strip()
        return s or f"ent_{uuid.uuid4().hex[:6]}"

    @field_validator("category", mode="before")
    @classmethod
    def _validate_category(cls, v: Any) -> str:
        s = str(v or "").strip().lower()
        return s if s in ("character", "location", "prop", "term", "faction") else "term"


class RevisionSnapshot(BaseModel):
    id: str = Field(default_factory=lambda: f"rev_{uuid.uuid4().hex[:6]}")
    created_at: str = ""
    source: Literal[
        "manual_edit",
        "ai_generate",
        "ai_expand",
        "ai_patch",
        "ai_selection_rewrite",
        "anti_slop_clean",
        "entity_refactor",
        "rollback",
    ] = "manual_edit"
    summary: str = ""
    novel_prose: str = ""
    screenplay_text: str = ""
    word_count: int = 0

    @field_validator("id", mode="before")
    @classmethod
    def _default_rev_id(cls, v: Any) -> str:
        s = str(v or "").strip()
        return s or f"rev_{uuid.uuid4().hex[:6]}"


class EpistemicFact(BaseModel):
    id: str = ""
    label: str = "关键隐秘事实"
    objective_truth: str = ""
    character_states: dict[str, EpistemicStatus] = Field(default_factory=dict)
    false_beliefs: dict[str, str] = Field(default_factory=dict)

    @field_validator("character_states", mode="before")
    @classmethod
    def _validate_char_states(cls, v: Any) -> Any:
        if not isinstance(v, dict):
            return {}
        allowed = {"unknown", "suspected", "believed_false", "known"}
        return {str(k): (str(st).strip().lower() if str(st).strip().lower() in allowed else "unknown") for k, st in v.items()}


class SceneCard(BaseModel):
    id: str = ""
    discourse_order: int = 1
    fabula_event_id: str = ""
    title: str = "未命名场景"
    strand: str = "A线"
    location_asset_id: str = ""
    pov_character_id: str = ""
    participant_ids: list[str] = Field(default_factory=list)
    scene_tier: SceneTier = "S"
    value_axis: str = "信任 ↔ 猜忌"
    value_start: Polarity = "+"
    value_end: Polarity = "-"
    tension_score: int = Field(default=6, ge=1, le=10)
    duration_mode: DurationMode = "scene"
    given_circumstances: str = ""
    inciting_pressure: str = ""
    attached_dossier_ids: list[str] = Field(default_factory=list)
    attached_foreshadowing_ids: list[str] = Field(default_factory=list)
    objective_summary: str = ""
    graph_x: Optional[float] = None
    graph_y: Optional[float] = None
    worldline_status: Literal["sacred", "branch", "pruned"] = "sacred"
    parent_scene_id: str = ""
    outdated: bool = False

    @field_validator("given_circumstances", "inciting_pressure", "objective_summary", "value_axis", "strand", mode="before")
    @classmethod
    def _coerce_scene_strings(cls, v: Any) -> str:
        return _coerce_str(v)

    @field_validator("duration_mode", mode="before")
    @classmethod
    def _validate_duration(cls, v: Any) -> str:
        return _norm_duration(v)

    @field_validator("value_start", "value_end", mode="before")
    @classmethod
    def _validate_polarity(cls, v: Any) -> str:
        return _norm_polarity(v)

    @field_validator("scene_tier", mode="before")
    @classmethod
    def _validate_tier(cls, v: Any) -> str:
        s = str(v or "").strip().upper()
        return s if s in ("S", "A", "B") else "A"

    @field_validator("tension_score", mode="before")
    @classmethod
    def _validate_tension(cls, v: Any) -> int:
        try:
            n = int(round(float(v)))
        except (TypeError, ValueError):
            n = 6
        return max(1, min(10, n))


class TheaterTurn(BaseModel):
    turn_index: int
    speaker_id: str
    speaker_name: str
    kind: Literal["character", "director_event", "director_whisper", "human_cameo"] = "character"
    internal_subtext: str = ""
    external_action: str = ""
    dialogue: str = ""
    target_character_id: Optional[str] = None
    value_progress_note: str = ""


class RebellionProposal(BaseModel):
    triggered: bool = False
    rebel_character_name: str = ""
    reason: str = ""
    original_plan: str = ""
    emergent_direction: str = ""
    option_adapt_summary: str = ""
    option_pressure_summary: str = ""
    resolution: Optional[Literal["adapt", "pressure"]] = None


class TheaterTake(BaseModel):
    id: str
    label: str = "Take 1"
    mood_directive: str = "克制试探、暗流涌动"
    turns: list[TheaterTurn] = Field(default_factory=list)
    completed: bool = False
    value_turn_achieved: bool = False
    rebellion: Optional[RebellionProposal] = None
    created_at: str = ""


class StoryboardShot(BaseModel):
    shot_number: int = 1
    duration_sec: float = 4.0
    shot_size: str = "中景"
    camera_angle: str = "平视微仰"
    camera_movement: str = "缓慢推进"
    visual_focus: str = ""
    storyboard_script_prompt: str = ""
    frame_image_prompt_zh: str = ""
    frame_image_prompt_en: str = ""
    end_frame_image_prompt_en: str = ""
    negative_prompt: str = ""
    i2v_motion_prompt_zh: str = ""
    i2v_motion_prompt_en: str = ""
    speaker_name: str = ""
    dialogue_line: str = ""
    voice_direction: str = ""
    narration: str = ""
    sfx: str = ""
    bgm_mood: str = ""
    present_character_names: list[str] = Field(default_factory=list)

    @field_validator("visual_focus", "storyboard_script_prompt", "frame_image_prompt_zh", "frame_image_prompt_en", "end_frame_image_prompt_en", "negative_prompt", "i2v_motion_prompt_zh", "i2v_motion_prompt_en", "speaker_name", "dialogue_line", "voice_direction", "narration", "sfx", "bgm_mood", mode="before")
    @classmethod
    def _coerce_shot_strings(cls, v: Any) -> str:
        return _coerce_str(v)

    @field_validator("shot_number", mode="before")
    @classmethod
    def _coerce_shot_no(cls, v: Any) -> int:
        m = re.search(r"\d+", str(v or ""))
        return int(m.group(0)) if m else 1

    @field_validator("duration_sec", mode="before")
    @classmethod
    def _coerce_duration_sec(cls, v: Any) -> float:
        m = re.search(r"\d+(?:\.\d+)?", str(v or ""))
        if not m:
            return 4.0
        return max(1.0, min(15.0, float(m.group(0))))


class StoryboardSheetPrompt(BaseModel):
    panel_count: Literal[4, 9] = 4
    grid_prompt_zh: str = ""
    grid_prompt_en: str = ""
    negative_prompt: str = ""

    @field_validator("panel_count", mode="before")
    @classmethod
    def _validate_panel_count(cls, v: Any) -> int:
        try:
            n = int(v)
        except (TypeError, ValueError):
            return 4
        return 4 if n <= 6 else 9


class CriticIssue(BaseModel):
    excerpt: str = ""
    problem: str = ""
    fix_suggestion: str = ""


class CriticScore(BaseModel):
    critic_name: str
    dimension: Literal["structure", "ooc", "research", "anti_slop"]
    score: int = Field(ge=1, le=10)
    verdict: str = ""
    issues: list[CriticIssue] = Field(default_factory=list)

    @field_validator("score", mode="before")
    @classmethod
    def _coerce_score(cls, v: Any) -> int:
        m = re.search(r"\d+(?:\.\d+)?", str(v or ""))
        if not m:
            return 7
        return max(1, min(10, int(round(float(m.group(0))))))

    @field_validator("issues", mode="before")
    @classmethod
    def _coerce_issues(cls, v: Any) -> Any:
        if not isinstance(v, list):
            return []
        return [
            {"excerpt": "", "problem": item, "fix_suggestion": ""} if isinstance(item, str) else item
            for item in v
        ]

    @field_validator("dimension", mode="before")
    @classmethod
    def _validate_dimension(cls, v: Any) -> str:
        s = str(v or "").strip().lower()
        if s in ("structure", "ooc", "research", "anti_slop"):
            return s
        if "结构" in s or "节奏" in s:
            return "structure"
        if "ooc" in s or "人物" in s:
            return "ooc"
        if "考据" in s or "红线" in s:
            return "research"
        return "anti_slop"


class SceneDeliverable(BaseModel):
    scene_id: str
    source_take_id: str = ""
    novel_prose: str = ""
    novel_word_count: int = 0
    screenplay_text: str = ""
    comic_drama_title: str = ""
    opening_hook_3s: str = ""
    cliffhanger_ending: str = ""
    storyboard_grid_prompt: Optional[StoryboardSheetPrompt] = None
    shots: list[StoryboardShot] = Field(default_factory=list)
    critics: list[CriticScore] = Field(default_factory=list)
    used_demo: bool = False
    manual_edited: bool = False
    manual_locked: bool = False
    pending_candidate_prose: str = ""
    pending_candidate_label: str = ""
    revisions: list[RevisionSnapshot] = Field(default_factory=list)


class WorldlineEdge(BaseModel):
    id: str = ""
    source_id: str
    target_id: str
    edge_type: Literal["causal", "branch", "flashback", "foreshadow"] = "causal"
    label: str = ""

    @field_validator("id", mode="before")
    @classmethod
    def _default_edge_id(cls, v: Any) -> str:
        s = str(v or "").strip()
        return s or f"edge_{uuid.uuid4().hex[:6]}"


class BookLengthConfig(BaseModel):
    scale_preset: Literal["short_story", "novella", "novel_standard", "serial_epic"] = "novel_standard"
    target_total_words: int = Field(default=180000, ge=5000, le=5000000)
    planned_chapters: int = Field(default=60, ge=3, le=1000)
    batch_chapters: int = Field(default=6, ge=3, le=20)
    chapter_word_target: int = Field(default=3000, ge=800, le=8000)


class ProseStyleProfile(BaseModel):
    preset_id: str = "era_vernacular"
    sentence_rhythm: int = Field(default=50, ge=0, le=100)
    sensory_density: int = Field(default=70, ge=0, le=100)
    dialogue_ratio: int = Field(default=48, ge=0, le=100)
    environment_depth: int = Field(default=78, ge=0, le=100)
    object_texture: int = Field(default=78, ge=0, le=100)
    era_atmosphere: int = Field(default=80, ge=0, le=100)
    psychology_depth: int = Field(default=68, ge=0, le=100)
    custom_notes: str = ""
    locked: bool = False
    calibrated_scene_id: str = ""
    style_anchor_excerpt: str = ""
    banned_phrases: list[str] = Field(default_factory=list)
    preferred_motifs: list[str] = Field(default_factory=list)
    anti_slop_strictness: int = Field(default=75, ge=0, le=100)
    imitation_summary: str = ""
    imitation_rules: list[str] = Field(default_factory=list)
    imitation_sample_title: str = ""


class ProjectState(BaseModel):
    id: str
    title: str = "未命名企划"
    seed_idea: str = ""
    current_step: int = Field(default=1, ge=1, le=7)
    output_modes: list[OutputMode] = Field(default_factory=lambda: ["novel", "comic_drama"])
    literary_school_id: LiterarySchoolId = "mckee_cinema"
    realism_dial: int = Field(default=3, ge=1, le=5)
    visual_style_lock: VisualStyleLock = Field(default_factory=VisualStyleLock)

    # Step 1
    logline_options: list[LoglineOption] = Field(default_factory=list)
    selected_logline: Optional[LoglineOption] = None

    # Step 2
    narrative_config: NarrativeConfig = Field(default_factory=NarrativeConfig)
    fabula_events: list[FabulaEvent] = Field(default_factory=list)
    discourse_units: list[DiscourseUnit] = Field(default_factory=list)

    # Step 3
    world_rules: list[WorldRule] = Field(default_factory=list)
    research_dossiers: list[ResearchDossier] = Field(default_factory=list)
    scene_assets: list[SceneVisualAsset] = Field(default_factory=list)
    prop_assets: list[PropVisualAsset] = Field(default_factory=list)

    # Step 4
    characters: list[CharacterProfile] = Field(default_factory=list)

    # Step 5
    foreshadowing: list[ForeshadowingItem] = Field(default_factory=list)
    epistemic_facts: list[EpistemicFact] = Field(default_factory=list)
    scene_cards: list[SceneCard] = Field(default_factory=list)
    worldline_edges: list[WorldlineEdge] = Field(default_factory=list)
    character_states: list[CharacterChapterState] = Field(default_factory=list)
    entity_glossary: list[EntityTerm] = Field(default_factory=list)

    # Step 6
    takes_by_scene: dict[str, list[TheaterTake]] = Field(default_factory=dict)
    active_take_by_scene: dict[str, str] = Field(default_factory=dict)

    # Step 7
    deliverables_by_scene: dict[str, SceneDeliverable] = Field(default_factory=dict)
    prose_style_profile: ProseStyleProfile = Field(default_factory=ProseStyleProfile)
    book_length: BookLengthConfig = Field(default_factory=BookLengthConfig)

    # Meta
    last_engine_mode: str = "demo"
    created_at: str = ""
    updated_at: str = ""


class PacingIssue(BaseModel):
    id: str
    severity: Literal["warning", "tip"]
    category: str
    title: str
    detail: str
    target_scene_id: Optional[str] = None
    fix_label: str
    fix_action: str
