"""Anti-Slop Red/Black List Scanner, Former-Name Leak Guard & Sample Style Imitation."""

from __future__ import annotations

import re
from typing import Any

from app.llm.router import LLMRouter
from app.models.schemas import EntityTerm, ProjectState, SceneCard

DEFAULT_AI_SLOP_PHRASES: list[tuple[str, str]] = [
    # 神态动作套话
    ("眼神中闪过一丝", "神态动作套话"),
    ("闪过一丝", "神态动作套话"),
    ("嘴角勾起一抹", "神态动作套话"),
    ("勾起一抹", "神态动作套话"),
    ("不由自主地", "神态动作套话"),
    ("微微一愣", "神态动作套话"),
    ("倒吸一口凉气", "神态动作套话"),
    ("深深地吸了一口气", "神态动作套话"),
    ("声音低沉而富有磁性", "神态动作套话"),
    ("冷笑一声", "神态动作套话"),
    ("缓缓开口", "神态动作套话"),
    ("指节泛白", "神态动作套话"),
    # 氛围情绪陈词
    ("心中五味杂陈", "氛围情绪陈词"),
    ("五味杂陈", "氛围情绪陈词"),
    ("空气仿佛凝固了", "氛围情绪陈词"),
    ("空气仿佛凝固", "氛围情绪陈词"),
    ("时间仿佛静止了", "氛围情绪陈词"),
    ("内心掀起了惊涛骇浪", "氛围情绪陈词"),
    ("仿佛在诉说着", "氛围情绪陈词"),
    ("命运的齿轮开始转动", "氛围情绪陈词"),
    ("这一刻他终于明白", "氛围情绪陈词"),
    ("如坠冰窟", "氛围情绪陈词"),
    ("压迫感扑面而来", "氛围情绪陈词"),
    # 翻译腔与说明词
    ("某种意义上", "翻译腔与说明词"),
    ("值得注意的是", "翻译腔与说明词"),
    ("总的来说", "翻译腔与说明词"),
    ("毫无疑问", "翻译腔与说明词"),
    ("与此同时", "翻译腔与说明词"),
    ("从某种程度来说", "翻译腔与说明词"),
    ("不禁让人想到", "翻译腔与说明词"),
    ("显而易见", "翻译腔与说明词"),
]


def _snippet_around(text: str, pos: int, length: int, radius: int = 14) -> str:
    start = max(0, pos - radius)
    end = min(len(text), pos + length + radius)
    return text[start:end].replace("\n", " ")


def scan_ai_slop(
    text: str,
    extra_banned: list[str] | None = None,
    entity_glossary: list[EntityTerm] | None = None,
) -> dict[str, Any]:
    """Deterministic scanner for AI-slop clichés, custom blacklist phrases, and renamed former-name leaks."""
    src = text or ""
    if not src.strip():
        return {"total_hits": 0, "slop_score": 0, "hits": [], "former_name_leaks": []}

    checks: list[tuple[str, str]] = list(DEFAULT_AI_SLOP_PHRASES)
    seen_phrases = {p for p, _ in checks}
    for custom in extra_banned or []:
        cp = str(custom or "").strip()
        if cp and cp not in seen_phrases:
            checks.append((cp, "作者自定义黑名单"))
            seen_phrases.add(cp)

    hits: list[dict[str, Any]] = []
    # Scan longer phrases first and mask matched spans to avoid double-counting substrings
    occupied = [False] * len(src)
    total_hits = 0

    for phrase, cat in sorted(checks, key=lambda kv: len(kv[0]), reverse=True):
        positions: list[int] = []
        for m in re.finditer(re.escape(phrase), src):
            s_i, e_i = m.start(), m.end()
            if any(occupied[s_i:e_i]):
                continue
            for idx in range(s_i, e_i):
                occupied[idx] = True
            positions.append(s_i)
        if positions:
            total_hits += len(positions)
            hits.append(
                {
                    "phrase": phrase,
                    "category": cat,
                    "count": len(positions),
                    "samples": [_snippet_around(src, p, len(phrase)) for p in positions[:3]],
                }
            )

    former_name_leaks: list[dict[str, Any]] = []
    for ent in entity_glossary or []:
        for old_n in ent.former_names:
            old_clean = str(old_n or "").strip()
            if not old_clean or old_clean == ent.canonical_name:
                continue
            positions = [m.start() for m in re.finditer(re.escape(old_clean), src)]
            if positions:
                former_name_leaks.append(
                    {
                        "entity_id": ent.id,
                        "old_name": old_clean,
                        "canonical_name": ent.canonical_name,
                        "count": len(positions),
                        "samples": [_snippet_around(src, p, len(old_clean)) for p in positions[:3]],
                    }
                )

    char_len = max(1, len(src.replace("\n", "").replace(" ", "")))
    density = (total_hits * 1000.0) / char_len
    leak_penalty = sum(x["count"] * 10 for x in former_name_leaks)
    slop_score = min(100, int(round(density * 18 + leak_penalty)))

    return {
        "total_hits": total_hits,
        "slop_score": slop_score,
        "hits": hits,
        "former_name_leaks": former_name_leaks,
    }


