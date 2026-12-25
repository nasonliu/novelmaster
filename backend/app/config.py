"""Configuration, provider presets, and role-routing defaults for NovelMaster."""

from __future__ import annotations

from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "novelmaster.db"
UPLOAD_DIR = DATA_DIR / "uploads"

DATA_DIR.mkdir(parents=True, exist_ok=True)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

AGENT_ROLES: list[dict[str, str]] = [
    {"id": "architect", "label": "总编剧与结构师", "desc": "头脑风暴、双轨叙事结构、节拍与场景卡"},
    {"id": "research", "label": "考据馆与演绎师", "desc": "资料整理、时代红线校验、虚实演绎与感官切片"},
    {"id": "character", "label": "人物弧光与剧场演员", "desc": "人物档案、认知盲区表演、潜台词与自然对话"},
    {"id": "writer", "label": "执笔叙事者", "desc": "剧本脱壳转小说正文、标准剧本对白"},
    {"id": "storyboard", "label": "概念图与分镜导演", "desc": "画风锁、人物/场景概念图、分镜与图生视频提示词"},
    {"id": "critic", "label": "文学批评评审团", "desc": "结构、OOC、考据红线与去 AI 味诊断及精修"},
]

PROVIDER_PRESETS: dict[str, dict[str, Any]] = {
    "demo": {
        "id": "demo",
        "name": "内置示例演算引擎（免 Key）",
        "protocol": "demo",
        "base_url": "",
        "models": ["demo-literary-v1"],
        "default_model": "demo-literary-v1",
        "requires_key": False,
        "note": "无需 API Key 即可完整体验 7 步文学与漫剧工坊流程。",
    },
    "qwen": {
        "id": "qwen",
        "name": "通义千问 (Qwen / DashScope)",
        "protocol": "openai",
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "models": ["qwen-max", "qwen-plus", "qwen-turbo", "qwen-long"],
        "default_model": "qwen-plus",
        "requires_key": True,
        "note": "中文文学表达与长上下文表现均衡，适合执笔与考据。",
    },
    "deepseek": {
        "id": "deepseek",
        "name": "DeepSeek",
        "protocol": "openai",
        "base_url": "https://api.deepseek.com/v1",
        "models": ["deepseek-chat", "deepseek-reasoner"],
        "default_model": "deepseek-chat",
        "requires_key": True,
        "note": "deepseek-reasoner 适合结构推演与批评诊断，deepseek-chat 适合高速对话与剧本。",
    },
    "openai": {
        "id": "openai",
        "name": "OpenAI",
        "protocol": "openai",
        "base_url": "https://api.openai.com/v1",
        "models": ["gpt-4.1", "gpt-4o", "gpt-4o-mini", "o3-mini"],
        "default_model": "gpt-4.1",
        "requires_key": True,
        "note": "结构化 JSON 输出与英文分镜提示词质量稳定。",
    },
    "kimi": {
        "id": "kimi",
        "name": "月之暗面 Kimi",
        "protocol": "openai",
        "base_url": "https://api.moonshot.cn/v1",
        "models": ["kimi-k2-0711-preview", "moonshot-v1-32k"],
        "default_model": "kimi-k2-0711-preview",
        "requires_key": True,
        "note": "中文语感细腻，适合角色对白与长文本参考资料整理。",
    },
    "zhipu": {
        "id": "zhipu",
        "name": "智谱 GLM",
        "protocol": "openai",
        "base_url": "https://open.bigmodel.cn/api/paas/v4",
        "models": ["glm-4-plus", "glm-4-flash"],
        "default_model": "glm-4-plus",
        "requires_key": True,
        "note": "兼容 OpenAI 协议，glm-4-flash 适合高频低成本沙盒演绎。",
    },
    "siliconflow": {
        "id": "siliconflow",
        "name": "硅基流动 (SiliconFlow)",
        "protocol": "openai",
        "base_url": "https://api.siliconflow.cn/v1",
        "models": ["deepseek-ai/DeepSeek-V3", "Qwen/Qwen2.5-72B-Instruct"],
        "default_model": "deepseek-ai/DeepSeek-V3",
        "requires_key": True,
        "note": "单 Key 聚合多家开源旗舰模型，便于按角色混配。",
    },
    "gemini": {
        "id": "gemini",
        "name": "Google Gemini",
        "protocol": "openai",
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "models": ["gemini-2.5-pro", "gemini-2.5-flash"],
        "default_model": "gemini-2.5-flash",
        "requires_key": True,
        "note": "超长上下文与多模态分镜提示词能力强。",
    },
    "anthropic": {
        "id": "anthropic",
        "name": "Anthropic Claude",
        "protocol": "anthropic",
        "base_url": "https://api.anthropic.com/v1/messages",
        "models": ["claude-sonnet-4-20250514", "claude-3-7-sonnet-20250219"],
        "default_model": "claude-sonnet-4-20250514",
        "requires_key": True,
        "note": "文学质感与潜台词细腻度极佳，使用原生 Messages 协议。",
    },
    "openrouter": {
        "id": "openrouter",
        "name": "OpenRouter",
        "protocol": "openai",
        "base_url": "https://openrouter.ai/api/v1",
        "models": ["deepseek/deepseek-chat-v3-0324", "anthropic/claude-sonnet-4"],
        "default_model": "deepseek/deepseek-chat-v3-0324",
        "requires_key": True,
        "note": "统一网关，支持跨厂商模型灵活切换。",
    },
    "custom": {
        "id": "custom",
        "name": "自定义 OpenAI 兼容接口（含 Ollama）",
        "protocol": "openai",
        "base_url": "http://localhost:11434/v1",
        "models": ["qwen2.5:14b", "llama3.1:8b"],
        "default_model": "qwen2.5:14b",
        "requires_key": False,
        "note": "可接入本地 Ollama、vLLM、OneAPI 或任意 OpenAI 兼容端点。",
    },
}

