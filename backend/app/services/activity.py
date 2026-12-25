"""In-memory per-project live activity tracker for real-time visual feedback & cancellation."""

from __future__ import annotations

import asyncio
import time
import uuid
from contextvars import ContextVar
from datetime import datetime
from typing import Any

from app.config import AGENT_ROLES

current_project_id: ContextVar[str | None] = ContextVar("current_project_id", default=None)

ROLE_LABELS: dict[str, str] = {r["id"]: r["label"] for r in AGENT_ROLES}

TASK_LABELS: dict[str, str] = {
    "step1_brainstorm": "头脑风暴：生成 4 张高概念提案卡",
    "step1_fuse": "提案融合：熔炼双卡片方案",
    "step2_structure": "叙事结构：生成双轨 Fabula × Syuzhet 时间轴",
    "step3_world": "世界观建筑：规则与场景/道具概念图提示词",
    "step3_research": "考据馆：资料整理、红线与适度演绎方案",
    "step4_characters": "人物设计：弧光档案、定妆概念图与三视图提示词",
    "step4_tune": "人物调音：按性格滑块微调语言指纹",
    "step5_plot": "节拍编排：价值电荷场景卡与认识论信息雾矩阵",
    "step5_worldline_expand": "世界线续排：向后延伸规划新章节",
    "step6_theater_batch": "盲盒剧场：认知隔离双轨飙戏推演",
    "step6_theater_turn": "盲盒剧场：角色单轮接戏酝酿",
    "step6_complications": "舞台导演：设计考据突发并发症卡",
    "step6_reaction": "盲盒剧场：承接导演介入生成后续反应",
    "step7_deliverables": "成品转译：剧本与 AI 漫剧分镜全案",
    "step7_novel_part1": "长篇执笔（第 1 段）：环境铺陈、器物肌理与入戏",
    "step7_novel_part2": "长篇执笔（第 2 段）：冲突升级、心理暗流与收束",
    "step7_novel_part3": "长篇执笔（第 3 段）：高潮爆发与章尾悬念",
    "step7_novel_expand": "深度扩写：丰满环境、器物背景与心理层次",
    "step7_critics": "文学批评院：四维诊断打分",
    "step7_patch": "文学精修：按评审意见定向修改",
    "step7_continuity_extract": "连续性账本：提取本章人物状态快照与伏笔回收",
    "step7_style_analyze": "拆书仿写引擎：解析样章文风 DNA 与红黑榜",
    "step7_selection_rewrite": "局部精修：划词定向改写与 Diff 候选生成",
    "step7_anti_slop_clean": "去 AI 味净化：清除高频套话与旧名残留",
}

PHASE_LABELS: dict[str, str] = {
    "idle": "空闲",
    "connecting": "连接模型接口",
    "reasoning": "模型深度推理中",
    "generating": "流式生成内容中",
    "parsing": "结构化校验入库",
    "retrying": "参数调整/自动重试中",
    "done": "生成完成",
    "error": "执行出错",
    "cancelled": "已中止",
}


def _clock_str() -> str:
    return datetime.now().strftime("%H:%M:%S")


