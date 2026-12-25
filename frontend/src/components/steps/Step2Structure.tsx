import { useState } from 'react';
import { ArrowUp, ArrowDown, Loader2, GitBranch } from 'lucide-react';
import { api } from '../../lib/api';
import type { NarrativeConfig, PresetsResponse, ProjectState } from '../../types/studio';

interface Step2Props {
  project: ProjectState;
  presets: PresetsResponse;
  onUpdateProject: (p: ProjectState) => void;
  onGoStep: (step: number) => void;
  onNotify: (msg: string, tone?: 'ok' | 'err') => void;
}

const DURATION_LABELS: Record<string, string> = {
  summary: '概要压缩',
  scene: '等速场景',
  pause: '慢镜头定格',
  ellipsis: '省略留白',
};

export function Step2Structure({ project, presets, onUpdateProject, onGoStep, onNotify }: Step2Props) {
  const [config, setConfig] = useState<NarrativeConfig>(project.narrative_config);
  const [loading, setLoading] = useState(false);

  const toggleTimeline = (modeId: string) => {
    setConfig((prev) => {
      const has = prev.timeline_modes.includes(modeId);
      const next = has ? prev.timeline_modes.filter((m) => m !== modeId) : [...prev.timeline_modes, modeId];
      return { ...prev, timeline_modes: next.length ? next : [modeId] };
    });
  };

  const handleGenerate = async () => {
    setLoading(true);
    try {
      const res = await api.step2Generate(project.id, config);
      onUpdateProject(res.project);
      onNotify('双轨叙事时间轴已生成');
    } catch (e) {
      onNotify((e as Error).message, 'err');
    } finally {
      setLoading(false);
    }
  };

  const moveUnit = async (index: number, delta: -1 | 1) => {
    const units = [...project.discourse_units].sort((a, b) => a.discourse_order - b.discourse_order);
    const target = index + delta;
    if (target < 0 || target >= units.length) return;
    [units[index], units[target]] = [units[target], units[index]];
    try {
      const res = await api.step2Reorder(
        project.id,
        units.map((u) => u.id),
      );
      onUpdateProject(res.project);
    } catch (e) {
      onNotify((e as Error).message, 'err');
    }
  };

  const fabMap = new Map(project.fabula_events.map((f) => [f.id, f]));
  const sortedDiscourse = [...project.discourse_units].sort((a, b) => a.discourse_order - b.discourse_order);
  const sortedFabula = [...project.fabula_events].sort((a, b) => a.chrono_order - b.chrono_order);

  return (
    <div className="max-w-6xl mx-auto p-6 space-y-6">
      <div className="flex items-start justify-between gap-4 flex-wrap">
        <div>
          <h1 className="font-literary text-2xl font-bold">双轨叙事结构设计（故事层 Fabula × 话语层 Syuzhet）</h1>
          <p className="text-sm text-[var(--ink-muted)] mt-1">
            选择视角、双线/倒叙/插叙组合与骨架。你可以自由调整顶轨读者阅读顺序，而底轨真实编年史绝不失真。
          </p>
        </div>
        <button
          type="button"
          onClick={() => onGoStep(3)}
          className="text-xs px-3.5 py-2 rounded border border-[var(--accent-primary)] text-[var(--accent-primary)] hover:bg-[var(--accent-primary-soft)] font-medium cursor-pointer"
        >
          进入世界与考据
        </button>
      </div>

      {/* Narrative Config Pickers */}
      <div className="grid lg:grid-cols-3 gap-4">
        <section className="bg-[var(--bg-surface)] border border-[var(--border-hairline)] rounded-md p-4">
          <h2 className="text-sm font-semibold mb-2.5">视角模式（Focalization）</h2>
          <div className="space-y-2">
            {presets.narrative_options.pov_modes.map((m) => {
              const active = config.pov_mode === m.id;
              return (
                <button
                  key={m.id}
                  type="button"
                  onClick={() => setConfig({ ...config, pov_mode: m.id as NarrativeConfig['pov_mode'] })}
                  className={`w-full text-left p-2.5 rounded border cursor-pointer ${
                    active ? 'selected-stamp border-[var(--accent-primary)]' : 'border-[var(--border-hairline)] hover:bg-[var(--bg-canvas)]'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold">{m.name}</span>
                    {m.theory && <span className="text-[10px] text-[var(--accent-primary)]">{m.theory}</span>}
                  </div>
                  <p className="text-[11px] text-[var(--ink-muted)] mt-1 leading-relaxed">{m.desc}</p>
                </button>
              );
            })}
          </div>
        </section>

        <section className="bg-[var(--bg-surface)] border border-[var(--border-hairline)] rounded-md p-4">
          <h2 className="text-sm font-semibold mb-2.5">时间线与剪辑技法（可多选组合）</h2>
          <div className="grid grid-cols-1 gap-2">
            {presets.narrative_options.timeline_modes.map((m) => {
              const active = config.timeline_modes.includes(m.id);
              return (
                <button
                  key={m.id}
                  type="button"
                  onClick={() => toggleTimeline(m.id)}
                  className={`w-full text-left px-3 py-2 rounded border cursor-pointer ${
                    active ? 'selected-stamp border-[var(--accent-primary)]' : 'border-[var(--border-hairline)] hover:bg-[var(--bg-canvas)]'
                  }`}
                >
                  <div className="text-xs font-semibold">{m.name}</div>
                  <div className="text-[11px] text-[var(--ink-muted)] mt-0.5">{m.desc}</div>
                </button>
              );
            })}
          </div>
        </section>

        <section className="bg-[var(--bg-surface)] border border-[var(--border-hairline)] rounded-md p-4 flex flex-col justify-between gap-4">
          <div>
            <h2 className="text-sm font-semibold mb-2.5">故事骨架（Macro Skeleton）</h2>
            <div className="space-y-2">
              {presets.narrative_options.structure_skeletons.map((m) => {
                const active = config.structure_skeleton === m.id;
                return (
                  <button
                    key={m.id}
                    type="button"
                    onClick={() =>
                      setConfig({
                        ...config,
                        structure_skeleton: m.id as NarrativeConfig['structure_skeleton'],
                      })
                    }
                    className={`w-full text-left p-2.5 rounded border cursor-pointer ${
                      active ? 'selected-stamp border-[var(--accent-primary)]' : 'border-[var(--border-hairline)] hover:bg-[var(--bg-canvas)]'
                    }`}
                  >
                    <div className="text-xs font-semibold">{m.name}</div>
                    <div className="text-[11px] text-[var(--ink-muted)] mt-0.5 leading-relaxed">{m.desc}</div>
                  </button>
                );
              })}
            </div>
          </div>

          <button
            type="button"
            disabled={loading}
            onClick={handleGenerate}
            className="w-full inline-flex items-center justify-center gap-1.5 py-2.5 rounded bg-[var(--accent-primary)] hover:bg-[var(--accent-primary-hover)] text-white text-sm font-medium cursor-pointer disabled:opacity-60"
          >
            {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <GitBranch className="w-4 h-4" />}
            生成双轨叙事时间轴
          </button>
        </section>
      </div>

      {/* Dual Track Visualization */}
      {sortedDiscourse.length > 0 && (
        <div className="space-y-4">
          <section className="bg-[var(--bg-surface)] border border-[var(--border-hairline)] rounded-md p-4">
            <div className="mb-3">
              <h3 className="text-sm font-semibold">顶轨：话语层（Syuzhet · 读者/观众看到的实际顺序）</h3>
              <p className="text-xs text-[var(--ink-muted)] mt-0.5">
                可用上下箭头随时重排倒叙/插叙/双线交错顺序，底轨真实时间顺序不会被破坏。
              </p>
            </div>
            <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-3">
              {sortedDiscourse.map((du, idx) => {
                const ev = fabMap.get(du.fabula_event_id);
                const isNonlinear = ev && ev.chrono_order !== du.discourse_order;
                return (
                  <div
                    key={du.id}
                    className={`border rounded-md p-3 bg-[var(--bg-canvas)] ${
                      isNonlinear ? 'border-l-4 border-l-[var(--accent-signal)] border-[var(--border-hairline)]' : 'border-[var(--border-hairline)]'
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <span className="text-xs font-semibold text-[var(--ink-primary)]">{du.label}</span>
                      <div className="flex items-center gap-0.5 shrink-0">
                        <button
                          type="button"
                          onClick={() => moveUnit(idx, -1)}
                          disabled={idx === 0}
                          className="p-1 rounded hover:bg-[var(--bg-subtle)] disabled:opacity-30 cursor-pointer"
                          title="上移"
                        >
                          <ArrowUp className="w-3.5 h-3.5" />
                        </button>
                        <button
                          type="button"
                          onClick={() => moveUnit(idx, 1)}
                          disabled={idx === sortedDiscourse.length - 1}
                          className="p-1 rounded hover:bg-[var(--bg-subtle)] disabled:opacity-30 cursor-pointer"
                          title="下移"
                        >
                          <ArrowDown className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </div>
                    <div className="flex flex-wrap gap-1.5 mt-2">
                      <span
                        className={`text-[10px] px-1.5 py-0.5 rounded font-medium ${
                          isNonlinear
                            ? 'bg-[var(--accent-signal-soft)] text-[var(--accent-signal)]'
                            : 'bg-[var(--accent-primary-soft)] text-[var(--accent-primary)]'
                        }`}
                      >
                        {du.narrative_device}
                      </span>
                      <span className="text-[10px] px-1.5 py-0.5 rounded bg-[var(--bg-subtle)] text-[var(--ink-muted)]">
                        视角：{du.pov_character_name}
                      </span>
                      <span className="text-[10px] px-1.5 py-0.5 rounded bg-[var(--bg-subtle)] text-[var(--ink-muted)]">
                        {DURATION_LABELS[du.duration_mode] || du.duration_mode}
                      </span>
                    </div>
                    {ev && (
                      <div className="text-[11px] text-[var(--ink-muted)] mt-2">
                        映射真实事件 #{ev.chrono_order}（{ev.time_label} · {ev.strand}）
                      </div>
                    )}
                    <p className="text-xs text-[var(--ink-muted)] mt-1 leading-relaxed">{du.rationale}</p>
                  </div>
                );
              })}
            </div>
          </section>

          <section className="bg-[var(--bg-surface)] border border-[var(--border-hairline)] rounded-md p-4">
            <h3 className="text-sm font-semibold mb-2.5">底轨：故事层（Fabula · 真实因果编年史，防止时间线穿帮）</h3>
            <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-3">
              {sortedFabula.map((ev) => (
                <div key={ev.id} className="border border-[var(--border-hairline)] rounded p-3 bg-[var(--bg-canvas)]">
                  <div className="flex items-center justify-between gap-2 text-[11px] text-[var(--ink-muted)]">
                    <span>#{ev.chrono_order} · {ev.time_label}</span>
                    <span className="px-1.5 py-0.5 rounded bg-[var(--accent-verified-soft)] text-[var(--accent-verified)] font-medium">
                      {ev.strand}
                    </span>
                  </div>
                  <div className="text-xs font-semibold mt-1">{ev.title}</div>
                  <p className="text-[11px] text-[var(--ink-muted)] mt-1 leading-relaxed">{ev.summary}</p>
                </div>
              ))}
            </div>
          </section>
        </div>
      )}
    </div>
  );
}
