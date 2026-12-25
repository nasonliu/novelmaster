"""Step 7: Literary Critics Review Panel (Structure / OOC / Research / Anti-Slop) & Surgical Patch."""

from __future__ import annotations

import json

from app.llm.router import LLMRouter
from app.models.schemas import CriticScore, ProjectState, SceneCard
from app.services.anti_slop import scan_ai_slop


async def review_scene_prose(
    project: ProjectState,
    scene: SceneCard,
    novel_prose: str,
    router: LLMRouter | None = None,
) -> tuple[list[CriticScore], bool]:
    active_router = router or LLMRouter()
    dossiers = [d for d in project.research_dossiers if d.id in scene.attached_dossier_ids]
    guards = [g for d in dossiers for g in d.anachronism_guards]
    slop_report = scan_ai_slop(
        novel_prose,
        extra_banned=project.prose_style_profile.banned_phrases,
        entity_glossary=project.entity_glossary,
    )

    system_prompt = (
        "你是严苛的「文学批评评审团」，由四位专家组成：\n"
        "1. 结构与节奏评委（麦基价值电荷、鸿沟与留白）；\n"
        "2. 人物与 OOC 评委（巴赫金复调、语言指纹、聚焦是否越界）；\n"
        "3. 考据与红线评委（时代禁忌、是否掉书袋、专名旧名残留检查）；\n"
        "4. 修辞与去 AI 味评委（结合程序预扫描命中的套话红黑榜严格扣分并逐条给出改法）。"
    )
    user_prompt = f"""场景目标：{scene.value_axis}（{scene.value_start} → {scene.value_end}）
时代红线：{json.dumps(guards, ensure_ascii=False)}
去 AI 味程序预扫描（得分越高套话越重={slop_report['slop_score']}/100）：{json.dumps(slop_report['hits'], ensure_ascii=False)}
旧专名残留（严禁出现）：{json.dumps(slop_report['former_name_leaks'], ensure_ascii=False)}
待审小说正文：
{novel_prose}

请返回 JSON `{{"critics": [{{critic_name, dimension("structure"|"ooc"|"research"|"anti_slop"), score(1-10), verdict, issues([{{excerpt, problem, fix_suggestion}}])}}]}}`（严格 4 位评委）。"""

    raw, meta = await active_router.call_json(
        role="critic",
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        task_name="step7_critics",
        demo_context={"novel_prose": novel_prose, "scene": scene.model_dump()},
    )
    critics = [CriticScore.model_validate(c) for c in (raw or {}).get("critics", [])]
    return critics, bool(meta["used_demo"])


async def apply_critic_patches(
    project: ProjectState,
    scene: SceneCard,
    novel_prose: str,
    critics: list[CriticScore],
    router: LLMRouter | None = None,
) -> tuple[str, bool]:
    active_router = router or LLMRouter()
    issues_dump = [
        {"critic": c.critic_name, "issue": i.model_dump()}
        for c in critics
        for i in c.issues
    ]
    system_prompt = "你是文学精修编辑。请仅针对评审团指出的具体段落做手术刀式修改，保留原本的节奏、聚焦与人物声音，不要重写无关句子。"
    user_prompt = f"""原正文：
{novel_prose}

需精修问题清单：
{json.dumps(issues_dump, ensure_ascii=False)}

请返回 JSON `{{"novel_prose": "精修后的完整正文"}}`。"""

    raw, meta = await active_router.call_json(
        role="writer",
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        task_name="step7_patch",
        demo_context={"novel_prose": novel_prose, "critics": issues_dump},
    )
    patched = str((raw or {}).get("novel_prose") or novel_prose).strip()
    return patched, bool(meta["used_demo"])
