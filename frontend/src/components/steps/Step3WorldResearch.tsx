import { useEffect, useState } from 'react';
import { BookMarked, Upload, Search, Loader2, Check, ImageIcon, Globe2 } from 'lucide-react';
import { api } from '../../lib/api';
import type { ProjectState, ResearchFileMeta } from '../../types/studio';
import { PromptCopyCard } from '../PromptCopyCard';

interface Step3Props {
  project: ProjectState;
  onUpdateProject: (p: ProjectState) => void;
  onGoStep: (step: number) => void;
  onNotify: (msg: string, tone?: 'ok' | 'err') => void;
}

export function Step3WorldResearch({ project, onUpdateProject, onGoStep, onNotify }: Step3Props) {
  const [subTab, setSubTab] = useState<'dossiers' | 'world' | 'concepts'>('dossiers');
  const [loading, setLoading] = useState(false);
  const [researching, setResearching] = useState(false);
  const [topic, setTopic] = useState('');
  const [files, setFiles] = useState<ResearchFileMeta[]>([]);
  const [uploading, setUploading] = useState(false);

  useEffect(() => {
    api.listResearchFiles(project.id).then(setFiles).catch(() => {});
  }, [project.id]);

  const handleGenerateAll = async () => {
    setLoading(true);
    try {
      const res = await api.step3Generate(project.id);
      onUpdateProject(res.project);
      onNotify('已生成世界法则、考据卷宗以及场景/道具概念图提示词');
    } catch (e) {
      onNotify((e as Error).message, 'err');
    } finally {
      setLoading(false);
    }
  };

  const handleRealismChange = async (val: number) => {
    const updated = await api.patchProject(project.id, { realism_dial: val });
    onUpdateProject(updated);
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    try {
      const res = await api.uploadResearchFile(project.id, file);
      setFiles((prev) => [res.file, ...prev]);
      onNotify(`已导入参考资料《${res.file.filename}》（${res.file.char_count} 字）`);
    } catch (err) {
      onNotify((err as Error).message, 'err');
    } finally {
      setUploading(false);
      e.target.value = '';
    }
  };

  const handleRunCustomResearch = async () => {
    setResearching(true);
    try {
      const res = await api.step3RunResearch(project.id, {
        topic: topic.trim(),
        realism_dial: project.realism_dial,
      });
      onUpdateProject(res.project);
      setTopic('');
      onNotify('考据卷宗已整理并生成三种适度演绎选项');
    } catch (err) {
      onNotify((err as Error).message, 'err');
    } finally {
      setResearching(false);
    }
  };

  const handleLockOption = async (dossierId: string, optionId: string) => {
    try {
      const res = await api.step3SelectDossierOption(project.id, dossierId, optionId);
      onUpdateProject(res.project);
      onNotify('已锁定该考据演绎策略，并同步写入左侧世界观真相账本');
    } catch (err) {
      onNotify((err as Error).message, 'err');
    }
  };

  return (
    <div className="max-w-6xl mx-auto p-6 space-y-5">
      <div className="flex items-start justify-between gap-4 flex-wrap">
        <div>
          <h1 className="font-literary text-2xl font-bold">世界观、考据演绎与场景概念图资产</h1>
          <p className="text-sm text-[var(--ink-muted)] mt-1">
            先收集整理资料与时代红线，再选定适度演绎程度；同时产出场景与道具的中英文概念图提示词。
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            disabled={loading}
            onClick={handleGenerateAll}
            className="inline-flex items-center gap-1.5 text-xs px-4 py-2 rounded bg-[var(--accent-primary)] hover:bg-[var(--accent-primary-hover)] text-white font-medium cursor-pointer disabled:opacity-60"
          >
            {loading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <BookMarked className="w-3.5 h-3.5" />}
            一键构建世界与考据卷宗
          </button>
          <button
            type="button"
            onClick={() => onGoStep(4)}
            className="text-xs px-3.5 py-2 rounded border border-[var(--accent-primary)] text-[var(--accent-primary)] hover:bg-[var(--accent-primary-soft)] font-medium cursor-pointer"
          >
            进入人物与定妆
          </button>
        </div>
      </div>

      {/* Control bar: Realism dial + Upload + Quick topic research */}
      <div className="grid lg:grid-cols-3 gap-4">
        <div className="bg-[var(--bg-surface)] border border-[var(--border-hairline)] rounded-md p-4">
          <div className="flex items-center justify-between text-xs mb-2">
            <span className="font-semibold">考据演绎度滑块</span>
            <span className="font-medium text-[var(--accent-primary)]">
              {project.realism_dial}/5 ·{' '}
              {project.realism_dial <= 2 ? '借壳架空' : project.realism_dial === 3 ? '戏剧写实' : '硬核考据'}
            </span>
          </div>
          <input
            type="range"
            min={1}
            max={5}
            step={1}
            value={project.realism_dial}
            onChange={(e) => handleRealismChange(Number(e.target.value))}
            className="w-full"
          />
          <div className="flex justify-between text-[10px] text-[var(--ink-muted)] mt-1">
            <span>1 纯架空神韵</span>
            <span>3 戏剧写实压缩</span>
            <span>5 严格史实</span>
          </div>
        </div>

        <div className="bg-[var(--bg-surface)] border border-[var(--border-hairline)] rounded-md p-4">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-semibold">导入本地参考资料（TXT / MD / PDF）</span>
            <label className="inline-flex items-center gap-1 text-xs px-2.5 py-1 rounded border border-[var(--border-hairline)] hover:bg-[var(--bg-subtle)] cursor-pointer">
              {uploading ? <Loader2 className="w-3 h-3 animate-spin" /> : <Upload className="w-3 h-3" />}
              上传文件
              <input type="file" accept=".txt,.md,.pdf" onChange={handleFileUpload} className="hidden" />
            </label>
          </div>
          {files.length === 0 ? (
            <p className="text-[11px] text-[var(--ink-muted)]">上传的史料、笔记或行业手册会在考据时自动检索切片引用。</p>
          ) : (
            <div className="space-y-1 max-h-14 overflow-y-auto">
              {files.map((f) => (
                <div key={f.id} className="text-[11px] flex items-center justify-between text-[var(--ink-muted)]">
                  <span className="truncate">{f.filename}</span>
                  <span>{f.char_count} 字</span>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="bg-[var(--bg-surface)] border border-[var(--border-hairline)] rounded-md p-4">
          <div className="text-xs font-semibold mb-2">专项考据补查</div>
          <div className="flex gap-2">
            <input
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleRunCustomResearch()}
              placeholder="如：晚明官银成色、民国电报码"
              className="flex-1 min-w-0 px-2.5 py-1.5 rounded border border-[var(--border-hairline)] text-xs bg-[var(--bg-canvas)]"
            />
            <button
              type="button"
              disabled={researching}
              onClick={handleRunCustomResearch}
              className="inline-flex items-center gap-1 text-xs px-3 py-1.5 rounded border border-[var(--accent-primary)] text-[var(--accent-primary)] hover:bg-[var(--accent-primary-soft)] cursor-pointer shrink-0 disabled:opacity-60"
            >
              {researching ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Search className="w-3.5 h-3.5" />}
              整理考据
            </button>
          </div>
        </div>
      </div>

      {/* Sub-tabs */}
      <div className="flex gap-2 border-b border-[var(--border-hairline)]">
        {[
          { id: 'dossiers' as const, label: `考据卷宗与演绎（${project.research_dossiers.length}）`, icon: BookMarked },
          { id: 'world' as const, label: `世界观法则（${project.world_rules.length}）`, icon: Globe2 },
          { id: 'concepts' as const, label: `场景与道具概念图（${project.scene_assets.length + project.prop_assets.length}）`, icon: ImageIcon },
        ].map((t) => {
          const Icon = t.icon;
          const active = subTab === t.id;
          return (
            <button
              key={t.id}
              type="button"
              onClick={() => setSubTab(t.id)}
              className={`inline-flex items-center gap-1.5 px-4 py-2 text-xs font-medium border-b-2 cursor-pointer transition-colors ${
                active
                  ? 'border-[var(--accent-primary)] text-[var(--accent-primary)]'
                  : 'border-transparent text-[var(--ink-muted)] hover:text-[var(--ink-primary)]'
              }`}
            >
              <Icon className="w-3.5 h-3.5" />
              {t.label}
            </button>
          );
        })}
      </div>

      {subTab === 'dossiers' && (
        <div className="space-y-4">
          {project.research_dossiers.length === 0 && (
            <div className="bg-[var(--bg-surface)] border border-[var(--border-hairline)] rounded-md p-8 text-center text-sm text-[var(--ink-muted)]">
              点击右上角「一键构建世界与考据卷宗」，系统将自动识别细节缺口、整理事实与时代红线并给出演绎方案。
            </div>
          )}
          {project.research_dossiers.map((d) => (
            <article key={d.id} className="bg-[var(--bg-surface)] border border-[var(--border-hairline)] rounded-md p-4 space-y-3">
              <div className="flex items-start justify-between gap-2 flex-wrap">
                <div>
                  <h3 className="text-base font-semibold text-[var(--ink-primary)]">{d.topic}</h3>
                  <p className="text-xs text-[var(--ink-muted)] mt-0.5">{d.gap_question}</p>
                </div>
                <span className="text-[11px] px-2 py-0.5 rounded bg-[var(--bg-subtle)] text-[var(--ink-muted)]">
                  {d.category} / 来源：{d.source_mode}
                </span>
              </div>

              <div className="grid md:grid-cols-2 gap-3 text-xs">
                <div className="p-3 rounded bg-[var(--bg-canvas)] border border-[var(--border-hairline)] space-y-1.5">
                  <div className="font-semibold text-[var(--accent-verified)]">整理后的硬事实</div>
                  {d.verified_facts.map((vf, idx) => (
                    <div key={idx} className="leading-relaxed">
                      <span>{vf.fact}</span>
                      <span className="text-[10px] text-[var(--ink-muted)] ml-1.5">[{vf.source}]</span>
                    </div>
                  ))}
                </div>
                <div className="p-3 rounded bg-[var(--bg-canvas)] border border-[var(--border-hairline)] space-y-2">
                  <div>
                    <div className="font-semibold text-[var(--accent-signal)] mb-1">时代 / 逻辑红线禁忌</div>
                    <div className="flex flex-wrap gap-1.5">
                      {d.anachronism_guards.map((g, idx) => (
                        <span key={idx} className="text-[11px] px-2 py-0.5 rounded bg-[var(--accent-signal-soft)] text-[var(--accent-signal)]">
                          {g}
                        </span>
                      ))}
                    </div>
                  </div>
                  <div>
                    <div className="font-semibold text-[var(--ink-primary)] mb-1">海明威冰山五感切片（呈现 ≤ 15%）</div>
                    <ul className="space-y-1 text-[var(--ink-muted)] list-disc list-inside">
                      {d.iceberg_sensory_slices.map((s, idx) => (
                        <li key={idx}>{s}</li>
                      ))}
                    </ul>
                  </div>
                </div>
              </div>

              <div>
                <div className="text-xs font-semibold mb-2">选择适度演绎策略（点击即锁定写入 Canon 真相库）</div>
                <div className="grid md:grid-cols-3 gap-2.5">
                  {d.transmutation_options.map((opt) => {
                    const selected = d.selected_option_id === opt.id;
                    return (
                      <button
                        key={opt.id}
                        type="button"
                        onClick={() => handleLockOption(d.id, opt.id)}
                        className={`text-left p-3 rounded border cursor-pointer transition-colors ${
                          selected
                            ? 'selected-stamp border-[var(--accent-primary)]'
                            : 'border-[var(--border-hairline)] hover:bg-[var(--bg-canvas)]'
                        }`}
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-xs font-semibold">{opt.label}</span>
                          <span className="text-[10px] text-[var(--ink-muted)]">保真 {opt.realism_level}/5</span>
                        </div>
                        <p className="text-[11px] text-[var(--ink-muted)] mt-1 leading-relaxed">{opt.description}</p>
                        <div className="text-[11px] mt-1.5 font-medium text-[var(--accent-primary)] flex items-center gap-1">
                          {selected && <Check className="w-3 h-3" />}
                          {opt.canonical_result}
                        </div>
                      </button>
                    );
                  })}
                </div>
              </div>
            </article>
          ))}
        </div>
      )}

      {subTab === 'world' && (
        <div className="grid md:grid-cols-2 gap-4">
          {project.world_rules.map((r) => (
            <div key={r.id} className="bg-[var(--bg-surface)] border border-[var(--border-hairline)] rounded-md p-4 space-y-2">
              <div className="flex items-center justify-between gap-2">
                <h3 className="text-sm font-semibold">{r.title}</h3>
                <span className="text-[11px] px-2 py-0.5 rounded bg-[var(--accent-primary-soft)] text-[var(--accent-primary)]">
                  {r.domain}
                </span>
              </div>
              <p className="text-xs leading-relaxed text-[var(--ink-primary)]">{r.rule_statement}</p>
              <div className="text-xs text-[var(--ink-muted)]">
                <strong className="text-[var(--ink-primary)]">社会后果：</strong>{r.social_consequence}
              </div>
              {r.iceberg_hidden_layer && (
                <div className="text-xs text-[var(--accent-verified)]">
                  <strong>冰山水下隐情：</strong>{r.iceberg_hidden_layer}
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {subTab === 'concepts' && (
        <div className="space-y-6">
          <div className="space-y-4">
            <h3 className="text-sm font-semibold">核心场景描述与概念图提示词</h3>
            {project.scene_assets.map((sa) => (
              <div key={sa.id} className="bg-[var(--bg-surface)] border border-[var(--border-hairline)] rounded-md p-4 space-y-3">
                <div className="flex items-start justify-between gap-2 flex-wrap">
                  <div>
                    <h4 className="font-literary text-base font-bold">{sa.name}</h4>
                    <p className="text-xs text-[var(--ink-muted)] mt-0.5">{sa.era_and_location} / 光影氛围：{sa.lighting_mood}</p>
                  </div>
                  <div className="flex gap-1.5 flex-wrap">
                    {sa.researched_details.map((rd) => (
                      <span key={rd} className="text-[11px] px-2 py-0.5 rounded bg-[var(--bg-subtle)] text-[var(--ink-muted)]">
                        {rd}
                      </span>
                    ))}
                  </div>
                </div>
                <p className="text-sm leading-relaxed text-[var(--ink-primary)]">{sa.scene_description}</p>
                <PromptCopyCard
                  title={`${sa.name} · 场景概念图提示词`}
                  promptZh={sa.concept_prompt_zh}
                  promptEn={sa.concept_prompt_en}
                  negativePrompt={sa.negative_prompt}
                  anchors={[sa.visual_anchor_en]}
                  aspectBadge={project.visual_style_lock.aspect_ratio}
                />
              </div>
            ))}
          </div>

          {project.prop_assets.length > 0 && (
            <div className="space-y-4">
              <h3 className="text-sm font-semibold">关键道具描述与概念图提示词</h3>
              {project.prop_assets.map((pa) => (
                <div key={pa.id} className="bg-[var(--bg-surface)] border border-[var(--border-hairline)] rounded-md p-4 space-y-3">
                  <div>
                    <h4 className="font-literary text-base font-bold">{pa.name}</h4>
                    <p className="text-xs text-[var(--ink-muted)] mt-0.5">叙事功能：{pa.narrative_function}</p>
                  </div>
                  <p className="text-sm leading-relaxed text-[var(--ink-primary)]">{pa.prop_description}</p>
                  <PromptCopyCard
                    title={`${pa.name} · 道具概念图提示词`}
                    promptZh={pa.concept_prompt_zh}
                    promptEn={pa.concept_prompt_en}
                    negativePrompt={pa.negative_prompt}
                    anchors={[pa.visual_anchor_en]}
                  />
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
