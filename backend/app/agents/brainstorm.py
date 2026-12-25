"""Step 1: Brainstorming option decks and card fusion."""

from __future__ import annotations

import json
import uuid

from app.llm.router import LLMRouter
from app.models.schemas import LoglineOption, ProjectState
from app.theory.presets import get_school


async def generate_logline_options(
    project: ProjectState,
    seed_idea: str,
    router: LLMRouter | None = None,
) -> tuple[list[LoglineOption], bool]:
    active_router = router or LLMRouter()
    school = get_school(project.literary_school_id)
    modes_str = " / ".join(project.output_modes)

    system_prompt = (
        "你是资深总编剧与文学策划师。你的工作不是直接写大纲，而是为用户提供 4 张气质截然不同、"
        "均具备强冲突与高视觉辨识度的「高概念提案卡」，让用户通过点击即可开启创作。\n"
        f"{school['prompt_directive']}"
    )
    user_prompt = f"""灵感种子：{seed_idea or '请构思一个有历史/现实质感与强戏剧反讽的故事'}
目标产出：{modes_str}
主画风锁：{project.visual_style_lock.name}

请输出 JSON 对象，包含 `options` 数组（严格 4 张卡片），每张卡片字段：
{{
  "id": "opt_1",
  "title": "短促有力的作品名",
  "logline": "一句话高概念钩子（45-90字，含主角缺陷、事件与危机）",
  "core_conflict": "核心外部与内部冲突",
  "moral_dilemma": "麦基式两难抉择（两善相争或两恶取轻）",
  "protagonist_hook": "记忆点鲜明的主角特质与专长",
  "visual_selling_point": "适合 AI 漫剧概念图与 3 秒开场的视觉卖点",
  "genre_tags": ["标签1", "标签2", "标签3"],
  "theory_notes": "应用的文学理论说明"
}}"""

    raw, meta = await active_router.call_json(
        role="architect",
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        task_name="step1_brainstorm",
        demo_context={"seed_idea": seed_idea, "literary_school_id": project.literary_school_id},
    )
    options = []
    for idx, item in enumerate((raw or {}).get("options", [])[:4], start=1):
        if not item.get("id"):
            item["id"] = f"opt_{idx}_{uuid.uuid4().hex[:4]}"
        options.append(LoglineOption.model_validate(item))
    return options, bool(meta["used_demo"])


async def fuse_logline_options(
    project: ProjectState,
    option_a: LoglineOption,
    option_b: LoglineOption,
    user_note: str = "",
    router: LLMRouter | None = None,
) -> tuple[LoglineOption, bool]:
    active_router = router or LLMRouter()
    system_prompt = "你是总编剧。请将两张高概念提案的优势精准熔炼成一张更立体、更具冲突张力的新提案卡。"
    user_prompt = f"""提案 A：{json.dumps(option_a.model_dump(), ensure_ascii=False)}
提案 B：{json.dumps(option_b.model_dump(), ensure_ascii=False)}
用户补充偏好：{user_note or '保留最强戏剧钩子与最鲜明视觉卖点'}

返回 JSON 对象 `{{"option": {{...LoglineOption字段...}}}}`。"""

    raw, meta = await active_router.call_json(
        role="architect",
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        task_name="step1_fuse",
        demo_context={
            "option_a": option_a.model_dump(),
            "option_b": option_b.model_dump(),
            "user_note": user_note,
        },
    )
    opt_data = (raw or {}).get("option") or raw
    if not opt_data.get("id"):
        opt_data["id"] = f"opt_fuse_{uuid.uuid4().hex[:6]}"
    return LoglineOption.model_validate(opt_data), bool(meta["used_demo"])
