"""Multi-provider LLM invocation helpers and resilient JSON extraction."""

from __future__ import annotations

import json
import re
import time
from typing import Any, Callable

import httpx
from openai import AsyncOpenAI

from app.config import PROVIDER_PRESETS


class ProviderError(RuntimeError):
    """Raised when an external LLM provider call fails."""


def extract_json(text: str) -> Any:
    """Extract JSON object/array from model output, stripping <think> tags and fences."""
    cleaned = re.sub(r"<think>[\s\S]*?</think>", "", text or "", flags=re.IGNORECASE).strip()
    if not cleaned:
        raise ValueError("模型返回内容为空，无法解析 JSON。")

    # 1. Try fenced ```json ... ``` blocks
    fenced = re.findall(r"```(?:json)?\s*([\s\S]*?)```", cleaned, flags=re.IGNORECASE)
    for block in fenced:
        try:
            return _parse_lenient(block.strip())
        except Exception:
            continue

    # 2. Direct parse
    try:
        return _parse_lenient(cleaned)
    except Exception:
        pass

    # 3. Extract outermost {...} or [...]
    obj_start = cleaned.find("{")
    obj_end = cleaned.rfind("}")
    arr_start = cleaned.find("[")
    arr_end = cleaned.rfind("]")

    candidates: list[str] = []
    if obj_start != -1 and obj_end > obj_start:
        candidates.append(cleaned[obj_start : obj_end + 1])
    if arr_start != -1 and arr_end > arr_start:
        candidates.append(cleaned[arr_start : arr_end + 1])

    candidates.sort(key=len, reverse=True)
    for cand in candidates:
        try:
            return _parse_lenient(cand)
        except Exception:
            continue

    raise ValueError(f"无法从模型输出中提取有效 JSON：{cleaned[:200]}")


def _parse_lenient(raw: str) -> Any:
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        # Remove trailing commas before } or ]
        repaired = re.sub(r",\s*([}\]])", r"\1", raw)
        return json.loads(repaired)


def _is_openai_reasoning_family(model: str) -> bool:
    low = (model or "").lower()
    return bool(re.search(r"(^|[-_/])(gpt-5|gpt-6|o1|o3|o4)([-_.]|$)", low)) or any(
        low.startswith(p) for p in ("gpt-5", "gpt-6", "o1", "o3", "o4")
    )


def is_reasoning_model(model: str) -> bool:
    low = (model or "").lower()
    if _is_openai_reasoning_family(low):
        return True
    return any(tok in low for tok in ("reasoner", "qwq", "thinking", "-r1", "/r1"))


def _extract_response_content(resp: Any) -> tuple[str, str]:
    """Extract cleaned text content and a concise diagnostic string from a chat completion."""
    choices = getattr(resp, "choices", None) or []
    if not choices:
        return "", "choices 为空"
    choice = choices[0]
    finish_reason = getattr(choice, "finish_reason", None) or "unknown"
    msg = getattr(choice, "message", None)
    raw_content = getattr(msg, "content", None) if msg is not None else None
    refusal = getattr(msg, "refusal", None) if msg is not None else None

    if isinstance(raw_content, str):
        text = raw_content
    elif isinstance(raw_content, list):
        parts: list[str] = []
        for item in raw_content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                t = item.get("text")
                if t:
                    parts.append(str(t))
            else:
                t = getattr(item, "text", None)
                if t:
                    parts.append(str(t))
        text = "\n".join(parts)
    else:
        text = ""

    cleaned = re.sub(r"<think>[\s\S]*?</think>", "", text, flags=re.IGNORECASE).strip()

    usage = getattr(resp, "usage", None)
    usage_parts: list[str] = []
    if usage is not None:
        comp_tok = getattr(usage, "completion_tokens", None)
        if comp_tok is not None:
            usage_parts.append(f"completion_tokens={comp_tok}")
        details = getattr(usage, "completion_tokens_details", None)
        if details is not None:
            r_tok = getattr(details, "reasoning_tokens", None)
            if r_tok is not None:
                usage_parts.append(f"reasoning_tokens={r_tok}")

    diag_items = [f"finish_reason={finish_reason}"]
    if usage_parts:
        diag_items.append(", ".join(usage_parts))
    if refusal:
        diag_items.append(f"refusal={str(refusal)[:120]}")
    return cleaned, "; ".join(diag_items)


