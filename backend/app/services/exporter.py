"""Exporters for Markdown full Bible, JSON package, and UTF-8 BOM Storyboard CSV."""

from __future__ import annotations

import csv
import io
import json

from app.models.schemas import ProjectState


def export_markdown(project: ProjectState) -> str:
    lines: list[str] = [
        f"# {project.title} — 文学与 AI 漫剧全案",
        "",
        f"- **流派引擎**：{project.literary_school_id}",
        f"- **考据保真度**：{project.realism_dial}/5",
        f"- **全局画风锁**：{project.visual_style_lock.name}（{project.visual_style_lock.aspect_ratio}）",
        f"- **画风英文锚点**：`{project.visual_style_lock.style_prompt_en}`",
        "",
    ]
    if project.selected_logline:
        lines += [
            "## 一、核心高概念提案",
            f"**{project.selected_logline.title}**",
            f"> {project.selected_logline.logline}",
            f"- 核心冲突：{project.selected_logline.core_conflict}",
            f"- 两难危机：{project.selected_logline.moral_dilemma}",
            f"- 视觉卖点：{project.selected_logline.visual_selling_point}",
            "",
        ]

    if project.fabula_events:
        lines += ["## 二、双轨叙事结构（Fabula vs Discourse）", "### 话语轨（读者阅读顺序）"]
        for u in sorted(project.discourse_units, key=lambda x: x.discourse_order):
            lines.append(f"{u.discourse_order}. **{u.label}** [{u.narrative_device} | 视角：{u.pov_character_name} | 时距：{u.duration_mode}]")
        lines.append("")

    if project.research_dossiers:
        lines += ["## 三、考据卷宗与适度演绎"]
        for d in project.research_dossiers:
            lines.append(f"### {d.topic}（{d.category}）")
            if d.locked_canon_note:
                lines.append(f"- **已锁定演绎**：{d.locked_canon_note}")
            if d.anachronism_guards:
                lines.append(f"- **时代红线**：{'；'.join(d.anachronism_guards)}")
            for s in d.iceberg_sensory_slices:
                lines.append(f"- 感官切片：{s}")
            lines.append("")

    if project.characters:
        lines += ["## 四、人物设定与概念图提示词"]
        for c in project.characters:
            lines += [
                f"### {c.name}（{c.archetype}）",
                f"- 创伤 Ghost：{c.ghost_wound} / 谎言 Lie：{c.core_lie}",
                f"- 欲望 Want：{c.want} / 需求 Need：{c.need}",
                f"- 语言指纹：{c.idiolect}",
                f"- 视觉锚点：`{c.visual_anchor_en}`",
                f"- 定妆概念图（EN）：`{c.concept_prompt_en}`",
                f"- 三视图设定表（EN）：`{c.turnaround_sheet_prompt_en}`",
                "",
            ]

    if project.scene_assets:
        lines += ["## 五、场景与道具概念图资产"]
        for sa in project.scene_assets:
            lines += [
                f"### 场景：{sa.name}",
                f"- {sa.scene_description}",
                f"- 场景概念图（EN）：`{sa.concept_prompt_en}`",
                "",
            ]
        for pa in project.prop_assets:
            lines += [
                f"### 道具：{pa.name}",
                f"- {pa.prop_description}",
                f"- 道具概念图（EN）：`{pa.concept_prompt_en}`",
                "",
            ]

    if project.deliverables_by_scene:
        lines += ["## 六、成稿与 AI 漫剧分镜"]
        for scene in sorted(project.scene_cards, key=lambda x: x.discourse_order):
            deliv = project.deliverables_by_scene.get(scene.id)
            if not deliv:
                continue
            lines.append(f"### {scene.title}")
            if deliv.novel_prose:
                lines += ["#### 小说正文", deliv.novel_prose, ""]
            if deliv.screenplay_text:
                lines += ["#### 标准剧本", "```text", deliv.screenplay_text, "```", ""]
            if deliv.shots:
                lines += [
                    "#### AI 漫剧分镜表",
                    f"- 3 秒钩子：{deliv.opening_hook_3s}",
                    f"- 集尾悬念：{deliv.cliffhanger_ending}",
                ]
                if deliv.storyboard_grid_prompt:
                    lines.append(f"- 4格总览分镜图 Prompt（EN）：`{deliv.storyboard_grid_prompt.grid_prompt_en}`")
                lines.append("")
                for sh in deliv.shots:
                    lines += [
                        f"**镜号 {sh.shot_number}**（{sh.duration_sec}s | {sh.shot_size} | {sh.camera_angle} | {sh.camera_movement}）",
                        f"- 分镜脚本：{sh.storyboard_script_prompt}",
                        f"- 首帧生图（EN）：`{sh.frame_image_prompt_en}`",
                        f"- 图生视频 I2V（EN）：`{sh.i2v_motion_prompt_en}`",
                        f"- 台词/音效：{sh.speaker_name + '：' + sh.dialogue_line if sh.dialogue_line else '（无对白）'} | SFX: {sh.sfx}",
                        "",
                    ]
    return "\n".join(lines)


def export_storyboard_csv(project: ProjectState) -> bytes:
    """Export all generated storyboard shots as UTF-8 BOM CSV for Excel/WPS compatibility."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "场景",
            "镜号",
            "时长(s)",
            "景别",
            "机位角度",
            "运镜方式",
            "视觉焦点",
            "分镜脚本描述",
            "首帧生图Prompt(ZH)",
            "首帧生图Prompt(EN)",
            "尾帧生图Prompt(EN)",
            "反向提示词(Negative)",
            "图生视频I2V(ZH)",
            "图生视频I2V(EN)",
            "说话人",
            "对白",
            "配音情绪",
            "音效SFX",
            "BGM情绪",
        ]
    )
    for scene in sorted(project.scene_cards, key=lambda x: x.discourse_order):
        deliv = project.deliverables_by_scene.get(scene.id)
        if not deliv or not deliv.shots:
            continue
        for sh in deliv.shots:
            writer.writerow(
                [
                    scene.title,
                    sh.shot_number,
                    sh.duration_sec,
                    sh.shot_size,
                    sh.camera_angle,
                    sh.camera_movement,
                    sh.visual_focus,
                    sh.storyboard_script_prompt,
                    sh.frame_image_prompt_zh,
                    sh.frame_image_prompt_en,
                    sh.end_frame_image_prompt_en,
                    sh.negative_prompt,
                    sh.i2v_motion_prompt_zh,
                    sh.i2v_motion_prompt_en,
                    sh.speaker_name,
                    sh.dialogue_line,
                    sh.voice_direction,
                    sh.sfx,
                    sh.bgm_mood,
                ]
            )
    return buf.getvalue().encode("utf-8-sig")


def export_json(project: ProjectState) -> str:
    return json.dumps(project.model_dump(), ensure_ascii=False, indent=2)
