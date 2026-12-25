"""Multi-source research collector: local TXT/MD/PDF RAG snippets + optional Web Search."""

from __future__ import annotations

import io
import re
from typing import Any

import httpx
from pypdf import PdfReader

from app.database import list_research_files


def extract_uploaded_file(filename: str, raw_bytes: bytes) -> str:
    """Extract readable plain text from uploaded .txt, .md, or .pdf reference materials."""
    low = (filename or "").lower()
    if low.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(raw_bytes))
        pages = []
        for page in reader.pages[:80]:
            text = page.extract_text() or ""
            if text.strip():
                pages.append(text.strip())
        return "\n\n".join(pages)

    for encoding in ("utf-8-sig", "utf-8", "gb18030", "gbk", "latin-1"):
        try:
            return raw_bytes.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw_bytes.decode("utf-8", errors="ignore")


def search_local_files(project_id: str, query: str, limit: int = 5) -> list[dict[str, str]]:
    """Lightweight keyword-overlap retriever across uploaded local research documents."""
    files = list_research_files(project_id, include_content=True)
    if not files:
        return []

    tokens = _tokenize(query)
    scored: list[tuple[float, dict[str, str]]] = []
    for f in files:
        text = f.get("content_text", "")
        chunks = [c.strip() for c in re.split(r"\n{2,}|(?<=[。！？])\s+", text) if len(c.strip()) >= 12]
        if not chunks and text.strip():
            chunks = [text.strip()[:400]]
        for chunk in chunks:
            score = _overlap_score(tokens, chunk)
            if score > 0 or not tokens:
                scored.append(
                    (
                        score,
                        {
                            "filename": f["filename"],
                            "source": f"本地文献：{f['filename']}",
                            "snippet": chunk[:320],
                        },
                    )
                )
    scored.sort(key=lambda x: x[0], reverse=True)
    if not scored and files:
        return [
            {
                "filename": files[0]["filename"],
                "source": f"本地文献：{files[0]['filename']}",
                "snippet": files[0]["content_text"][:320],
            }
        ]
    return [item for _, item in scored[:limit]]


def _tokenize(text: str) -> set[str]:
    clean = (text or "").lower()
    # Combine English words and 2-gram Chinese segments
    en_words = re.findall(r"[a-z0-9]{2,}", clean)
    zh_runs = re.findall(r"[\u4e00-\u9fff]+", clean)
    zh_grams: list[str] = []
    for run in zh_runs:
        if len(run) <= 4:
            zh_grams.append(run)
        for i in range(len(run) - 1):
            zh_grams.append(run[i : i + 2])
    return set(en_words + zh_grams)


def _overlap_score(query_tokens: set[str], text: str) -> float:
    if not query_tokens:
        return 0.1
    low = text.lower()
    hits = sum(1 for tok in query_tokens if tok in low)
    return hits / max(len(query_tokens), 1)


async def search_web(query: str, settings: dict[str, Any], limit: int = 4) -> list[dict[str, str]]:
    """Search external web sources if enabled in settings (Tavily / Bocha / Wikipedia ZH fallback)."""
    web_cfg = settings.get("web_search") or {}
    if not web_cfg.get("enable_web_search"):
        return []

    tavily_key = (web_cfg.get("tavily_key") or "").strip()
    bocha_key = (web_cfg.get("bocha_key") or "").strip()

    try:
        async with httpx.AsyncClient(timeout=6.0) as client:
            if tavily_key:
                resp = await client.post(
                    "https://api.tavily.com/search",
                    json={"api_key": tavily_key, "query": query, "max_results": limit},
                )
                if resp.status_code == 200:
                    data = resp.json()
                    return [
                        {
                            "source": item.get("title") or item.get("url") or "Tavily 检索",
                            "snippet": (item.get("content") or "")[:300],
                            "url": item.get("url", ""),
                        }
                        for item in data.get("results", [])[:limit]
                    ]

            if bocha_key:
                resp = await client.post(
                    "https://api.bochaai.com/v1/web-search",
                    headers={"Authorization": f"Bearer {bocha_key}", "Content-Type": "application/json"},
                    json={"query": query, "count": limit},
                )
                if resp.status_code == 200:
                    pages = (((resp.json().get("data") or {}).get("webPages") or {}).get("value")) or []
                    return [
                        {
                            "source": p.get("name") or "博查搜索",
                            "snippet": (p.get("snippet") or "")[:300],
                            "url": p.get("url", ""),
                        }
                        for p in pages[:limit]
                    ]

            # Lightweight Wikipedia ZH API fallback (zero key)
            resp = await client.get(
                "https://zh.wikipedia.org/w/api.php",
                params={
                    "action": "query",
                    "list": "search",
                    "srsearch": query,
                    "format": "json",
                    "srlimit": limit,
                },
                headers={"User-Agent": "NovelMasterStudio/0.1 (local literary workbench)"},
            )
            if resp.status_code == 200:
                items = ((resp.json().get("query") or {}).get("search")) or []
                results = []
                for it in items[:limit]:
                    snippet = re.sub(r"<[^>]+>", "", it.get("snippet") or "")
                    results.append(
                        {
                            "source": f"维基百科：{it.get('title', '')}",
                            "snippet": snippet[:300],
                        }
                    )
                return results
    except Exception:
        return []
    return []