NON_CHAT_MODEL_KEYWORDS = (
    "whisper",
    "tts-",
    "dall-e",
    "embedding",
    "moderation",
    "babbage-002",
    "davinci-002",
    "gpt-image",
    "realtime",
    "transcribe",
    "sora",
    "audio-preview",
    "search-preview",
)

FLAGSHIP_PREFIXES = (
    "gpt-5",
    "gpt-4.1",
    "gpt-4o",
    "o4",
    "o3",
    "o1",
    "claude-",
    "deepseek-",
    "qwen-",
    "gemini-",
)


def _rank_model(model_id: str) -> tuple[int, str]:
    low = model_id.lower()
    for idx, prefix in enumerate(FLAGSHIP_PREFIXES):
        if low.startswith(prefix):
            return (idx, low)
    return (len(FLAGSHIP_PREFIXES), low)


async def fetch_provider_models(
    *,
    provider_id: str,
    api_key: str,
    base_url: str,
) -> dict[str, Any]:
    """Fetch live available chat models from a provider's /models endpoint."""
    if provider_id == "demo":
        return {
            "ok": True,
            "provider": "demo",
            "models": ["demo-literary-v1"],
            "count": 1,
            "message": "内置示例模型已就绪",
        }

    preset = PROVIDER_PRESETS.get(provider_id)
    if not preset:
        return {
            "ok": False,
            "provider": provider_id,
            "models": [],
            "count": 0,
            "message": f"未知模型提供商：{provider_id}",
        }

    clean_key = (api_key or "").strip()
    if preset.get("requires_key", True) and not clean_key:
        return {
            "ok": False,
            "provider": provider_id,
            "models": [],
            "count": 0,
            "message": "请先填写 API Key 再拉取模型列表。",
        }

    raw_base = (base_url or "").strip() or preset["base_url"]
    if not raw_base:
        return {
            "ok": False,
            "provider": provider_id,
            "models": [],
            "count": 0,
            "message": "请先填写接口地址 Base URL。",
        }

    headers: dict[str, str] = {}
    if preset["protocol"] == "anthropic":
        stripped = raw_base.rstrip("/")
        if stripped.endswith("/messages"):
            models_url = stripped[: -len("/messages")] + "/models"
        else:
            models_url = stripped + "/models"
        headers = {
            "x-api-key": clean_key,
            "anthropic-version": "2023-06-01",
        }
    else:
        stripped = raw_base.rstrip("/")
        if stripped.endswith("/chat/completions"):
            stripped = stripped[: -len("/chat/completions")]
        models_url = stripped + "/models"
        if clean_key:
            headers["Authorization"] = f"Bearer {clean_key}"

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(models_url, headers=headers)
        if resp.status_code >= 400:
            return {
                "ok": False,
                "provider": provider_id,
                "models": [],
                "count": 0,
                "message": f"拉取模型失败 (HTTP {resp.status_code})：{resp.text[:200]}",
            }
        payload = resp.json()
        raw_ids: list[str] = []
        if isinstance(payload.get("data"), list):
            for item in payload["data"]:
                if isinstance(item, dict) and item.get("id"):
                    raw_ids.append(str(item["id"]).strip())
        elif isinstance(payload.get("models"), list):
            for item in payload["models"]:
                if isinstance(item, dict):
                    mid = item.get("name") or item.get("id")
                    if mid:
                        raw_ids.append(str(mid).strip())

        deduped = list(dict.fromkeys(mid for mid in raw_ids if mid))
        filtered = [
            mid for mid in deduped if not any(kw in mid.lower() for kw in NON_CHAT_MODEL_KEYWORDS)
        ]
        chosen = filtered if filtered else deduped
        chosen.sort(key=_rank_model)

        if not chosen:
            return {
                "ok": False,
                "provider": provider_id,
                "models": [],
                "count": 0,
                "message": "接口未返回可用模型列表。",
            }

        return {
            "ok": True,
            "provider": provider_id,
            "models": chosen,
            "count": len(chosen),
            "message": f"已拉取 {len(chosen)} 个可用模型",
        }
    except Exception as exc:
        return {
            "ok": False,
            "provider": provider_id,
            "models": [],
            "count": 0,
            "message": f"拉取模型失败：{exc}",
        }


