"""Proper-Noun Variable Registry & IDE-style Global Refactor Engine."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Callable

from app.models.schemas import EntityTerm, ProjectState, RevisionSnapshot, SceneDeliverable

ALL_SCOPES: tuple[str, ...] = (
    "meta",
    "structure",
    "world",
    "characters",
    "plot",
    "theater",
    "novel",
    "av_scripts",
)

SCOPE_LABELS: dict[str, str] = {
    "meta": "企划标题与提案",
    "structure": "双轨叙事结构",
    "world": "世界观 / 考据 / 场景道具资产",
    "characters": "人物档案与定妆提示词",
    "plot": "节拍卡 / 伏笔 / 认知矩阵 / 状态表",
    "theater": "盲盒剧场对白与潜台词",
    "novel": "小说正文与候选稿",
    "av_scripts": "剧本与 AI 漫剧分镜",
}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def archive_deliverable_snapshot(
    deliv: SceneDeliverable,
    source: str,
    summary: str,
) -> None:
    """Archive current prose/screenplay before destructive or refactor updates (max 20)."""
    if not (deliv.novel_prose or deliv.screenplay_text):
        return
    snap = RevisionSnapshot(
        created_at=_now_iso(),
        source=source,  # type: ignore[arg-type]
        summary=summary[:120],
        novel_prose=deliv.novel_prose,
        screenplay_text=deliv.screenplay_text,
        word_count=len(deliv.novel_prose.replace("\n", "").replace(" ", "")),
    )
    deliv.revisions.insert(0, snap)
    if len(deliv.revisions) > 20:
        del deliv.revisions[20:]


def _dedupe_keep_order(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for x in items:
        s = str(x or "").strip()
        if s and s not in seen:
            seen.add(s)
            out.append(s)
    return out


def _guess_en_name(anchor_en: str, fallback: str = "") -> str:
    if not anchor_en:
        return fallback
    head = anchor_en.split(",")[0].strip()
    return head[:48] if head else fallback


def sync_entity_glossary(project: ProjectState) -> list[EntityTerm]:
    """Ensure characters, scene_assets, and prop_assets are synced into entity_glossary while keeping user edits."""
    by_linked: dict[str, EntityTerm] = {}
    by_id: dict[str, EntityTerm] = {}
    for ent in project.entity_glossary:
        by_id[ent.id] = ent
        if ent.linked_asset_id:
            by_linked[ent.linked_asset_id] = ent

    def _upsert_linked(
        asset_id: str,
        category: str,
        name: str,
        desc: str,
        anchor_en: str,
    ) -> None:
        if not name.strip():
            return
        expected_id = f"ent_{asset_id}"
        existing = by_linked.get(asset_id) or by_id.get(expected_id)
        if existing:
            existing.linked_asset_id = asset_id
            existing.category = category  # type: ignore[assignment]
            if not existing.canonical_name.strip():
                existing.canonical_name = name
            elif existing.canonical_name != name:
                # Asset name changed outside refactor: reflect latest canonical name & preserve old name as former
                old_n = existing.canonical_name
                if old_n not in existing.former_names:
                    existing.former_names.append(old_n)
                existing.canonical_name = name
            if not existing.visual_anchor_en and anchor_en:
                existing.visual_anchor_en = anchor_en
            if not existing.en_name and anchor_en:
                existing.en_name = _guess_en_name(anchor_en)
            if not existing.description and desc:
                existing.description = desc[:120]
            return

        new_ent = EntityTerm(
            id=expected_id,
            category=category,  # type: ignore[assignment]
            canonical_name=name,
            en_name=_guess_en_name(anchor_en),
            visual_anchor_en=anchor_en,
            description=desc[:120],
            linked_asset_id=asset_id,
            locked=True,
        )
        project.entity_glossary.append(new_ent)
        by_linked[asset_id] = new_ent
        by_id[new_ent.id] = new_ent

    for ch in project.characters:
        _upsert_linked(ch.id, "character", ch.name, ch.archetype or ch.background, ch.visual_anchor_en)
    for sa in project.scene_assets:
        _upsert_linked(sa.id, "location", sa.name, sa.era_and_location or sa.scene_description, sa.visual_anchor_en)
    for pa in project.prop_assets:
        _upsert_linked(pa.id, "prop", pa.name, pa.narrative_function or pa.prop_description, pa.visual_anchor_en)

    return project.entity_glossary


TargetSpec = tuple[str, str, Callable[[], str], Callable[[str], None], bool, str]
# (scope, path_label, getter, setter, is_english_prompt, scene_id_or_empty)


def _attr_target(
    scope: str,
    path_label: str,
    obj: Any,
    attr: str,
    is_en: bool = False,
    scene_id: str = "",
) -> TargetSpec:
    return (
        scope,
        path_label,
        lambda o=obj, a=attr: str(getattr(o, a, "") or ""),
        lambda val, o=obj, a=attr: setattr(o, a, val),
        is_en,
        scene_id,
    )


def _list_idx_target(
    scope: str,
    path_label: str,
    lst: list[str],
    idx: int,
    is_en: bool = False,
    scene_id: str = "",
) -> TargetSpec:
    return (
        scope,
        path_label,
        lambda l=lst, i=idx: str(l[i] or ""),
        lambda val, l=lst, i=idx: l.__setitem__(i, val),
        is_en,
        scene_id,
    )


def _dict_val_target(
    scope: str,
    path_label: str,
    dct: dict[str, str],
    key: str,
    is_en: bool = False,
    scene_id: str = "",
) -> TargetSpec:
    return (
        scope,
        path_label,
        lambda d=dct, k=key: str(d.get(k, "") or ""),
        lambda val, d=dct, k=key: d.__setitem__(k, val),
        is_en,
        scene_id,
    )


def _iter_text_targets(project: ProjectState, scopes: set[str]) -> list[TargetSpec]:
    """Explicit typed field walker across all 7 studio stages — NEVER mutates internal IDs or enums."""
    targets: list[TargetSpec] = []

    if "meta" in scopes:
        targets.append(_attr_target("meta", "project.title", project, "title"))
        targets.append(_attr_target("meta", "project.seed_idea", project, "seed_idea"))
        logline_objs = ([project.selected_logline] if project.selected_logline else []) + list(project.logline_options)
        seen_lg_ids: set[int] = set()
        for idx, lg in enumerate(logline_objs):
            if id(lg) in seen_lg_ids:
                continue
            seen_lg_ids.add(id(lg))
            lbl = "selected_logline" if idx == 0 and project.selected_logline else f"logline_options[{idx}]"
            for attr in ("title", "logline", "core_conflict", "moral_dilemma", "protagonist_hook", "visual_selling_point", "theory_notes"):
                targets.append(_attr_target("meta", f"{lbl}.{attr}", lg, attr))
            for t_i in range(len(lg.genre_tags)):
                targets.append(_list_idx_target("meta", f"{lbl}.genre_tags[{t_i}]", lg.genre_tags, t_i))

    if "structure" in scopes:
        for i, ev in enumerate(project.fabula_events):
            for attr in ("title", "summary", "causal_trigger", "time_label"):
                targets.append(_attr_target("structure", f"fabula_events[{i}].{attr}", ev, attr))
            for k_i in range(len(ev.key_characters)):
                targets.append(_list_idx_target("structure", f"fabula_events[{i}].key_characters[{k_i}]", ev.key_characters, k_i))
        for i, du in enumerate(project.discourse_units):
            for attr in ("label", "narrative_device", "pov_character_name", "rationale"):
                targets.append(_attr_target("structure", f"discourse_units[{i}].{attr}", du, attr))

    if "world" in scopes:
        for i, wr in enumerate(project.world_rules):
            for attr in ("title", "rule_statement", "social_consequence", "iceberg_hidden_layer"):
                targets.append(_attr_target("world", f"world_rules[{i}].{attr}", wr, attr))
        for i, dos in enumerate(project.research_dossiers):
            for attr in ("topic", "gap_question", "locked_canon_note"):
                targets.append(_attr_target("world", f"research_dossiers[{i}].{attr}", dos, attr))
            for f_i, vf in enumerate(dos.verified_facts):
                targets.append(_attr_target("world", f"research_dossiers[{i}].verified_facts[{f_i}].fact", vf, "fact"))
            for o_i, opt in enumerate(dos.transmutation_options):
                for attr in ("label", "description", "canonical_result"):
                    targets.append(_attr_target("world", f"research_dossiers[{i}].options[{o_i}].{attr}", opt, attr))
            for g_i in range(len(dos.anachronism_guards)):
                targets.append(_list_idx_target("world", f"research_dossiers[{i}].guards[{g_i}]", dos.anachronism_guards, g_i))
            for s_i in range(len(dos.iceberg_sensory_slices)):
                targets.append(_list_idx_target("world", f"research_dossiers[{i}].slices[{s_i}]", dos.iceberg_sensory_slices, s_i))
        for i, sa in enumerate(project.scene_assets):
            for attr in ("name", "era_and_location", "scene_description", "lighting_mood", "concept_prompt_zh"):
                targets.append(_attr_target("world", f"scene_assets[{i}].{attr}", sa, attr))
            for attr in ("concept_prompt_en", "visual_anchor_en"):
                targets.append(_attr_target("world", f"scene_assets[{i}].{attr}", sa, attr, is_en=True))
            for d_i in range(len(sa.researched_details)):
                targets.append(_list_idx_target("world", f"scene_assets[{i}].researched_details[{d_i}]", sa.researched_details, d_i))
        for i, pa in enumerate(project.prop_assets):
            for attr in ("name", "narrative_function", "prop_description", "concept_prompt_zh"):
                targets.append(_attr_target("world", f"prop_assets[{i}].{attr}", pa, attr))
            for attr in ("concept_prompt_en", "visual_anchor_en"):
                targets.append(_attr_target("world", f"prop_assets[{i}].{attr}", pa, attr, is_en=True))

    if "characters" in scopes:
        for i, ch in enumerate(project.characters):
            for attr in (
                "name", "archetype", "background", "ghost_wound", "core_lie", "want", "need",
                "idiolect", "private_agenda", "appearance_description", "costume_and_props",
                "signature_palette", "concept_prompt_zh", "turnaround_sheet_prompt_zh",
            ):
                targets.append(_attr_target("characters", f"characters[{i}].{attr}", ch, attr))
            for attr in ("concept_prompt_en", "turnaround_sheet_prompt_en", "visual_anchor_en"):
                targets.append(_attr_target("characters", f"characters[{i}].{attr}", ch, attr, is_en=True))
            for r_i, rel in enumerate(ch.relationships):
                for attr in ("target_name", "attitude", "tension_source"):
                    targets.append(_attr_target("characters", f"characters[{i}].relationships[{r_i}].{attr}", rel, attr))

    if "plot" in scopes:
        for i, sc in enumerate(project.scene_cards):
            for attr in ("title", "given_circumstances", "inciting_pressure", "objective_summary", "value_axis"):
                targets.append(_attr_target("plot", f"scene_cards[{i}].{attr}", sc, attr, scene_id=sc.id))
        for i, fs in enumerate(project.foreshadowing):
            for attr in ("title", "detail_note", "payoff_note"):
                targets.append(_attr_target("plot", f"foreshadowing[{i}].{attr}", fs, attr))
        for i, ef in enumerate(project.epistemic_facts):
            for attr in ("label", "objective_truth"):
                targets.append(_attr_target("plot", f"epistemic_facts[{i}].{attr}", ef, attr))
            for k in list(ef.false_beliefs.keys()):
                targets.append(_dict_val_target("plot", f"epistemic_facts[{i}].false_beliefs[{k}]", ef.false_beliefs, k))
        for i, edge in enumerate(project.worldline_edges):
            targets.append(_attr_target("plot", f"worldline_edges[{i}].label", edge, "label"))
        for i, cs in enumerate(project.character_states):
            for attr in ("character_name", "location", "physical_status", "emotional_state", "stance_changes", "note"):
                targets.append(_attr_target("plot", f"character_states[{i}].{attr}", cs, attr, scene_id=cs.scene_id))
            for inv_i in range(len(cs.inventory)):
                targets.append(_list_idx_target("plot", f"character_states[{i}].inventory[{inv_i}]", cs.inventory, inv_i, scene_id=cs.scene_id))

    if "theater" in scopes:
        for sid, takes in project.takes_by_scene.items():
            for t_i, take in enumerate(takes):
                targets.append(_attr_target("theater", f"takes[{sid}][{t_i}].mood_directive", take, "mood_directive", scene_id=sid))
                for u_i, turn in enumerate(take.turns):
                    for attr in ("speaker_name", "internal_subtext", "external_action", "dialogue", "value_progress_note"):
                        targets.append(_attr_target("theater", f"takes[{sid}][{t_i}].turns[{u_i}].{attr}", turn, attr, scene_id=sid))
                if take.rebellion:
                    for attr in ("rebel_character_name", "reason", "original_plan", "emergent_direction", "option_adapt_summary", "option_pressure_summary"):
                        targets.append(_attr_target("theater", f"takes[{sid}][{t_i}].rebellion.{attr}", take.rebellion, attr, scene_id=sid))

    if "novel" in scopes:
        for sid, deliv in project.deliverables_by_scene.items():
            targets.append(_attr_target("novel", f"deliverables[{sid}].novel_prose", deliv, "novel_prose", scene_id=sid))
            if deliv.pending_candidate_prose:
                targets.append(_attr_target("novel", f"deliverables[{sid}].pending_candidate_prose", deliv, "pending_candidate_prose", scene_id=sid))

    if "av_scripts" in scopes:
        for sid, deliv in project.deliverables_by_scene.items():
            for attr in ("screenplay_text", "comic_drama_title", "opening_hook_3s", "cliffhanger_ending"):
                targets.append(_attr_target("av_scripts", f"deliverables[{sid}].{attr}", deliv, attr, scene_id=sid))
            if deliv.storyboard_grid_prompt:
                targets.append(_attr_target("av_scripts", f"deliverables[{sid}].grid_prompt_zh", deliv.storyboard_grid_prompt, "grid_prompt_zh", scene_id=sid))
                targets.append(_attr_target("av_scripts", f"deliverables[{sid}].grid_prompt_en", deliv.storyboard_grid_prompt, "grid_prompt_en", is_en=True, scene_id=sid))
            for sh_i, sh in enumerate(deliv.shots):
                for attr in ("visual_focus", "storyboard_script_prompt", "frame_image_prompt_zh", "i2v_motion_prompt_zh", "speaker_name", "dialogue_line", "voice_direction", "narration", "sfx", "bgm_mood"):
                    targets.append(_attr_target("av_scripts", f"deliverables[{sid}].shots[{sh_i}].{attr}", sh, attr, scene_id=sid))
                for attr in ("frame_image_prompt_en", "end_frame_image_prompt_en", "i2v_motion_prompt_en"):
                    targets.append(_attr_target("av_scripts", f"deliverables[{sid}].shots[{sh_i}].{attr}", sh, attr, is_en=True, scene_id=sid))
                for p_i in range(len(sh.present_character_names)):
                    targets.append(_list_idx_target("av_scripts", f"deliverables[{sid}].shots[{sh_i}].present[{p_i}]", sh.present_character_names, p_i, scene_id=sid))

    return targets


def _is_ascii_term(s: str) -> bool:
    return bool(s) and all(ord(ch) < 128 for ch in s)


def _replace_multi(
    text: str,
    pairs: list[tuple[str, str]],
    english_mode: bool = False,
) -> tuple[str, int]:
    """Single-pass longest-key-first replacement preventing cascading or partial corruption."""
    active_pairs = [(old.strip(), new) for old, new in pairs if old and old.strip() and old.strip() != new]
    if not text or not active_pairs:
        return text, 0

    # Sort longest-first so e.g. '沈账房' is checked before '沈砚'
    dedup: dict[str, str] = {}
    for old, new in sorted(active_pairs, key=lambda kv: len(kv[0]), reverse=True):
        if old not in dedup:
            dedup[old] = new

    # Split ASCII (word-boundary in EN prompts) vs CJK/general terms
    en_keys = [k for k in dedup if english_mode and _is_ascii_term(k)]
    gen_keys = [k for k in dedup if k not in en_keys]

    total = 0
    out = text
    if gen_keys:
        pat = re.compile("|".join(re.escape(k) for k in gen_keys))
        out, n = pat.subn(lambda m: dedup[m.group(0)], out)
        total += n

    if en_keys:
        lower_map = {k.lower(): dedup[k] for k in en_keys}
        pat_en = re.compile(
            r"(?i)(?<![A-Za-z0-9_])(" + "|".join(re.escape(k) for k in en_keys) + r")(?![A-Za-z0-9_])"
        )
        out, n = pat_en.subn(lambda m: lower_map[m.group(1).lower()], out)
        total += n

    return out, total


def _build_pair_lists(
    ent: EntityTerm,
    new_name: str,
    new_en_name: str | None,
    alias_map: dict[str, str] | None,
) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    zh_pairs: list[tuple[str, str]] = []
    if ent.canonical_name and new_name and ent.canonical_name != new_name:
        zh_pairs.append((ent.canonical_name, new_name))
    if alias_map:
        for old_a, new_a in alias_map.items():
            if old_a and new_a is not None and old_a.strip() and new_a.strip() and old_a.strip() != new_a.strip():
                zh_pairs.append((old_a.strip(), new_a.strip()))

    en_pairs: list[tuple[str, str]] = list(zh_pairs)
    if new_en_name is not None and ent.en_name and new_en_name.strip() and ent.en_name.strip() != new_en_name.strip():
        en_pairs.append((ent.en_name.strip(), new_en_name.strip()))
    return zh_pairs, en_pairs


def _extract_snippet(before: str, after: str, needle: str, radius: int = 18) -> tuple[str, str]:
    idx = before.find(needle)
    if idx < 0:
        return before[: radius * 2], after[: radius * 2]
    start = max(0, idx - radius)
    end = min(len(before), idx + len(needle) + radius)
    return before[start:end], after[start : min(len(after), start + (end - start) + 12)]


def preview_entity_refactor(
    project: ProjectState,
    entity_id: str,
    new_name: str,
    *,
    new_en_name: str | None = None,
    alias_map: dict[str, str] | None = None,
    scopes: list[str] | None = None,
) -> dict[str, Any]:
    """Dry-run global rename preview returning hit counts, before/after snippets, and safety warnings."""
    sync_entity_glossary(project)
    ent = next((e for e in project.entity_glossary if e.id == entity_id), None)
    if not ent:
        raise KeyError(f"未找到专名变量：{entity_id}")

    clean_new = (new_name or ent.canonical_name).strip()
    if not clean_new:
        raise ValueError("新名称不能为空。")

    scope_set = set(scopes) if scopes else set(ALL_SCOPES)
    zh_pairs, en_pairs = _build_pair_lists(ent, clean_new, new_en_name, alias_map)

    warnings: list[str] = []
    if len(ent.canonical_name.strip()) <= 1 and ent.canonical_name != clean_new:
        warnings.append(f"原名称「{ent.canonical_name}」仅 1 个字，全局替换易误伤普通词汇，请仔细核对下方片段或取消勾选正文范围。")
    for other in project.entity_glossary:
        if other.id == ent.id:
            continue
        if clean_new == other.canonical_name or clean_new in other.aliases:
            warnings.append(f"命名冲突：「{clean_new}」与现有专名变量「{other.canonical_name}」({other.category}) 重名或别名重复！")

    by_scope: dict[str, dict[str, Any]] = {}
    locked_scenes_hit: set[str] = set()
    total_hits = 0
    affected_fields = 0

    for scope, path_label, getter, _setter, is_en, sid in _iter_text_targets(project, scope_set):
        cur = getter()
        pairs = en_pairs if is_en else zh_pairs
        updated, count = _replace_multi(cur, pairs, english_mode=is_en)
        if count <= 0:
            continue
        total_hits += count
        affected_fields += 1
        bucket = by_scope.setdefault(
            scope,
            {"scope": scope, "label": SCOPE_LABELS.get(scope, scope), "count": 0, "fields": 0, "samples": []},
        )
        bucket["count"] += count
        bucket["fields"] += 1
        if len(bucket["samples"]) < 4:
            needle = ent.en_name if (is_en and ent.en_name and ent.en_name in cur) else ent.canonical_name
            sn_b, sn_a = _extract_snippet(cur, updated, needle)
            bucket["samples"].append({"path": path_label, "before": sn_b, "after": sn_a, "count": count})
        if sid and sid in project.deliverables_by_scene and project.deliverables_by_scene[sid].manual_locked:
            locked_scenes_hit.add(sid)

    if locked_scenes_hit:
        warnings.append(
            f"将触及 {len(locked_scenes_hit)} 个已开启「手写保护锁」的章节（执行重构前会自动保存版本快照以便随时回滚）。"
        )

    return {
        "entity_id": ent.id,
        "old_name": ent.canonical_name,
        "new_name": clean_new,
        "old_en_name": ent.en_name,
        "new_en_name": new_en_name if new_en_name is not None else ent.en_name,
        "total_occurrences": total_hits,
        "affected_fields": affected_fields,
        "by_scope": list(by_scope.values()),
        "warnings": warnings,
    }


def apply_entity_refactor(
    project: ProjectState,
    entity_id: str,
    new_name: str,
    *,
    new_en_name: str | None = None,
    alias_map: dict[str, str] | None = None,
    scopes: list[str] | None = None,
) -> dict[str, Any]:
    """Execute atomic global proper-noun refactor with automatic revision snapshots."""
    sync_entity_glossary(project)
    ent = next((e for e in project.entity_glossary if e.id == entity_id), None)
    if not ent:
        raise KeyError(f"未找到专名变量：{entity_id}")

    old_name = ent.canonical_name
    old_en = ent.en_name
    clean_new = (new_name or old_name).strip()
    if not clean_new:
        raise ValueError("新名称不能为空。")

    scope_set = set(scopes) if scopes else set(ALL_SCOPES)
    zh_pairs, en_pairs = _build_pair_lists(ent, clean_new, new_en_name, alias_map)
    if not zh_pairs and not en_pairs:
        return {"entity_id": ent.id, "old_name": old_name, "new_name": clean_new, "total_occurrences": 0, "affected_fields": 0, "snapshots_created": 0}

    # Pre-archive snapshots for any deliverable about to be touched
    archived_sids: set[str] = set()
    targets = _iter_text_targets(project, scope_set)
    for scope, _path_label, getter, _setter, is_en, sid in targets:
        if scope in ("novel", "av_scripts") and sid and sid not in archived_sids:
            cur = getter()
            _, n = _replace_multi(cur, en_pairs if is_en else zh_pairs, english_mode=is_en)
            if n > 0:
                deliv = project.deliverables_by_scene.get(sid)
                if deliv:
                    archive_deliverable_snapshot(deliv, "entity_refactor", f"全局专名重构：{old_name} → {clean_new}")
                    archived_sids.add(sid)

    total_hits = 0
    affected_fields = 0
    for _scope, _path_label, getter, setter, is_en, _sid in targets:
        cur = getter()
        updated, count = _replace_multi(cur, en_pairs if is_en else zh_pairs, english_mode=is_en)
        if count > 0 and updated != cur:
            setter(updated)
            total_hits += count
            affected_fields += 1

    # Update word counts for modified scenes
    for sid in archived_sids:
        deliv = project.deliverables_by_scene.get(sid)
        if deliv:
            deliv.novel_word_count = len(deliv.novel_prose.replace("\n", "").replace(" ", ""))

    # Update registry variable itself
    if old_name != clean_new:
        ent.former_names = _dedupe_keep_order(ent.former_names + [old_name])
        ent.canonical_name = clean_new
    if alias_map:
        updated_aliases: list[str] = []
        for a in ent.aliases:
            mapped = alias_map.get(a, a)
            if mapped and mapped.strip():
                updated_aliases.append(mapped.strip())
                if mapped.strip() != a:
                    ent.former_names = _dedupe_keep_order(ent.former_names + [a])
        ent.aliases = _dedupe_keep_order(updated_aliases)
    if new_en_name is not None and new_en_name.strip():
        if old_en and old_en != new_en_name.strip():
            ent.visual_anchor_en, _ = _replace_multi(ent.visual_anchor_en, [(old_en, new_en_name.strip())], english_mode=True)
        ent.en_name = new_en_name.strip()

    # Keep linked asset's canonical name synchronized even if its scope wasn't selected
    if ent.linked_asset_id:
        for ch in project.characters:
            if ch.id == ent.linked_asset_id:
                ch.name = ent.canonical_name
        for sa in project.scene_assets:
            if sa.id == ent.linked_asset_id:
                sa.name = ent.canonical_name
        for pa in project.prop_assets:
            if pa.id == ent.linked_asset_id:
                pa.name = ent.canonical_name

    return {
        "entity_id": ent.id,
        "old_name": old_name,
        "new_name": clean_new,
        "old_en_name": old_en,
        "new_en_name": ent.en_name,
        "total_occurrences": total_hits,
        "affected_fields": affected_fields,
        "snapshots_created": len(archived_sids),
        "former_names": ent.former_names,
    }


def format_glossary_prompt_block(project: ProjectState) -> str:
    """Format canonical proper-noun variables & forbidden former names for LLM prompts."""
    sync_entity_glossary(project)
    if not project.entity_glossary:
        return ""
    lines = ["【本书专有名词变量定名表（必须严格使用现用名，严禁回退曾用名）】"]
    for ent in project.entity_glossary[:40]:
        parts = [f"- [{ent.category}] {ent.canonical_name}"]
        if ent.aliases:
            parts.append(f"（简称/别称：{'/'.join(ent.aliases)}）")
        if ent.en_name:
            parts.append(f" EN:{ent.en_name}")
        if ent.former_names:
            parts.append(f" ⛔禁用旧名：{'/'.join(ent.former_names)}")
        lines.append("".join(parts))
    return "\n".join(lines)
