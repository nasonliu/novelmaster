import { useState } from 'react';
import { Sparkles, GitMerge, Check, Loader2, RefreshCw } from 'lucide-react';
import { api } from '../../lib/api';
import type { OutputMode, PresetsResponse, ProjectState } from '../../types/studio';

interface Step1Props {
  project: ProjectState;
  presets: PresetsResponse;
  onUpdateProject: (p: ProjectState) => void;
  onGoStep: (step: number) => void;
  onNotify: (msg: string, tone?: 'ok' | 'err') => void;
}

const MODE_OPTIONS: { id: OutputMode; label: string; desc: string }[] = [
  { id: 'novel', label: '小说正文', desc: '聚焦视角、冰山细节与文体打磨' },
  { id: 'screenplay', label: '标准剧本', desc: '镜前动作 △ 与规范台词' },
  { id: 'comic_drama', label: 'AI 漫剧全案', desc: '概念图、三视图、分镜图与图生视频提示词' },
];

export function Step1Brainstorm({ project, presets, onUpdateProject, onGoStep, onNotify }: Step1Props) {
  const [seedIdea, setSeedIdea] = useState(project.seed_idea || '');
  const [loading, setLoading] = useState(false);
  const [fusing, setFusing] = useState(false);
  const [fuseIds, setFuseIds] = useState<string[]>([]);
  const [fuseNote, setFuseNote] = useState('');

  const toggleMode = async (mode: OutputMode) => {
    const exists = project.output_modes.includes(mode);
    const next = exists
      ? project.output_modes.filter((m) => m !== mode)
      : [...project.output_modes, mode];
    if (next.length === 0) return;
    const updated = await api.patchProject(project.id, { output_modes: next });
    onUpdateProject(updated);
  };

  const selectSchool = async (schoolId: string) => {
    const updated = await api.patchProject(project.id, { literary_school_id: schoolId });
    onUpdateProject(updated);
  };

  const selectStyle = async (styleId: string) => {
    const updated = await api.patchProject(project.id, { visual_style_id: styleId });
    onUpdateProject(updated);
  };

  const selectBookScale = async (scaleId: string) => {
    const meta = presets.book_scales.find((b) => b.id === scaleId);
    if (!meta) return;
    const updated = await api.patchProject(project.id, {
      book_length: {
        scale_preset: meta.id,
        target_total_words: meta.target_total_words,
        planned_chapters: meta.planned_chapters,
        batch_chapters: meta.batch_chapters,
        chapter_word_target: meta.chapter_word_target,
      },
    });
    onUpdateProject(updated);
  };

  const selectChapterWords = async (words: number) => {
    const cur = project.book_length || {
      scale_preset: 'novel_standard' as const,
      target_total_words: 180000,
      planned_chapters: 60,
      batch_chapters: 6,
      chapter_word_target: 3000,
    };
    const updated = await api.patchProject(project.id, {
      book_length: {
        ...cur,
        chapter_word_target: words,
        target_total_words: cur.planned_chapters * words,
      },
    });
    onUpdateProject(updated);
  };

  const runBrainstorm = async (overrideSeed?: string) => {
    const finalSeed = (overrideSeed ?? seedIdea).trim();
    if (overrideSeed) setSeedIdea(overrideSeed);
    setLoading(true);
    setFuseIds([]);
    try {
      const res = await api.step1Brainstorm(project.id, {
        seed_idea: finalSeed,
        output_modes: project.output_modes,
        literary_school_id: project.literary_school_id,
        visual_style_id: project.visual_style_lock.id,
      });
      onUpdateProject(res.project);
      onNotify(res.used_demo ? '已生成 4 张高概念提案卡（示例引擎）' : '已生成 4 张高概念提案卡');
    } catch (e) {
      onNotify((e as Error).message, 'err');
    } finally {
      setLoading(false);
    }
  };

  const handleSelectOption = async (optId: string) => {
    try {
      const res = await api.step1Select(project.id, optId);
      onUpdateProject(res.project);
      onNotify('已选定企划方向，进入双轨叙事结构设计');
      onGoStep(2);
    } catch (e) {
      onNotify((e as Error).message, 'err');
    }
  };

  const toggleFuseId = (optId: string) => {
    setFuseIds((prev) => {
      if (prev.includes(optId)) return prev.filter((x) => x !== optId);
      if (prev.length >= 2) return [prev[1], optId];
      return [...prev, optId];
    });
  };

  const handleFuse = async () => {
    if (fuseIds.length !== 2) return;
    setFusing(true);
    try {
      const res = await api.step1Fuse(project.id, {
        option_a_id: fuseIds[0],
        option_b_id: fuseIds[1],
        user_note: fuseNote,
      });
      onUpdateProject(res.project);
      setFuseIds([]);
      setFuseNote('');
      onNotify('已融合两张提案卡并设为当前主方案');
    } catch (e) {
      onNotify((e as Error).message, 'err');
    } finally {
      setFusing(false);
    }
  };

  return (
    <div className="max-w-5xl mx-auto p-6 space-y-6">
      <div>
        <h1 className="font-literary text-2xl font-bold text-[var(--ink-primary)]">
          从灵感火种到文学流派定调
        </h1>
        <p className="text-sm text-[var(--ink-muted)] mt-1">
          尽量少打字，多做选择。先选定输出品类、漫剧画风锁与文学理论流派，再点选生成的高概念提案卡。
        </p>
      </div>

      {/* Output modes & Visual Style */}
      <div className="grid lg:grid-cols-2 gap-4">
        <section className="bg-[var(--bg-surface)] border border-[var(--border-hairline)] rounded-md p-4">
          <h2 className="text-sm font-semibold mb-2.5">目标产出形态（可多选）</h2>
          <div className="space-y-2">
            {MODE_OPTIONS.map((m) => {
              const active = project.output_modes.includes(m.id);
              return (
                <button
                  key={m.id}
                  type="button"
                  onClick={() => toggleMode(m.id)}
                  className={`w-full text-left px-3 py-2 rounded border transition-colors cursor-pointer flex items-center justify-between gap-2 ${
                    active
                      ? 'selected-stamp border-[var(--accent-primary)]'
                      : 'border-[var(--border-hairline)] hover:bg-[var(--bg-canvas)]'
                  }`}
                >
                  <div>
                    <div className="text-sm font-medium">{m.label}</div>
                    <div className="text-xs text-[var(--ink-muted)]">{m.desc}</div>
                  </div>
                  {active && <Check className="w-4 h-4 text-[var(--accent-primary)] shrink-0" />}
                </button>
              );
            })}
          </div>
        </section>

        <section className="bg-[var(--bg-surface)] border border-[var(--border-hairline)] rounded-md p-4">
          <h2 className="text-sm font-semibold mb-2.5">漫剧全局主画风锁（贯穿概念图与分镜）</h2>
          <div className="grid grid-cols-1 gap-2 max-h-[210px] overflow-y-auto pr-1">
            {presets.visual_styles.map((vs) => {
              const active = project.visual_style_lock.id === vs.id;
              return (
                <button
                  key={vs.id}
                  type="button"
                  onClick={() => selectStyle(vs.id)}
                  className={`w-full text-left px-3 py-2 rounded border transition-colors cursor-pointer ${
                    active
                      ? 'selected-stamp border-[var(--accent-primary)]'
                      : 'border-[var(--border-hairline)] hover:bg-[var(--bg-canvas)]'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-medium">{vs.name}</span>
                    <span className="text-[11px] text-[var(--ink-muted)]">{vs.aspect_ratio}</span>
                  </div>
                  <div className="text-xs text-[var(--ink-muted)] mt-0.5 line-clamp-1">{vs.style_prompt_zh}</div>
                </button>
              );
            })}
          </div>
        </section>
      </div>

      {/* Book Scale & Chapter Length */}
      <section className="bg-[var(--bg-surface)] border border-[var(--border-hairline)] rounded-md p-4 space-y-3">
        <div className="flex items-center justify-between gap-2 flex-wrap">
          <h2 className="text-sm font-semibold">全书体量与单章字数目标</h2>
          <div className="flex items-center gap-1.5 flex-wrap text-xs">
            <span className="text-[var(--ink-muted)]">单章目标：</span>
            {[1500, 2500, 3000, 4000, 5000].map((w) => {
              const cur = project.book_length?.chapter_word_target || 3000;
              return (
                <button
                  key={w}
                  type="button"
                  onClick={() => selectChapterWords(w)}
                  className={`px-2 py-0.5 rounded border cursor-pointer ${
                    cur === w
                      ? 'bg-[var(--accent-primary)] border-[var(--accent-primary)] text-white font-medium'
                      : 'border-[var(--border-hairline)] bg-[var(--bg-canvas)] hover:bg-[var(--bg-subtle)]'
                  }`}
                >
                  {w} 字
                </button>
              );
            })}
          </div>
        </div>
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-2.5">
          {presets.book_scales.map((bs) => {
            const active = (project.book_length?.scale_preset || 'novel_standard') === bs.id;
            return (
              <button
                key={bs.id}
                type="button"
                onClick={() => selectBookScale(bs.id)}
                className={`text-left p-3 rounded border cursor-pointer ${
                  active
                    ? 'selected-stamp border-[var(--accent-primary)]'
                    : 'border-[var(--border-hairline)] hover:bg-[var(--bg-canvas)]'
                }`}
              >
                <div className="text-xs font-semibold">{bs.name}</div>
                <div className="text-[11px] text-[var(--ink-muted)] mt-1 leading-relaxed">{bs.desc}</div>
              </button>
            );
          })}
        </div>
      </section>

      {/* Literary School */}
      <section className="bg-[var(--bg-surface)] border border-[var(--border-hairline)] rounded-md p-4">
        <h2 className="text-sm font-semibold mb-2.5">选择文学理论引擎（决定 Agent 编剧规则）</h2>
        <div className="grid md:grid-cols-3 lg:grid-cols-5 gap-2.5">
          {presets.literary_schools.map((sc) => {
            const active = project.literary_school_id === sc.id;
            return (
              <button
                key={sc.id}
                type="button"
                onClick={() => selectSchool(sc.id)}
                className={`text-left p-3 rounded border transition-colors cursor-pointer flex flex-col gap-1.5 ${
                  active
                    ? 'selected-stamp border-[var(--accent-primary)]'
                    : 'border-[var(--border-hairline)] hover:bg-[var(--bg-canvas)]'
                }`}
              >
                <div className="text-sm font-semibold leading-snug">{sc.name}</div>
                <div className="text-[11px] text-[var(--accent-primary)]">{sc.theorists}</div>
                <p className="text-xs text-[var(--ink-muted)] leading-relaxed line-clamp-3">{sc.summary}</p>
              </button>
            );
          })}
        </div>
      </section>

      {/* Seed input + clickable starter inspirations */}
      <section className="bg-[var(--bg-surface)] border border-[var(--border-hairline)] rounded-md p-4 space-y-3">
        <div className="flex items-center justify-between gap-2 flex-wrap">
          <h2 className="text-sm font-semibold">输入一句话灵感（或直接点选范例开局）</h2>
          <div className="flex flex-wrap gap-1.5">
            {presets.starter_inspirations.map((ins) => (
              <button
                key={ins.label}
                type="button"
                onClick={() => runBrainstorm(ins.seed)}
                className="text-xs px-2.5 py-1 rounded border border-[var(--border-hairline)] bg-[var(--bg-canvas)] hover:bg-[var(--accent-primary-soft)] hover:border-[var(--accent-primary)] cursor-pointer transition-colors"
              >
                {ins.label}
              </button>
            ))}
          </div>
        </div>

        <div className="flex gap-2.5 flex-col sm:flex-row">
          <input
            type="text"
            value={seedIdea}
            onChange={(e) => setSeedIdea(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && runBrainstorm()}
            placeholder="例如：一名能听出青瓷暗裂的落第账房，在封河前夜奉命查办沉没的漕粮银船..."
            className="flex-1 px-3 py-2 rounded border border-[var(--border-hairline)] text-sm bg-[var(--bg-canvas)]"
          />
          <button
            type="button"
            disabled={loading}
            onClick={() => runBrainstorm()}
            className="inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded bg-[var(--accent-primary)] hover:bg-[var(--accent-primary-hover)] text-white text-sm font-medium cursor-pointer shrink-0 disabled:opacity-60"
          >
            {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : project.logline_options.length ? <RefreshCw className="w-4 h-4" /> : <Sparkles className="w-4 h-4" />}
            {project.logline_options.length ? '换一批灵感' : '生成 4 张提案卡'}
          </button>
        </div>
      </section>

      {/* Option cards */}
      {project.logline_options.length > 0 && (
        <section className="space-y-3">
          <div className="flex items-center justify-between gap-3 flex-wrap">
            <h2 className="text-sm font-semibold">高概念提案卡（可勾选两张融合，或直接拍板进入第 2 步）</h2>
            {fuseIds.length === 2 && (
              <div className="flex items-center gap-2 flex-wrap">
                <input
                  value={fuseNote}
                  onChange={(e) => setFuseNote(e.target.value)}
                  placeholder="可选融合备注"
                  className="text-xs px-2.5 py-1.5 rounded border border-[var(--border-hairline)] bg-[var(--bg-surface)] w-44"
                />
                <button
                  type="button"
                  disabled={fusing}
                  onClick={handleFuse}
                  className="inline-flex items-center gap-1.5 text-xs px-3 py-1.5 rounded bg-[var(--accent-signal)] text-white font-medium cursor-pointer disabled:opacity-60"
                >
                  {fusing ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <GitMerge className="w-3.5 h-3.5" />}
                  融合所选两张卡片
                </button>
              </div>
            )}
          </div>

          <div className="grid md:grid-cols-2 gap-4">
            {project.logline_options.map((opt) => {
              const isSelected = project.selected_logline?.id === opt.id;
              const isQueuedForFuse = fuseIds.includes(opt.id);
              return (
                <article
                  key={opt.id}
                  className={`bg-[var(--bg-surface)] border rounded-md p-4 flex flex-col gap-2.5 transition-colors ${
                    isSelected
                      ? 'selected-stamp border-[var(--accent-primary)]'
                      : isQueuedForFuse
                        ? 'border-[var(--accent-signal)]'
                        : 'border-[var(--border-hairline)]'
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <h3 className="font-literary text-lg font-bold text-[var(--ink-primary)]">{opt.title}</h3>
                    <button
                      type="button"
                      onClick={() => toggleFuseId(opt.id)}
                      className={`text-[11px] px-2 py-0.5 rounded border cursor-pointer shrink-0 ${
                        isQueuedForFuse
                          ? 'bg-[var(--accent-signal-soft)] border-[var(--accent-signal)] text-[var(--accent-signal)] font-medium'
                          : 'border-[var(--border-hairline)] text-[var(--ink-muted)] hover:bg-[var(--bg-subtle)]'
                      }`}
                    >
                      {isQueuedForFuse ? '已加入融合' : '加入融合'}
                    </button>
                  </div>

                  <p className="text-sm leading-relaxed text-[var(--ink-primary)]">{opt.logline}</p>

                  <div className="text-xs space-y-1 text-[var(--ink-muted)] border-t border-[var(--border-hairline)] pt-2">
                    <div><strong className="text-[var(--ink-primary)]">核心冲突：</strong>{opt.core_conflict}</div>
                    <div><strong className="text-[var(--ink-primary)]">两难危机：</strong>{opt.moral_dilemma}</div>
                    <div><strong className="text-[var(--ink-primary)]">漫剧视觉卖点：</strong>{opt.visual_selling_point}</div>
                  </div>

                  <div className="flex items-center justify-between gap-2 mt-auto pt-2 flex-wrap">
                    <div className="flex gap-1.5 flex-wrap">
                      {opt.genre_tags.map((t) => (
                        <span key={t} className="text-[11px] px-2 py-0.5 rounded bg-[var(--bg-subtle)] text-[var(--ink-muted)]">
                          {t}
                        </span>
                      ))}
                    </div>
                    <button
                      type="button"
                      onClick={() => handleSelectOption(opt.id)}
                      className="text-xs px-3 py-1.5 rounded bg-[var(--accent-primary)] hover:bg-[var(--accent-primary-hover)] text-white font-medium cursor-pointer"
                    >
                      {isSelected ? '进入叙事结构' : '选定此方案'}
                    </button>
                  </div>
                </article>
              );
            })}
          </div>
        </section>
      )}
    </div>
  );
}