async def _consume_completion_response(
    resp: Any,
    progress_cb: Callable[[str, str, str, str], None] | None = None,
) -> tuple[str, str]:
    """Consume either an async-iterable stream or a single non-stream completion response."""
    if not hasattr(resp, "__aiter__"):
        content, diag = _extract_response_content(resp)
        if content and progress_cb:
            progress_cb("generating", "正在接收模型输出...", "", content)
        return content, diag

    content_parts: list[str] = []
    reasoning_parts: list[str] = []
    finish_reason = "unknown"
    refusal_text = ""
    usage_obj = None

    async for chunk in resp:
        usage_chunk = getattr(chunk, "usage", None)
        if usage_chunk is not None:
            usage_obj = usage_chunk
        choices = getattr(chunk, "choices", None) or []
        if not choices:
            continue
        choice = choices[0]
        fr = getattr(choice, "finish_reason", None)
        if fr:
            finish_reason = str(fr)
        delta = getattr(choice, "delta", None)
        if delta is None:
            continue

        # Read reasoning delta across OpenAI/DeepSeek/Qwen/Ollama field conventions
        r_delta = getattr(delta, "reasoning_content", None) or getattr(delta, "reasoning", None)
        if not r_delta:
            extra = getattr(delta, "model_extra", None) or {}
            if isinstance(extra, dict):
                r_delta = extra.get("reasoning_content") or extra.get("reasoning")
        if r_delta:
            r_str = str(r_delta)
            reasoning_parts.append(r_str)
            if progress_cb:
                progress_cb("reasoning", "模型深度推理中...", r_str, "")

        ref = getattr(delta, "refusal", None)
        if ref:
            refusal_text += str(ref)

        c_delta = getattr(delta, "content", None)
        if isinstance(c_delta, str) and c_delta:
            content_parts.append(c_delta)
            if progress_cb:
                progress_cb("generating", "正在流式输出结构化内容...", "", c_delta)
        elif isinstance(c_delta, list):
            for item in c_delta:
                t = item.get("text") if isinstance(item, dict) else getattr(item, "text", None)
                if t:
                    t_str = str(t)
                    content_parts.append(t_str)
                    if progress_cb:
                        progress_cb("generating", "正在流式输出结构化内容...", "", t_str)

    full_text = "".join(content_parts)
    cleaned = re.sub(r"<think>[\s\S]*?</think>", "", full_text, flags=re.IGNORECASE).strip()

    usage_parts: list[str] = []
    if usage_obj is not None:
        comp_tok = getattr(usage_obj, "completion_tokens", None)
        if comp_tok is not None:
            usage_parts.append(f"completion_tokens={comp_tok}")
        details = getattr(usage_obj, "completion_tokens_details", None)
        if details is not None:
            r_tok = getattr(details, "reasoning_tokens", None)
            if r_tok is not None:
                usage_parts.append(f"reasoning_tokens={r_tok}")
    if reasoning_parts:
        usage_parts.append(f"stream_reasoning_chars={sum(len(p) for p in reasoning_parts)}")

    diag_items = [f"finish_reason={finish_reason}"]
    if usage_parts:
        diag_items.append(", ".join(usage_parts))
    if refusal_text:
        diag_items.append(f"refusal={refusal_text[:120]}")
    return cleaned, "; ".join(diag_items)