def _compute_sample_metrics(sample: str) -> dict[str, Any]:
    clean = sample.strip()
    sents = [s.strip() for s in re.split(r"[。！？!?]+", clean) if s.strip()]
    avg_len = sum(len(s) for s in sents) / max(1, len(sents))
    quotes = re.findall(r"[“\"「]([^”\"」]+)[”\"」]", clean)
    dial_chars = sum(len(q) for q in quotes)
    dial_pct = int(round((dial_chars / max(1, len(clean))) * 100))
    return {
        "char_count": len(clean),
        "sentence_count": len(sents),
        "avg_sentence_len": round(avg_len, 1),
        "dialogue_ratio_pct": min(95, max(0, dial_pct)),
    }


async def analyze_style_sample(
    project: ProjectState,
    sample_text: str,
    sample_title: str = "",
    router: LLMRouter | None = None,
) -> tuple[dict[str, Any], bool]:
    """Reverse-engineer ProseStyleProfile, imitation rules, and red/black lists from 1-3 prose excerpts."""
    active_router = router or LLMRouter()
    sample = (sample_text or "").strip()
    if len(sample) < 60:
        raise ValueError("样章文字过短，请至少粘贴 60 字以上的代表段落。")
    metrics = _compute_sample_metrics(sample)

    system_prompt = (
        "你是顶级文体学分析编辑。请从作者提供的样章中逆向提取可执行的文风 DNA，"
        "包括句子节奏、感官/环境/器物/时代/心理配比、必须坚持的红榜技法（3-5条）与必须避开的套话黑榜。"
    )
    user_prompt = f"""样章来源：{sample_title or '未命名样章'}
基础统计：{metrics}
样章内容：
{sample[:3600]}

返回 JSON 对象：
{{
  "preset_id": "era_vernacular|panoramic_realism|iceberg_literary|noir_suspense|ming_qing_huaben|classical_xieyi|stream_interior|hardboiled_minimal|film_montage|genre_fast|warm_folk|cold_gothic",
  "sentence_rhythm": 0-100,
  "sensory_density": 0-100,
  "dialogue_ratio": 0-100,
  "environment_depth": 0-100,
  "object_texture": 0-100,
  "era_atmosphere": 0-100,
  "psychology_depth": 0-100,
  "imitation_summary": "一句话总结文风特征",
  "imitation_rules": ["可执行仿写规则1", "..."],
  "preferred_motifs": ["红榜意象/技法1", "..."],
  "banned_phrases": ["与本样章违和的AI套话/禁忌词1", "..."],
  "style_anchor_excerpt": "样章中最具代表性的 150-240 字原段"
}}"""

    raw, meta = await active_router.call_json(
        role="critic",
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        task_name="step7_style_analyze",
        demo_context={
            "sample_text": sample,
            "sample_title": sample_title,
            "metrics": metrics,
        },
    )
    result = dict(raw or {})
    result["metrics"] = metrics
    result.setdefault("style_anchor_excerpt", sample[:260])
    result["imitation_sample_title"] = sample_title or "样章参考"
    return result, bool(meta["used_demo"])


async def clean_ai_slop_prose(
    project: ProjectState,
    scene: SceneCard,
    prose: str,
    scan_report: dict[str, Any],
    router: LLMRouter | None = None,
) -> tuple[str, bool]:
    """Surgically clean flagged AI-slop clichés and former-entity-name leaks without altering plot."""
    active_router = router or LLMRouter()
    system_prompt = (
        "你是严苛的「去 AI 味」文学终审编辑。请仅针对下方清单命中的陈词滥调、翻译腔和旧专名残留进行外科手术式替换，"
        "用具体的动作、触感、光线与声音重写；严禁删减剧情、严禁改动现用专有名词、严禁输出任何解释或标题。"
    )
    user_prompt = f"""章节：{scene.title}
命中套话清单：{scan_report.get('hits', [])}
旧专名残留（必须全部替换为 canonical_name）：{scan_report.get('former_name_leaks', [])}

待净化正文：
{prose}

请直接输出净化后的完整纯小说正文："""

    text, meta = await active_router.call_text(
        role="writer",
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        task_name="step7_anti_slop_clean",
        demo_context={
            "novel_prose": prose,
            "hits": scan_report.get("hits", []),
            "former_name_leaks": scan_report.get("former_name_leaks", []),
        },
        max_tokens=max(4096, int(len(prose) * 2.2)),
    )
    cleaned = (text or "").strip()
    return cleaned or prose, bool(meta["used_demo"])
