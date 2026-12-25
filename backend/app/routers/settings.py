"""Settings & presets endpoints (multi-provider LLM config, key masking, connection test)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.config import AGENT_ROLES, PROVIDER_PRESETS, ROUTING_PRESETS, mask_secret
from app.database import load_settings, save_settings
from app.llm.providers import fetch_provider_models, test_provider_connection
from app.theory.presets import (
    BOOK_SCALE_PRESETS,
    LITERARY_SCHOOLS,
    NARRATIVE_OPTIONS,
    PROSE_STYLE_PRESETS,
    STARTER_INSPIRATIONS,
    VISUAL_STYLE_PRESETS,
)

router = APIRouter(prefix="/api", tags=["settings"])


def _sanitize_settings_for_client(raw: dict[str, Any]) -> dict[str, Any]:
    out = {
        "active_provider": raw.get("active_provider", "demo"),
        "routing_preset": raw.get("routing_preset", "balanced"),
        "use_per_role_routing": bool(raw.get("use_per_role_routing", False)),
        "role_routing": raw.get("role_routing", {}),
        "providers": {},
        "web_search": {
            "enable_web_search": bool((raw.get("web_search") or {}).get("enable_web_search", False)),
            "has_tavily_key": bool((raw.get("web_search") or {}).get("tavily_key")),
            "tavily_key_masked": mask_secret((raw.get("web_search") or {}).get("tavily_key", "")),
            "has_bocha_key": bool((raw.get("web_search") or {}).get("bocha_key")),
            "bocha_key_masked": mask_secret((raw.get("web_search") or {}).get("bocha_key", "")),
        },
    }
    for pid, cfg in (raw.get("providers") or {}).items():
        key = cfg.get("api_key", "")
        out["providers"][pid] = {
            "has_api_key": bool(key),
            "api_key_masked": mask_secret(key),
            "base_url": cfg.get("base_url", ""),
            "default_model": cfg.get("default_model", ""),
            "fetched_models": list(cfg.get("fetched_models") or []),
            "enabled": bool(cfg.get("enabled", False)),
        }
    return out


@router.get("/health")
async def health() -> dict[str, Any]:
    return {"status": "ok", "service": "NovelMaster Studio"}


@router.get("/presets")
async def get_presets() -> dict[str, Any]:
    return {
        "literary_schools": LITERARY_SCHOOLS,
        "visual_styles": VISUAL_STYLE_PRESETS,
        "book_scales": BOOK_SCALE_PRESETS,
        "prose_styles": PROSE_STYLE_PRESETS,
        "narrative_options": NARRATIVE_OPTIONS,
        "starter_inspirations": STARTER_INSPIRATIONS,
        "providers": list(PROVIDER_PRESETS.values()),
        "routing_presets": list(ROUTING_PRESETS.values()),
        "agent_roles": AGENT_ROLES,
    }


@router.get("/settings")
async def get_settings() -> dict[str, Any]:
    raw = load_settings()
    return _sanitize_settings_for_client(raw)


class SettingsUpdatePayload(BaseModel):
    active_provider: str | None = None
    routing_preset: str | None = None
    use_per_role_routing: bool | None = None
    role_routing: dict[str, dict[str, str]] | None = None
    providers: dict[str, dict[str, Any]] | None = None
    web_search: dict[str, Any] | None = None
    auto_fetch_models: bool = False


@router.put("/settings")
async def update_settings(payload: SettingsUpdatePayload) -> dict[str, Any]:
    current = load_settings()

    if payload.active_provider is not None and payload.active_provider in PROVIDER_PRESETS:
        current["active_provider"] = payload.active_provider
    if payload.routing_preset is not None:
        current["routing_preset"] = payload.routing_preset
    if payload.use_per_role_routing is not None:
        current["use_per_role_routing"] = payload.use_per_role_routing
    if payload.role_routing is not None:
        current["role_routing"] = payload.role_routing

    if payload.providers:
        for pid, incoming in payload.providers.items():
            if pid not in current["providers"]:
                continue
            target = current["providers"][pid]
            if "api_key" in incoming and incoming["api_key"] is not None:
                val = str(incoming["api_key"]).strip()
                # Empty string only clears if clear_api_key flag is set; ignore masked echoes
                if incoming.get("clear_api_key"):
                    target["api_key"] = ""
                elif val and "..." not in val and val != "****":
                    target["api_key"] = val
            if incoming.get("base_url") is not None:
                target["base_url"] = str(incoming["base_url"]).strip()
            if incoming.get("default_model") is not None:
                target["default_model"] = str(incoming["default_model"]).strip()
            if "enabled" in incoming:
                target["enabled"] = bool(incoming["enabled"])

    if payload.web_search:
        ws = current["web_search"]
        if "enable_web_search" in payload.web_search:
            ws["enable_web_search"] = bool(payload.web_search["enable_web_search"])
        for field in ("tavily_key", "bocha_key"):
            if field in payload.web_search and payload.web_search[field] is not None:
                val = str(payload.web_search[field]).strip()
                if payload.web_search.get(f"clear_{field}"):
                    ws[field] = ""
                elif val and "..." not in val and val != "****":
                    ws[field] = val

    if payload.auto_fetch_models:
        active_pid = current.get("active_provider", "demo")
        if active_pid != "demo" and active_pid in current.get("providers", {}):
            cfg = current["providers"][active_pid]
            try:
                res = await fetch_provider_models(
                    provider_id=active_pid,
                    api_key=cfg.get("api_key", ""),
                    base_url=cfg.get("base_url", ""),
                )
                if res.get("ok") and res.get("models"):
                    cfg["fetched_models"] = res["models"]
                    if not cfg.get("default_model"):
                        cfg["default_model"] = res["models"][0]
            except Exception:
                pass

    saved = save_settings(current)
    return _sanitize_settings_for_client(saved)


class FetchModelsPayload(BaseModel):
    provider_id: str
    api_key: str | None = Field(default=None)
    base_url: str | None = Field(default=None)


@router.post("/settings/models")
async def fetch_models(payload: FetchModelsPayload) -> dict[str, Any]:
    current = load_settings()
    stored = (current.get("providers") or {}).get(payload.provider_id, {})
    incoming_key = (payload.api_key or "").strip()
    if incoming_key and "..." not in incoming_key and incoming_key != "****":
        effective_key = incoming_key
    else:
        effective_key = stored.get("api_key", "")
    effective_base = (payload.base_url or stored.get("base_url") or "").strip()

    res = await fetch_provider_models(
        provider_id=payload.provider_id,
        api_key=effective_key,
        base_url=effective_base,
    )
    if res.get("ok") and res.get("models") and payload.provider_id in current.get("providers", {}):
        target = current["providers"][payload.provider_id]
        target["fetched_models"] = res["models"]
        if not target.get("default_model"):
            target["default_model"] = res["models"][0]
        saved = save_settings(current)
        res["settings"] = _sanitize_settings_for_client(saved)
    return res


class TestProviderPayload(BaseModel):
    provider_id: str
    api_key: str | None = Field(default=None)
    base_url: str | None = Field(default=None)
    model: str | None = Field(default=None)


@router.post("/settings/test")
async def test_provider(payload: TestProviderPayload) -> dict[str, Any]:
    current = load_settings()
    stored = (current.get("providers") or {}).get(payload.provider_id, {})
    incoming_key = (payload.api_key or "").strip()
    if incoming_key and "..." not in incoming_key and incoming_key != "****":
        effective_key = incoming_key
    else:
        effective_key = stored.get("api_key", "")
    effective_base = (payload.base_url or stored.get("base_url") or "").strip()
    effective_model = (payload.model or stored.get("default_model") or "").strip()
    return await test_provider_connection(
        provider_id=payload.provider_id,
        api_key=effective_key,
        base_url=effective_base,
        model=effective_model,
    )