async def call_openai_compatible(
    *,
    api_key: str,
    base_url: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    expect_json: bool = False,
    temperature: float = 0.8,
    max_tokens: int = 4096,
    timeout: float = 120.0,
    progress_cb: Callable[[str, str, str, str], None] | None = None,
) -> str:
    """Invoke any OpenAI-compatible chat completion API with streaming progress telemetry."""
    effective_key = api_key.strip() or "ollama-local"
    client = AsyncOpenAI(
        api_key=effective_key,
        base_url=base_url.rstrip("/"),
        timeout=float(timeout),
        max_retries=0,
    )
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]

    kwargs: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "stream": True,
        "stream_options": {"include_usage": True},
    }
    reasoning = is_reasoning_model(model)
    openai_reasoning = _is_openai_reasoning_family(model)
    if reasoning:
        if openai_reasoning:
            kwargs["max_completion_tokens"] = max(max_tokens * 2, 8192)
            kwargs["reasoning_effort"] = "low"
        else:
            kwargs["max_tokens"] = max(max_tokens * 2, 8192)
    else:
        kwargs["temperature"] = temperature
        kwargs["max_tokens"] = max_tokens

    if expect_json and not reasoning:
        kwargs["response_format"] = {"type": "json_object"}

    if progress_cb:
        progress_cb("connecting", f"正在连接 {model}...", "", "")

    resp = None
    last_exc: Exception | None = None
    for attempt in range(5):
        try:
            resp = await client.chat.completions.create(**kwargs)
            last_exc = None
            break
        except Exception as exc:
            last_exc = exc
            err_msg = str(exc)
            err_low = err_msg.lower()
            adapted = False

            if "reasoning_effort" in kwargs and "reasoning_effort" in err_low:
                kwargs.pop("reasoning_effort", None)
                adapted = True

            if "stream_options" in kwargs and (
                "stream_options" in err_low or "include_usage" in err_low
            ):
                kwargs.pop("stream_options", None)
                adapted = True

            if kwargs.get("stream") and (
                "stream" in err_low and ("unsupported" in err_low or "not supported" in err_low)
            ):
                kwargs.pop("stream", None)
                kwargs.pop("stream_options", None)
                adapted = True

            if "response_format" in kwargs and (
                "json_object" in err_low or "response_format" in err_low
            ):
                kwargs.pop("response_format", None)
                adapted = True

            if "max_tokens" in kwargs and (
                "max_completion_tokens" in err_low
                or ("max_tokens" in err_low and "unsupported" in err_low)
            ):
                val = int(kwargs.pop("max_tokens"))
                kwargs["max_completion_tokens"] = max(val * 2, 8192)
                kwargs.pop("temperature", None)
                adapted = True

            if "max_completion_tokens" in kwargs and (
                "max_completion_tokens" in err_low
                and ("unsupported" in err_low or "unknown" in err_low or "extra_forbidden" in err_low)
            ):
                val = int(kwargs.pop("max_completion_tokens"))
                kwargs["max_tokens"] = val
                adapted = True

            if "temperature" in kwargs and (
                "temperature" in err_low and ("unsupported" in err_low or "default" in err_low)
            ):
                kwargs.pop("temperature", None)
                adapted = True

            if not adapted and "response_format" in kwargs and "400" in err_msg:
                kwargs.pop("response_format", None)
                adapted = True

            if not adapted or attempt == 4:
                break
            if progress_cb:
                progress_cb("retrying", f"正在适配模型参数重试（第 {attempt + 2} 次）...", "", "")

    if last_exc is not None or resp is None:
        raise ProviderError(f"LLM 调用失败 ({model}): {last_exc}") from last_exc

    content, diag = await _consume_completion_response(resp, progress_cb=progress_cb)
    if content:
        return content

    # Empty content retry once with expanded budget and relaxed parameters
    print(f"[LLM] Empty response from {model}: {diag}")
    if progress_cb:
        progress_cb("retrying", f"首次返回为空（{diag}），正在扩大输出上限并重试...", "", "")
    retry_kwargs = dict(kwargs)
    retry_kwargs.pop("response_format", None)
    retry_kwargs.pop("temperature", None)
    retry_kwargs.pop("reasoning_effort", None)
    if "max_completion_tokens" in retry_kwargs:
        retry_kwargs["max_completion_tokens"] = max(int(retry_kwargs["max_completion_tokens"]) * 2, 16384)
    elif "max_tokens" in retry_kwargs:
        retry_kwargs["max_tokens"] = max(int(retry_kwargs["max_tokens"]) * 2, 16384)
    else:
        retry_kwargs["max_completion_tokens"] = 16384

    retry_messages = [
        {"role": "system", "content": system_prompt},
        {
            "role": "user",
            "content": user_prompt + "\n\n请直接输出完整 JSON，减少冗余思考过程。",
        },
    ]
    retry_kwargs["messages"] = retry_messages

    try:
        retry_resp = await client.chat.completions.create(**retry_kwargs)
    except Exception as retry_exc:
        raise ProviderError(
            f"模型 {model} 首次返回空内容（{diag}），重试失败：{retry_exc}"
        ) from retry_exc

    retry_content, retry_diag = await _consume_completion_response(retry_resp, progress_cb=progress_cb)
    if retry_content:
        return retry_content

    print(f"[LLM] Empty response after retry from {model}: {retry_diag}")
    raise ProviderError(
        f"模型 {model} 返回空内容（{retry_diag}），请重试或在右上角切换其它模型（如 gpt-4.1 / gpt-4o / deepseek-chat）。"
    )