ROUTING_PRESETS: dict[str, dict[str, Any]] = {
    "quality": {
        "id": "quality",
        "name": "极致品质",
        "desc": "架构、执笔、评审优先使用旗舰模型或推理模型。",
        "roles": {
            "architect": {"provider": "deepseek", "model": "deepseek-reasoner"},
            "research": {"provider": "qwen", "model": "qwen-max"},
            "character": {"provider": "deepseek", "model": "deepseek-chat"},
            "writer": {"provider": "qwen", "model": "qwen-max"},
            "storyboard": {"provider": "openai", "model": "gpt-4.1"},
            "critic": {"provider": "deepseek", "model": "deepseek-reasoner"},
        },
    },
    "balanced": {
        "id": "balanced",
        "name": "性价比均衡",
        "desc": "主流创作用均衡旗舰，剧场与考据用高性价比模型。",
        "roles": {
            "architect": {"provider": "qwen", "model": "qwen-plus"},
            "research": {"provider": "qwen", "model": "qwen-plus"},
            "character": {"provider": "deepseek", "model": "deepseek-chat"},
            "writer": {"provider": "qwen", "model": "qwen-plus"},
            "storyboard": {"provider": "deepseek", "model": "deepseek-chat"},
            "critic": {"provider": "deepseek", "model": "deepseek-chat"},
        },
    },
    "fast": {
        "id": "fast",
        "name": "极速轻量",
        "desc": "优先选用极速模型，适合快速头脑风暴与多轮试戏。",
        "roles": {
            "architect": {"provider": "qwen", "model": "qwen-turbo"},
            "research": {"provider": "qwen", "model": "qwen-turbo"},
            "character": {"provider": "deepseek", "model": "deepseek-chat"},
            "writer": {"provider": "qwen", "model": "qwen-turbo"},
            "storyboard": {"provider": "openai", "model": "gpt-4o-mini"},
            "critic": {"provider": "qwen", "model": "qwen-turbo"},
        },
    },
}


def default_settings() -> dict[str, Any]:
    """Return initial application settings using built-in demo mode."""
    providers: dict[str, dict[str, Any]] = {}
    for pid, meta in PROVIDER_PRESETS.items():
        providers[pid] = {
            "api_key": "",
            "base_url": meta["base_url"],
            "default_model": meta["default_model"],
            "fetched_models": [],
            "enabled": pid == "demo",
        }
    return {
        "active_provider": "demo",
        "routing_preset": "balanced",
        "use_per_role_routing": False,
        "role_routing": {
            role["id"]: {"provider": "demo", "model": "demo-literary-v1"}
            for role in AGENT_ROLES
        },
        "providers": providers,
        "web_search": {
            "enable_web_search": False,
            "tavily_key": "",
            "bocha_key": "",
        },
    }


def mask_secret(secret: str) -> str:
    """Return a masked display representation of an API key."""
    if not secret:
        return ""
    if len(secret) <= 8:
        return "****"
    return f"{secret[:4]}...{secret[-4:]}"
