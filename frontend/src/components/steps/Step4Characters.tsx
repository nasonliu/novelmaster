import { useState } from 'react';
import { Users, Loader2, SlidersHorizontal } from 'lucide-react';
import { api } from '../../lib/api';
import type { CharacterProfile, ProjectState, TraitSliders } from '../../types/studio';
import { PromptCopyCard } from '../PromptCopyCard';

interface Step4Props {
  project: ProjectState;
  onUpdateProject: (p: ProjectState) => void;
  onGoStep: (step: number) => void;
  onNotify: (msg: string, tone?: 'ok' | 'err') => void;
}

const SLIDER_META: { key: keyof TraitSliders; left: string; right: string }[] = [
  { key: 'restraint', left: '外放张扬', right: '极度隐忍' },
  { key: 'candor', left: '潜台词/含蓄', right: '一针见血/直白' },
  { key: 'empathy', left: '冷峻计代价', right: '重情共情' },
  { key: 'impulsiveness', left: '谋定后动', right: '敢掀桌赌命' },
];

export function Step4Characters({ project, onUpdateProject, onGoStep, onNotify }: Step4Props) {
  const [loading, setLoading] = useState(false);
  const [tuningId, setTuningId] = useState<string | null>(null);
  const [draftSliders, setDraftSliders] = useState<Record<string, TraitSliders>>({});

  const handleGenerate = async () => {
    setLoading(true);
    try {
      const res = await api.step4Generate(project.id);
      onUpdateProject(res.project);
      setDraftSliders({});
      onNotify('已生成核心角色档案、弧光设定与概念图/三视图提示词');
    } catch (e) {
      onNotify((e as Error).message, 'err');
    } finally {
      setLoading(false);
    }
  };

  const getSliders = (c: CharacterProfile) => draftSliders[c.id] || c.trait_sliders;

  const setSlider = (charId: string, base: TraitSliders, key: keyof TraitSliders, value: number) => {
    setDraftSliders((prev) => ({
      ...prev,
      [charId]: { ...(prev[charId] || base), [key]: value },
    }));
  };

  const handleTune = async (c: CharacterProfile) => {
    setTuningId(c.id);
    try {
      const res = await api.step4TuneCharacter(project.id, c.id, getSliders(c));
      onUpdateProject(res.project);
      onNotify(`已按性格滑块微调「${c.name}」的语言指纹`);
    } catch (e) {
      onNotify((e as Error).message, 'err');
    } finally {
      setTuningId(null);
    }
  };

  return (
    <div className="max-w-6xl mx-auto p-6 space-y-5">
      <div className="flex items-start justify-between gap-4 flex-wrap">
        <div>
          <h1 className="font-literary text-2xl font-bold">人物弧光、性格滑块与定妆概念图提示词</h1>
          <p className="text-sm text-[var(--ink-muted)] mt-1">
            左侧设计创伤、谎言、欲望与语言指纹（供盲盒剧场独立驱动）；右侧锁定外貌与三视图提示词（确保漫剧全集不走形）。
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            disabled={loading}
            onClick={handleGenerate}
            className="inline-flex items-center gap-1.5 text-xs px-4 py-2 rounded bg-[var(--accent-primary)] hover:bg-[var(--accent-primary-hover)] text-white font-medium cursor-pointer disabled:opacity-60"
          >
            {loading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Users className="w-3.5 h-3.5" />}
            生成核心角色阵容
          </button>
          <button
            type="button"
            onClick={() => onGoStep(5)}
            className="text-xs px-3.5 py-2 rounded border border-[var(--accent-primary)] text-[var(--accent-primary)] hover:bg-[var(--accent-primary-soft)] font-medium cursor-pointer"
          >
            进入节拍与账本
          </button>
        </div>
      </div>

      {project.characters.length === 0 && (
        <div className="bg-[var(--bg-surface)] border border-[var(--border-hairline)] rounded-md p-8 text-center text-sm text-[var(--ink-muted)]">
          点击「生成核心角色阵容」，系统将构建对手关系网络、独立认知目标以及完整的人物概念图与三视图提示词。
        </div>
      )}

      <div className="space-y-5">
        {project.characters.map((c) => {
          const sliders = getSliders(c);
          return (
            <article key={c.id} className="bg-[var(--bg-surface)] border border-[var(--border-hairline)] rounded-md overflow-hidden">
              <div className="px-5 py-3.5 bg-[var(--bg-subtle)] border-b border-[var(--border-hairline)] flex items-center justify-between gap-2 flex-wrap">
                <div className="flex items-baseline gap-2.5 flex-wrap">
                  <h2 className="font-literary text-xl font-bold">{c.name}</h2>
                  <span className="text-xs text-[var(--accent-primary)] font-medium">{c.archetype}</span>
                </div>
                <div className="flex items-center gap-2 text-xs">
                  <span className="px-2 py-0.5 rounded bg-[var(--bg-surface)] border border-[var(--border-hairline)] text-[var(--ink-muted)]">
                    {c.role_tier === 'round_lead' ? '核心圆形人物' : '重要配角'}
                  </span>
                  <span className="px-2 py-0.5 rounded bg-[var(--accent-verified-soft)] text-[var(--accent-verified)]">
                    主色：{c.signature_palette}
                  </span>
                </div>
              </div>

              <div className="p-5 grid lg:grid-cols-2 gap-6">
                {/* Literary core */}
                <div className="space-y-3.5 text-xs">
                  <p className="text-sm leading-relaxed text-[var(--ink-primary)]">{c.background}</p>

                  <div className="grid sm:grid-cols-2 gap-2.5">
                    <div className="p-2.5 rounded bg-[var(--bg-canvas)] border border-[var(--border-hairline)]">
                      <div className="text-[var(--ink-muted)]">创伤（Ghost）</div>
                      <div className="mt-0.5 leading-relaxed">{c.ghost_wound}</div>
                    </div>
                    <div className="p-2.5 rounded bg-[var(--bg-canvas)] border border-[var(--border-hairline)]">
                      <div className="text-[var(--ink-muted)]">核心谎言（Lie）</div>
                      <div className="mt-0.5 leading-relaxed">{c.core_lie}</div>
                    </div>
                    <div className="p-2.5 rounded bg-[var(--bg-canvas)] border border-[var(--border-hairline)]">
                      <div className="text-[var(--ink-muted)]">外在欲望（Want）</div>
                      <div className="mt-0.5 leading-relaxed">{c.want}</div>
                    </div>
                    <div className="p-2.5 rounded bg-[var(--bg-canvas)] border border-[var(--border-hairline)]">
                      <div className="text-[var(--ink-muted)]">内在需求（Need）</div>
                      <div className="mt-0.5 leading-relaxed">{c.need}</div>
                    </div>
                  </div>

                  <div className="p-2.5 rounded border-l-3 border-[var(--accent-primary)] bg-[var(--accent-primary-soft)]">
                    <div className="font-semibold text-[var(--accent-primary)]">语言指纹（Idiolect）</div>
                    <div className="mt-0.5 text-[var(--ink-primary)] leading-relaxed">{c.idiolect}</div>
                  </div>

                  <div className="p-3 rounded bg-[var(--bg-canvas)] border border-[var(--border-hairline)] space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold flex items-center gap-1.5">
                        <SlidersHorizontal className="w-3.5 h-3.5" /> 性格调音台
                      </span>
                      <button
                        type="button"
                        disabled={tuningId === c.id}
                        onClick={() => handleTune(c)}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded border border-[var(--accent-primary)] text-[var(--accent-primary)] hover:bg-[var(--accent-primary-soft)] cursor-pointer disabled:opacity-60"
                      >
                        {tuningId === c.id && <Loader2 className="w-3 h-3 animate-spin" />}
                        按滑块微调语言指纹
                      </button>
                    </div>
                    <div className="grid sm:grid-cols-2 gap-x-4 gap-y-2">
                      {SLIDER_META.map((sm) => (
                        <div key={sm.key}>
                          <div className="flex justify-between text-[10px] text-[var(--ink-muted)]">
                            <span>{sm.left}</span>
                            <span>{sliders[sm.key]}</span>
                            <span>{sm.right}</span>
                          </div>
                          <input
                            type="range"
                            min={0}
                            max={100}
                            value={sliders[sm.key]}
                            onChange={(e) => setSlider(c.id, c.trait_sliders, sm.key, Number(e.target.value))}
                            className="w-full"
                          />
                        </div>
                      ))}
                    </div>
                  </div>

                  {c.relationships.length > 0 && (
                    <div className="space-y-1.5">
                      <div className="font-semibold">关系张力网</div>
                      {c.relationships.map((rel, idx) => (
                        <div key={idx} className="text-[11px] text-[var(--ink-muted)]">
                          <strong className="text-[var(--ink-primary)]">→ {rel.target_name}</strong>（{rel.attitude}）：{rel.tension_source}
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                {/* Visual Concept & Turnaround Sheet Prompts */}
                <div className="space-y-3">
                  <div className="text-xs p-3 rounded bg-[var(--bg-canvas)] border border-[var(--border-hairline)] space-y-1.5">
                    <div><strong>外貌设定：</strong>{c.appearance_description}</div>
                    <div><strong>服饰与随身道具：</strong>{c.costume_and_props}</div>
                  </div>

                  <PromptCopyCard
                    title={`${c.name} · 人物定妆概念图提示词`}
                    promptZh={c.concept_prompt_zh}
                    promptEn={c.concept_prompt_en}
                    negativePrompt={c.negative_prompt}
                    anchors={[c.visual_anchor_en]}
                    aspectBadge="立绘/半身"
                  />

                  <PromptCopyCard
                    title={`${c.name} · 三视图与表情差分设定表`}
                    subtitle="直接用于 AI 绘图生成全集角色一致性参考板"
                    promptZh={c.turnaround_sheet_prompt_zh}
                    promptEn={c.turnaround_sheet_prompt_en}
                    negativePrompt={c.negative_prompt}
                    aspectBadge="Turnaround Sheet"
                  />
                </div>
              </div>
            </article>
          );
        })}
      </div>
    </div>
  );
}