async def call_anthropic(
    *,
    api_key: str,
    base_url: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.8,
    max_tokens: int = 4096,
    timeout: float = 120.0,
) -> str:
    """Invoke Anthropic Claude Messages API directly via httpx."""
    endpoint = base_url.strip() or PROVIDER_PRESETS["anthropic"]["base_url"]
    headers = {
        "x-api-key": api_key.strip(),
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }
    payload = {
        "model": model,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "system": system_prompt,
        "messages": [{"role": "user", "content": user_prompt}],
    }
    async with httpx.AsyncClient(timeout=timeout) as client:
        resp = await client.post(endpoint, headers=headers, json=payload)
        if resp.status_code >= 400:
            raise ProviderError(f"Anthropic 调用失败 (HTTP {resp.status_code}): {resp.text[:300]}")
        data = resp.json()
        blocks = data.get("content", [])
        text_parts = [b.get("text", "") for b in blocks if b.get("type") == "text"]
        return "\n".join(text_parts).strip()


async def test_provider_connection(
    *,
    provider_id: str,
    api_key: str,
    base_url: str,
    model: str,
) -> dict[str, Any]:
    """Strictly test a provider connection and return latency and response preview."""
    if provider_id == "demo":
        return {
            "ok": True,
            "provider": "demo",
            "model": "demo-literary-v1",
            "latency_ms": 12,
            "message": "内置示例演算引擎就绪（无需 API Key）。",
        }

    preset = PROVIDER_PRESETS.get(provider_id)
    if not preset:
        return {"ok": False, "provider": provider_id, "message": f"未知模型提供商：{provider_id}"}

    if preset.get("requires_key", True) and not api_key.strip():
        return {"ok": False, "provider": provider_id, "message": "请先填写 API Key 再测试连接。"}

    effective_base = base_url.strip() or preset["base_url"]
    effective_model = model.strip() or preset["default_model"]
    t0 = time.perf_counter()
    try:
        if preset["protocol"] == "anthropic":
            reply = await call_anthropic(
                api_key=api_key,
                base_url=effective_base,
                model=effective_model,
                system_prompt="你是连接测试助手。",
                user_prompt="请仅回复：OK",
                temperature=0.0,
                max_tokens=32,
                timeout=30.0,
            )
        else:
            reply = await call_openai_compatible(
                api_key=api_key,
                base_url=effective_base,
                model=effective_model,
                system_prompt="你是连接测试助手。",
                user_prompt="请仅回复：OK",
                expect_json=False,
                temperature=0.0,
                max_tokens=32,
                timeout=30.0,
            )
        latency_ms = int((time.perf_counter() - t0) * 1000)
        return {
            "ok": True,
            "provider": provider_id,
            "model": effective_model,
            "latency_ms": latency_ms,
            "message": f"连接成功（{latency_ms} ms），返回：{reply[:60]}",
        }
    except Exception as exc:
        latency_ms = int((time.perf_counter() - t0) * 1000)
        return {
            "ok": False,
            "provider": provider_id,
            "model": effective_model,
            "latency_ms": latency_ms,
            "message": str(exc),
        }
