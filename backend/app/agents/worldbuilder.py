"""Step 3: World Rules (Sanderson) + Scene & Prop Concept Art Asset Generator."""

from __future__ import annotations

import json

from app.llm.router import LLMRouter
from app.models.schemas import ProjectState, PropVisualAsset, SceneVisualAsset, WorldRule


async def generate_world_and_visual_assets(
    project: ProjectState,
    router: LLMRouter | None = None,
) -> tuple[list[WorldRule], list[SceneVisualAsset], list[PropVisualAsset], bool]:
    active_router = router or LLMRouter()
    style = project.visual_style_lock

    system_prompt = (
        "你是世界观建筑师兼电影/漫剧美术概念总监。你一方面遵循布兰登·桑德森法则与海明威冰山理论设计"
        "具备社会因果后果的世界法则；另一方面直接产出可供 AI 绘图工具（Midjourney/Flux/即梦/Seedream）"
        "直接使用的「场景描述 + 中英文概念图提示词 + 英文场景视觉锚点词」。"
    )
    user_prompt = f"""项目标题：{project.title}
梗概：{project.selected_logline.logline if project.selected_logline else project.seed_idea}
考据保真度：{project.realism_dial}/5
全局画风锁（必须融入概念图提示词）：
- 名称：{style.name}
- 中文：{style.style_prompt_zh}
- 英文：{style.style_prompt_en}
- 反向词：{style.negative_prompt}

请输出 JSON 对象（严格控制数量与篇幅：world_rules 3 条、scene_assets 2 个、prop_assets 2 个；每条中文描述 ≤ 75 字，每条提示词 ≤ 90 词，禁止长篇百科展开）：
{{
  "world_rules": [
    {{"id": "wr_1", "domain": "...", "title": "...", "rule_statement": "...", "social_consequence": "...", "iceberg_hidden_layer": "..."}}
  ],
  "scene_assets": [
    {{
      "id": "loc_1", "name": "...", "era_and_location": "...", "scene_description": "...",
      "lighting_mood": "...", "researched_details": ["细节1", "细节2", "细节3"],
      "concept_prompt_zh": "中文场景概念图提示词（无人物空镜）",
      "concept_prompt_en": "English cinematic establishing concept art prompt, no people",
      "negative_prompt": "...",
      "visual_anchor_en": "10-20 word consistent English anchor phrase"
    }}
  ],
  "prop_assets": [
    {{
      "id": "prop_1", "name": "...", "narrative_function": "...", "prop_description": "...",
      "concept_prompt_zh": "中文道具概念图提示词",
      "concept_prompt_en": "English macro prop design sheet prompt",
      "negative_prompt": "...",
      "visual_anchor_en": "8-15 word consistent English anchor phrase"
    }}
  ]
}}"""

    raw, meta = await active_router.call_json(
        role="storyboard",
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        task_name="step3_world",
        demo_context={
            "seed_idea": project.seed_idea,
            "visual_style_lock": style.model_dump(),
            "realism_dial": project.realism_dial,
        },
    )
    rules = [WorldRule.model_validate(r) for r in (raw or {}).get("world_rules", [])]
    scenes = [SceneVisualAsset.model_validate(s) for s in (raw or {}).get("scene_assets", [])]
    props = [PropVisualAsset.model_validate(p) for p in (raw or {}).get("prop_assets", [])]
    return rules, scenes, props, bool(meta["used_demo"])