class ActivityTracker:
    """Tracks live LLM execution telemetry per project with cancellation support."""

    def __init__(self) -> None:
        self._state: dict[str, dict[str, Any]] = {}
        self._tasks: dict[str, asyncio.Task[Any]] = {}

    def start_run(
        self,
        project_id: str,
        *,
        role: str,
        provider_id: str,
        model: str,
        task_name: str,
        task_obj: asyncio.Task[Any] | None = None,
    ) -> str:
        run_id = uuid.uuid4().hex[:8]
        now_m = time.monotonic()
        role_label = ROLE_LABELS.get(role, role)
        task_label = TASK_LABELS.get(task_name, task_name)
        msg = f"正在调用 {provider_id} · {model} 执行「{task_label}」"
        self._state[project_id] = {
            "active": True,
            "run_id": run_id,
            "task_name": task_name,
            "task_label": task_label,
            "role": role,
            "role_label": role_label,
            "provider_id": provider_id,
            "model": model,
            "status": "running",
            "phase": "connecting",
            "phase_label": PHASE_LABELS["connecting"],
            "message": msg,
            "started_at": now_m,
            "elapsed_sec": 0.0,
            "reasoning_chars": 0,
            "output_chars": 0,
            "reasoning_tail": "",
            "output_tail": "",
            "events": [{"time": _clock_str(), "text": f"开始：{role_label} · {task_label}（{model}）"}],
        }
        if task_obj is None:
            try:
                task_obj = asyncio.current_task()
            except RuntimeError:
                task_obj = None
        if task_obj is not None:
            self._tasks[project_id] = task_obj
        return run_id

    def update(
        self,
        project_id: str,
        *,
        phase: str | None = None,
        message: str | None = None,
        reasoning_delta: str = "",
        output_delta: str = "",
        log_event: str | None = None,
    ) -> None:
        st = self._state.get(project_id)
        if not st:
            return

        prev_phase = st["phase"]
        if phase:
            st["phase"] = phase
            st["phase_label"] = PHASE_LABELS.get(phase, phase)
        if message:
            st["message"] = message

        if reasoning_delta:
            st["reasoning_chars"] += len(reasoning_delta)
            st["reasoning_tail"] = (st["reasoning_tail"] + reasoning_delta)[-360:]
        if output_delta:
            st["output_chars"] += len(output_delta)
            st["output_tail"] = (st["output_tail"] + output_delta)[-360:]

        st["elapsed_sec"] = round(max(0.0, time.monotonic() - st["started_at"]), 1)

        event_text = log_event
        if not event_text and phase and phase != prev_phase:
            event_text = message or PHASE_LABELS.get(phase, phase)
        if event_text:
            events: list[dict[str, str]] = st["events"]
            if not events or events[-1]["text"] != event_text:
                events.append({"time": _clock_str(), "text": event_text})
                if len(events) > 25:
                    del events[:-25]

    def finish_run(self, project_id: str, *, ok: bool = True, message: str = "") -> None:
        st = self._state.get(project_id)
        self._tasks.pop(project_id, None)
        if not st:
            return
        if st.get("status") == "cancelled":
            st["active"] = False
            return
        st["active"] = False
        st["status"] = "done" if ok else "error"
        st["phase"] = "done" if ok else "error"
        st["phase_label"] = PHASE_LABELS[st["phase"]]
        st["elapsed_sec"] = round(max(0.0, time.monotonic() - st["started_at"]), 1)
        final_msg = message or (f"已完成（耗时 {st['elapsed_sec']}s）" if ok else "执行失败")
        st["message"] = final_msg
        st["events"].append({"time": _clock_str(), "text": final_msg})
        if len(st["events"]) > 25:
            del st["events"][:-25]

    def cancel_run(self, project_id: str) -> dict[str, Any]:
        task = self._tasks.pop(project_id, None)
        if task is not None and not task.done():
            task.cancel()
        st = self._state.get(project_id)
        if st:
            st["active"] = False
            st["status"] = "cancelled"
            st["phase"] = "cancelled"
            st["phase_label"] = PHASE_LABELS["cancelled"]
            st["elapsed_sec"] = round(max(0.0, time.monotonic() - st["started_at"]), 1)
            st["message"] = "已由用户手动中止当前生成任务"
            st["events"].append({"time": _clock_str(), "text": st["message"]})
            if len(st["events"]) > 25:
                del st["events"][:-25]
        return self.get_snapshot(project_id)

    def get_snapshot(self, project_id: str) -> dict[str, Any]:
        st = self._state.get(project_id)
        if not st:
            return {
                "active": False,
                "run_id": "",
                "task_name": "",
                "task_label": "",
                "role_label": "",
                "provider_id": "",
                "model": "",
                "status": "idle",
                "phase": "idle",
                "phase_label": PHASE_LABELS["idle"],
                "message": "",
                "elapsed_sec": 0.0,
                "reasoning_chars": 0,
                "output_chars": 0,
                "reasoning_tail": "",
                "output_tail": "",
                "events": [],
            }
        elapsed = (
            round(max(0.0, time.monotonic() - st["started_at"]), 1)
            if st.get("active")
            else st.get("elapsed_sec", 0.0)
        )
        return {
            "active": bool(st["active"]),
            "run_id": st["run_id"],
            "task_name": st["task_name"],
            "task_label": st["task_label"],
            "role_label": st["role_label"],
            "provider_id": st["provider_id"],
            "model": st["model"],
            "status": st["status"],
            "phase": st["phase"],
            "phase_label": st["phase_label"],
            "message": st["message"],
            "elapsed_sec": elapsed,
            "reasoning_chars": int(st["reasoning_chars"]),
            "output_chars": int(st["output_chars"]),
            "reasoning_tail": st["reasoning_tail"],
            "output_tail": st["output_tail"],
            "events": list(st["events"]),
        }


activity_tracker = ActivityTracker()
