"""Research-to-Creative-Transmutation pipeline (考据—整理—红线—适度演绎—冰山切片)."""

from __future__ import annotations

import json
import uuid
from typing import Any

from app.database import load_settings
from app.llm.router import LLMRouter
from app.models.schemas import ProjectState, ResearchDossier, WorldRule
from app.research.collector import search_local_files, search_web
from app.theory.presets import get_school


async def run_research_pipeline(
    project: ProjectState,
    topic: str = "",
    router: LLMRouter | None = None,
) -> tuple[list[ResearchDossier], bool]:
    """Generate structured research dossiers grounded in local docs and optional web search."""
    settings = load_settings()
    active_router = router or LLMRouter(settings)
    school = get_school(project.literary_school_id)

    search_query = topic.strip() or (
        f"{project.selected_logline.title} {project.seed_idea[:40]}"
        if project.selected_logline
        else project.seed_idea[:40]
    )
    local_hits = search_local_files(project.id, search_query, limit=5)
    web_hits = await search_web(search_query, settings, limit=4)

    system_prompt = (
        "你是文学工作室的「考据馆与细节演绎师」。你擅长把真实历史/专业/地理/民俗资料"
        "整理为结构化考据档案卡，标注时代穿帮红线，并给出三种不同演绎程度（硬核/戏剧压缩/架空演绎）"
        "的可点击方案，最后将干巴巴的知识翻译成罗兰·巴特真实效果与海明威冰山理论的五感微细节。\n"
        f"{school['prompt_directive']}"
    )
    user_prompt = f"""请围绕以下项目输出 {"1 张专项" if topic.strip() else "严格 2 张核心"} 考据卷宗卡（JSON 对象，含 `dossiers` 数组；精炼准确，每条事实 ≤ 55 字，每个选项描述 ≤ 45 字，避免长篇说明文）：

项目标题：{project.title}
核心创意：{project.seed_idea}
选定梗概：{project.selected_logline.logline if project.selected_logline else ''}
专项考据主题：{topic or '（请自动扫描器物、行业流程、礼制与生活成本的细节缺口）'}
当前考据保真度滑块：{project.realism_dial}/5（1=纯架空借壳，3=戏剧写实，5=硬核考据）

本地上传参考资料命中片段：
{json.dumps(local_hits, ensure_ascii=False)}

联网检索命中片段：
{json.dumps(web_hits, ensure_ascii=False)}

每张 dossier 结构：
{{
  "id": "dos_xxx",
  "topic": "主题",
  "category": "器物与礼制/行业流程/社会制度/物理医学",
  "gap_question": "本作品必须解答的真实细节缺口",
  "verified_facts": [{{"fact": "...", "source": "注明来源或常识", "confidence": "high|medium|inferred"}}],
  "anachronism_guards": ["时代红线禁忌1", "禁忌2"],
  "transmutation_options": [
    {{"id": "opt_hard", "label": "硬核考据版", "realism_level": 5, "description": "...", "adaptation_technique": "...", "canonical_result": "..."}},
    {{"id": "opt_drama", "label": "戏剧写实版", "realism_level": 3, "description": "...", "adaptation_technique": "...", "canonical_result": "..."}},
    {{"id": "opt_myth", "label": "架空演绎版", "realism_level": 2, "description": "...", "adaptation_technique": "...", "canonical_result": "..."}}
  ],
  "selected_option_id": "opt_drama",
  "locked_canon_note": "默认选中的演绎锚点说明",
  "iceberg_sensory_slices": ["视觉/听觉/嗅觉/触觉微细节1", "细节2"]
}}
"""
    raw, meta = await active_router.call_json(
        role="research",
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        task_name="step3_research",
        demo_context={
            "seed_idea": project.seed_idea,
            "realism_dial": project.realism_dial,
            "topic": topic,
            "local_hits": local_hits,
            "web_hits": web_hits,
        },
    )

    items = raw.get("dossiers", []) if isinstance(raw, dict) else []
    source_mode = (
        "local+web"
        if (local_hits and web_hits)
        else ("local" if local_hits else ("web" if web_hits else ("demo" if meta["used_demo"] else "llm")))
    )
    dossiers: list[ResearchDossier] = []
    for it in items:
        if not it.get("id"):
            it["id"] = f"dos_{uuid.uuid4().hex[:8]}"
        it["source_mode"] = it.get("source_mode") or source_mode
        dossiers.append(ResearchDossier.model_validate(it))

    return dossiers, bool(meta["used_demo"])


def lock_transmutation_choice(
    project: ProjectState,
    dossier_id: str,
    option_id: str,
) -> ResearchDossier:
    """Lock the user's chosen adaptation option into the dossier and sync to World Bible."""
    target = None
    for d in project.research_dossiers:
        if d.id == dossier_id:
            target = d
            break
    if not target:
        raise KeyError(f"未找到考据卷宗：{dossier_id}")

    chosen = next((o for o in target.transmutation_options if o.id == option_id), None)
    if not chosen:
        raise KeyError(f"未找到演绎方案：{option_id}")

    target.selected_option_id = chosen.id
    target.locked_canon_note = f"已锁定「{chosen.label}」（保真度 {chosen.realism_level}/5）：{chosen.canonical_result}"

    # Write or update corresponding canonical WorldRule to enforce downstream consistency
    rule_id = f"wr_dos_{target.id}"
    new_rule = WorldRule(
        id=rule_id,
        domain=f"考据锁定 · {target.category}",
        title=target.topic,
        rule_statement=chosen.canonical_result,
        social_consequence=f"采用手法「{chosen.adaptation_technique}」；红线禁忌：{'；'.join(target.anachronism_guards[:2])}",
        iceberg_hidden_layer=" / ".join(target.iceberg_sensory_slices[:2]),
    )
    replaced = False
    for idx, r in enumerate(project.world_rules):
        if r.id == rule_id:
            project.world_rules[idx] = new_rule
            replaced = True
            break
    if not replaced:
        project.world_rules.append(new_rule)

    return target
