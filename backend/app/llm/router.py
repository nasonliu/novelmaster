"""Role-based LLM Router with live activity telemetry and Demo Engine fallback."""

from __future__ import annotations

import asyncio
from typing import Any, Callable, Optional

from app.config import PROVIDER_PRESETS
from app.database import load_settings
from app.llm.providers import ProviderError, call_anthropic, call_openai_compatible, extract_json
from app.services import demo_engine
from app.services.activity import activity_tracker, current_project_id


class LLMRouter:
    """Dispatches agent requests to the configured provider/model per role."""

    def __init__(self, settings: Optional[dict[str, Any]] = None) -> None:
        self.settings = settings or load_settings()

    def resolve_target(self, role: str) -> dict[str, Any]:
        use_per_role = bool(self.settings.get("use_per_role_routing", False))
        active_provider = self.settings.get("active_provider", "demo")
        providers = self.settings.get("providers", {})

        if use_per_role:
            slot = (self.settings.get("role_routing") or {}).get(role) or {}
            pid = slot.get("provider") or active_provider
            model = slot.get("model") or ""
        else:
            pid = active_provider
            model = (providers.get(pid) or {}).get("default_model", "")

        preset = PROVIDER_PRESETS.get(pid, PROVIDER_PRESETS["demo"])
        pcfg = providers.get(pid, {})
        api_key = (pcfg.get("api_key") or "").strip()
        base_url = (pcfg.get("base_url") or preset["base_url"]).strip()
        final_model = (model or pcfg.get("default_model") or preset["default_model"]).strip()

        can_call_live = pid != "demo" and (
            not preset.get("requires_key", True) or bool(api_key)
        )
        return {
            "provider_id": pid if can_call_live else "demo",
            "requested_provider_id": pid,
            "protocol": preset["protocol"] if can_call_live else "demo",
            "api_key": api_key,
            "base_url": base_url,
            "model": final_model if can_call_live else "demo-literary-v1",
            "used_demo": not can_call_live,
        }

    def _make_progress_cb(
        self, project_id: str | None
    ) -> Callable[[str, str, str, str], None] | None:
        if not project_id:
            return None

        def _cb(phase: str, message: str, reasoning_delta: str, output_delta: str) -> None:
            activity_tracker.update(
                project_id,
                phase=phase,
                message=message,
                reasoning_delta=reasoning_delta,
                output_delta=output_delta,
            )

        return _cb

    async def call_json(
        self,
        *,
        role: str,
        system_prompt: str,
        user_prompt: str,
        task_name: str,
        demo_context: Optional[dict[str, Any]] = None,
        temperature: float = 0.8,
        max_tokens: int = 4096,
    ) -> tuple[Any, dict[str, Any]]:
        target = self.resolve_target(role)
        project_id = current_project_id.get()
        progress_cb = self._make_progress_cb(project_id)

        if target["used_demo"]:
            if project_id:
                activity_tracker.start_run(
                    project_id,
                    role=role,
                    provider_id="demo",
                    model="demo-literary-v1",
                    task_name=task_name,
                )
            result = demo_engine.run_demo_task(task_name, demo_context or {})
            if project_id:
                activity_tracker.finish_run(project_id, ok=True, message="示例引擎已即时生成完成")
            return result, target

        print(
            f"[LLM] role={role} provider={target['provider_id']} "
            f"model={target['model']} task={task_name}"
        )
        if project_id:
            activity_tracker.start_run(
                project_id,
                role=role,
                provider_id=target["provider_id"],
                model=target["model"],
                task_name=task_name,
            )

        json_sys = system_prompt + "\n\n【重要】只输出合法 JSON，不要附带任何解释文字或 Markdown 前言。"
        try:
            raw = await self._invoke_live(
                target=target,
                system_prompt=json_sys,
                user_prompt=user_prompt,
                expect_json=True,
                temperature=temperature,
                max_tokens=max_tokens,
                progress_cb=progress_cb,
            )
            if project_id:
                activity_tracker.update(project_id, phase="parsing", message="正在解析并校验结构化 JSON...")
            try:
                parsed = extract_json(raw)
                if project_id:
                    activity_tracker.finish_run(project_id, ok=True)
                return parsed, target
            except ValueError:
                if project_id:
                    activity_tracker.update(
                        project_id,
                        phase="retrying",
                        message="首次输出 JSON 格式不完整，正在自动修复重试...",
                    )
                repair_prompt = (
                    user_prompt
                    + "\n\n【格式修复提醒】上一次输出未能解析为合法 JSON。"
                    "请直接输出一个严格合法的 JSON 对象（不要包含解释、注释或多余文字）。"
                )
                raw_retry = await self._invoke_live(
                    target=target,
                    system_prompt=json_sys,
                    user_prompt=repair_prompt,
                    expect_json=False,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    progress_cb=progress_cb,
                )
                if project_id:
                    activity_tracker.update(project_id, phase="parsing", message="正在校验修复后的 JSON...")
                try:
                    parsed = extract_json(raw_retry)
                    if project_id:
                        activity_tracker.finish_run(project_id, ok=True)
                    return parsed, target
                except ValueError as exc:
                    raise ProviderError(
                        f"模型 {target['model']} 输出未能解析为有效 JSON：{exc}"
                    ) from exc
        except asyncio.CancelledError:
            if project_id:
                activity_tracker.cancel_run(project_id)
            raise ProviderError("任务已由用户中止。")
        except Exception as exc:
            if project_id:
                activity_tracker.finish_run(project_id, ok=False, message=str(exc)[:180])
            raise

    async def call_text(
        self,
        *,
        role: str,
        system_prompt: str,
        user_prompt: str,
        task_name: str,
        demo_context: Optional[dict[str, Any]] = None,
        temperature: float = 0.85,
        max_tokens: int = 4096,
    ) -> tuple[str, dict[str, Any]]:
        target = self.resolve_target(role)
        project_id = current_project_id.get()
        progress_cb = self._make_progress_cb(project_id)

        if target["used_demo"]:
            result = demo_engine.run_demo_task(task_name, demo_context or {})
            return str(result), target

        print(
            f"[LLM] role={role} provider={target['provider_id']} "
            f"model={target['model']} task={task_name}"
        )
        if project_id:
            activity_tracker.start_run(
                project_id,
                role=role,
                provider_id=target["provider_id"],
                model=target["model"],
                task_name=task_name,
            )
        try:
            raw = await self._invoke_live(
                target=target,
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                expect_json=False,
                temperature=temperature,
                max_tokens=max_tokens,
                progress_cb=progress_cb,
            )
            if project_id:
                activity_tracker.finish_run(project_id, ok=True)
            return raw, target
        except asyncio.CancelledError:
            if project_id:
                activity_tracker.cancel_run(project_id)
            raise ProviderError("任务已由用户中止。")
        except Exception as exc:
            if project_id:
                activity_tracker.finish_run(project_id, ok=False, message=str(exc)[:180])
            raise

    async def _invoke_live(
        self,
        *,
        target: dict[str, Any],
        system_prompt: str,
        user_prompt: str,
        expect_json: bool,
        temperature: float,
        max_tokens: int,
        progress_cb: Callable[[str, str, str, str], None] | None = None,
    ) -> str:
        if target["protocol"] == "anthropic":
            if progress_cb:
                progress_cb("connecting", f"正在调用 Anthropic {target['model']}...", "", "")
            text = await call_anthropic(
                api_key=target["api_key"],
                base_url=target["base_url"],
                model=target["model"],
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            if progress_cb and text:
                progress_cb("generating", "正在接收 Claude 输出...", "", text)
            return text
        return await call_openai_compatible(
            api_key=target["api_key"],
            base_url=target["base_url"],
            model=target["model"],
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            expect_json=expect_json,
            temperature=temperature,
            max_tokens=max_tokens,
            progress_cb=progress_cb,
        )
