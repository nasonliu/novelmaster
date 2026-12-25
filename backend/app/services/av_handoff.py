"""Structured Audio/Video Handoff Compiler for downstream TTS / T2I / I2V Agents & Workflows."""

from __future__ import annotations

from typing import Any

from app.models.schemas import ProjectState
from app.services.entities import sync_entity_glossary


def compile_av_production_package(
    project: ProjectState,
    scene_id: str | None = None,
) -> dict[str, Any]:
    """Compile project deliverables into a deterministic schema keyed by immutable entity_id."""
    sync_entity_glossary(project)

    ent_by_linked = {e.linked_asset_id: e for e in project.entity_glossary if e.linked_asset_id}
    ent_by_name: dict[str, Any] = {}
    for e in project.entity_glossary:
        ent_by_name[e.canonical_name] = e
        for alias in e.aliases:
            ent_by_name[alias] = e

    entity_registry = [
        {
            "entity_id": e.id,
            "category": e.category,
            "canonical_name": e.canonical_name,
            "aliases": e.aliases,
            "former_names": e.former_names,
            "en_name": e.en_name,
            "visual_anchor_en": e.visual_anchor_en,
            "voice_profile_id": e.voice_profile_id,
            "description": e.description,
        }
        for e in project.entity_glossary
    ]

    visual_assets = {
        "characters": [
            {
                "entity_id": ent_by_linked[c.id].id if c.id in ent_by_linked else f"ent_{c.id}",
                "character_id": c.id,
                "name": c.name,
                "voice_profile_id": ent_by_linked[c.id].voice_profile_id if c.id in ent_by_linked else "",
                "signature_palette": c.signature_palette,
                "visual_anchor_en": c.visual_anchor_en,
                "concept_prompt_zh": c.concept_prompt_zh,
                "concept_prompt_en": c.concept_prompt_en,
                "turnaround_sheet_prompt_zh": c.turnaround_sheet_prompt_zh,
                "turnaround_sheet_prompt_en": c.turnaround_sheet_prompt_en,
                "negative_prompt": c.negative_prompt,
            }
            for c in project.characters
        ],
        "locations": [
            {
                "entity_id": ent_by_linked[sa.id].id if sa.id in ent_by_linked else f"ent_{sa.id}",
                "location_id": sa.id,
                "name": sa.name,
                "era_and_location": sa.era_and_location,
                "lighting_mood": sa.lighting_mood,
                "visual_anchor_en": sa.visual_anchor_en,
                "concept_prompt_zh": sa.concept_prompt_zh,
                "concept_prompt_en": sa.concept_prompt_en,
                "negative_prompt": sa.negative_prompt,
            }
            for sa in project.scene_assets
        ],
        "props": [
            {
                "entity_id": ent_by_linked[pa.id].id if pa.id in ent_by_linked else f"ent_{pa.id}",
                "prop_id": pa.id,
                "name": pa.name,
                "visual_anchor_en": pa.visual_anchor_en,
                "concept_prompt_zh": pa.concept_prompt_zh,
                "concept_prompt_en": pa.concept_prompt_en,
                "negative_prompt": pa.negative_prompt,
            }
            for pa in project.prop_assets
        ],
    }

    scenes = sorted(
        [s for s in project.scene_cards if (s.worldline_status or "sacred") == "sacred"],
        key=lambda s: s.discourse_order,
    )
    if scene_id:
        scenes = [s for s in scenes if s.id == scene_id]

    episodes: list[dict[str, Any]] = []
    for sc in scenes:
        deliv = project.deliverables_by_scene.get(sc.id)
        if not deliv:
            continue
        loc_ent_id = ent_by_linked[sc.location_asset_id].id if sc.location_asset_id in ent_by_linked else ""

        audio_tracks: list[dict[str, Any]] = []
        video_shots: list[dict[str, Any]] = []
        cursor_sec = 0.0

        for sh in deliv.shots:
            speaker_ent = ent_by_name.get(sh.speaker_name)
            speaker_entity_id = speaker_ent.id if speaker_ent else ""
            voice_id = speaker_ent.voice_profile_id if speaker_ent else ""
            present_entity_ids = [
                ent_by_name[n].id for n in sh.present_character_names if n in ent_by_name
            ]

            video_shots.append(
                {
                    "shot_number": sh.shot_number,
                    "start_sec": round(cursor_sec, 2),
                    "duration_sec": sh.duration_sec,
                    "shot_size": sh.shot_size,
                    "camera_angle": sh.camera_angle,
                    "camera_movement": sh.camera_movement,
                    "visual_focus": sh.visual_focus,
                    "storyboard_script_prompt": sh.storyboard_script_prompt,
                    "t2i_start_frame_zh": sh.frame_image_prompt_zh,
                    "t2i_start_frame_en": sh.frame_image_prompt_en,
                    "t2i_end_frame_en": sh.end_frame_image_prompt_en,
                    "i2v_motion_prompt_zh": sh.i2v_motion_prompt_zh,
                    "i2v_motion_prompt_en": sh.i2v_motion_prompt_en,
                    "negative_prompt": sh.negative_prompt,
                    "location_entity_id": loc_ent_id,
                    "present_entity_ids": present_entity_ids,
                }
            )

            if sh.dialogue_line or sh.narration or sh.sfx:
                audio_tracks.append(
                    {
                        "shot_number": sh.shot_number,
                        "start_sec": round(cursor_sec, 2),
                        "duration_sec": sh.duration_sec,
                        "speaker_entity_id": speaker_entity_id,
                        "speaker_name": sh.speaker_name,
                        "voice_profile_id": voice_id,
                        "text": sh.dialogue_line,
                        "narration": sh.narration,
                        "voice_direction": sh.voice_direction,
                        "sfx": sh.sfx,
                        "bgm_mood": sh.bgm_mood,
                    }
                )
            cursor_sec += float(sh.duration_sec or 4.0)

        episodes.append(
            {
                "scene_id": sc.id,
                "chapter_order": sc.discourse_order,
                "title": deliv.comic_drama_title or sc.title,
                "opening_hook_3s": deliv.opening_hook_3s,
                "cliffhanger_ending": deliv.cliffhanger_ending,
                "screenplay_text": deliv.screenplay_text,
                "novel_word_count": deliv.novel_word_count,
                "total_duration_sec": round(cursor_sec, 2),
                "grid_prompt": deliv.storyboard_grid_prompt.model_dump() if deliv.storyboard_grid_prompt else None,
                "audio_tracks": audio_tracks,
                "video_shots": video_shots,
            }
        )

    return {
        "schema_version": "novelmaster.av_handoff.v1",
        "project_meta": {
            "project_id": project.id,
            "title": project.title,
            "literary_school_id": project.literary_school_id,
            "aspect_ratio": project.visual_style_lock.aspect_ratio,
            "style_name": project.visual_style_lock.name,
            "style_prompt_zh": project.visual_style_lock.style_prompt_zh,
            "style_prompt_en": project.visual_style_lock.style_prompt_en,
            "negative_prompt": project.visual_style_lock.negative_prompt,
        },
        "entity_registry": entity_registry,
        "visual_assets": visual_assets,
        "episodes": episodes,
    }
