import { useEffect, useState } from 'react';
import {
  X,
  Plus,
  RefreshCw,
  AlertTriangle,
  CheckCircle2,
  Trash2,
  Variable,
  Search,
  Volume2,
} from 'lucide-react';
import { api } from '../lib/api';
import type { EntityCategory, EntityRefactorPreview, EntityTerm, ProjectState } from '../types/studio';

const CATEGORY_TABS: { id: 'all' | EntityCategory; label: string }[] = [
  { id: 'all', label: '全部' },
  { id: 'character', label: '人物' },
  { id: 'location', label: '地点' },
  { id: 'prop', label: '器物' },
  { id: 'term', label: '术语' },
  { id: 'faction', label: '势力' },
];

const SCOPE_OPTIONS: { id: string; label: string }[] = [
  { id: 'meta', label: '标题与提案' },
  { id: 'structure', label: '叙事结构' },
  { id: 'world', label: '世界与资产' },
  { id: 'characters', label: '人物档案' },
  { id: 'plot', label: '节拍伏笔状态' },
  { id: 'theater', label: '盲盒剧场' },
  { id: 'novel', label: '小说正文' },
  { id: 'av_scripts', label: '剧本与分镜' },
];

interface EntityGlossaryModalProps {
  open: boolean;
  project: ProjectState;
  onClose: () => void;
  onUpdateProject: (p: ProjectState) => void;
  onNotify: (msg: string, tone?: 'ok' | 'err') => void;
}

export function EntityGlossaryModal({
  open,
  project,
  onClose,
  onUpdateProject,
  onNotify,
}: EntityGlossaryModalProps) {
  const [entities, setEntities] = useState<EntityTerm[]>([]);
  const [category, setCategory] = useState<'all' | EntityCategory>('all');
  const [loading, setLoading] = useState(false);

  // Create form
  const [newCat, setNewCat] = useState<EntityCategory>('term');
  const [newCanon, setNewCanon] = useState('');
  const [newAliases, setNewAliases] = useState('');
  const [newEn, setNewEn] = useState('');
  const [newVoice, setNewVoice] = useState('');

  // Refactor panel
  const [refactorTarget, setRefactorTarget] = useState<EntityTerm | null>(null);
  const [refNewName, setRefNewName] = useState('');
  const [refNewEn, setRefNewEn] = useState('');
  const [refAliasMap, setRefAliasMap] = useState<Record<string, string>>({});
  const [refScopes, setRefScopes] = useState<string[]>(SCOPE_OPTIONS.map((s) => s.id));
  const [preview, setPreview] = useState<EntityRefactorPreview | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!open) return;
    setLoading(true);
    api
      .listEntities(project.id)
      .then((res) => {
        setEntities(res.entities);
        onUpdateProject(res.project);
      })
      .catch((e) => onNotify((e as Error).message, 'err'))
      .finally(() => setLoading(false));
  }, [open, project.id]); // eslint-disable-line react-hooks/exhaustive-deps

  if (!open) return null;

  const visible = category === 'all' ? entities : entities.filter((e) => e.category === category);

  const handleCreate = async () => {
    if (!newCanon.trim()) return;
    try {
      const res = await api.createEntity(project.id, {
        category: newCat,
        canonical_name: newCanon.trim(),
        aliases: newAliases
          .split(/[,，、;；]/)
          .map((x) => x.trim())
          .filter(Boolean),
        en_name: newEn.trim(),
        voice_profile_id: newVoice.trim(),
      });
      setEntities(res.project.entity_glossary || []);
      onUpdateProject(res.project);
      setNewCanon('');
      setNewAliases('');
      setNewEn('');
      setNewVoice('');
      onNotify(`已新增专名变量「${res.entity.canonical_name}」`);
    } catch (e) {
      onNotify((e as Error).message, 'err');
    }
  };

  const handleSaveVoice = async (ent: EntityTerm, voiceId: string) => {
    try {
      const res = await api.updateEntity(project.id, ent.id, { voice_profile_id: voiceId });
      setEntities(res.project.entity_glossary || []);
      onUpdateProject(res.project);
      onNotify(`已绑定「${ent.canonical_name}」配音音色 ID`);
    } catch (e) {
      onNotify((e as Error).message, 'err');
    }
  };

  const handleDelete = async (ent: EntityTerm) => {
    try {
      const res = await api.deleteEntity(project.id, ent.id);
      setEntities(res.project.entity_glossary || []);
      onUpdateProject(res.project);
      if (refactorTarget?.id === ent.id) {
        setRefactorTarget(null);
        setPreview(null);
      }
      onNotify(`已移除专名变量「${ent.canonical_name}」`);
    } catch (e) {
      onNotify((e as Error).message, 'err');
    }
  };

  const openRefactor = (ent: EntityTerm) => {
    setRefactorTarget(ent);
    setRefNewName(ent.canonical_name);
    setRefNewEn(ent.en_name);
    const amap: Record<string, string> = {};
    for (const a of ent.aliases) amap[a] = a;
    setRefAliasMap(amap);
    setRefScopes(SCOPE_OPTIONS.map((s) => s.id));
    setPreview(null);
  };

  const handlePreview = async () => {
    if (!refactorTarget) return;
    setBusy(true);
    try {
      const prev = await api.previewEntityRefactor(project.id, refactorTarget.id, {
        new_name: refNewName.trim(),
        new_en_name: refNewEn.trim() || undefined,
        alias_map: refAliasMap,
        scopes: refScopes,
      });
      setPreview(prev);
    } catch (e) {
      onNotify((e as Error).message, 'err');
    } finally {
      setBusy(false);
    }
  };

  const handleApply = async () => {
    if (!refactorTarget) return;
    setBusy(true);
    try {
      const res = await api.applyEntityRefactor(project.id, refactorTarget.id, {
        new_name: refNewName.trim(),
        new_en_name: refNewEn.trim() || undefined,
        alias_map: refAliasMap,
        scopes: refScopes,
      });
      setEntities(res.project.entity_glossary || []);
      onUpdateProject(res.project);
      onNotify(
        `全局同步完成：替换 ${res.report.total_occurrences} 处（${res.report.affected_fields} 个字段），自动留存 ${res.report.snapshots_created} 个快照`,
      );
      setRefactorTarget(null);
      setPreview(null);
    } catch (e) {
      onNotify((e as Error).message, 'err');
    } finally {
      setBusy(false);
    }
  };

  const toggleScope = (sid: string) => {
    setRefScopes((prev) => (prev.includes(sid) ? prev.filter((x) => x !== sid) : [...prev, sid]));
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
      <div className="w-full max-w-5xl max-h-[88vh] bg-[var(--bg-surface)] border border-[var(--border-hairline)] rounded-lg flex flex-col overflow-hidden shadow-xl">
        <div className="px-5 py-3.5 border-b border-[var(--border-hairline)] bg-[var(--bg-subtle)] flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Variable className="w-4 h-4 text-[var(--accent-primary)]" />
            <div>
              <h2 className="text-sm font-bold text-[var(--ink-primary)]">
                专有名词变量表 & 全局同步重构（Rename Symbol）
              </h2>
              <p className="text-[11px] text-[var(--ink-muted)]">
                人名、地点、器物、术语与势力统一绑定稳定 entity_id；改名先预检影响范围，确认后跨 1～7 步同步替换并自动留快照。
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded hover:bg-[var(--bg-canvas)] cursor-pointer text-[var(--ink-muted)]"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-5 grid lg:grid-cols-12 gap-5">
          {/* Left: Variable registry list */}
          <div className="lg:col-span-7 space-y-4">
            {/* Add new variable */}
            <div className="p-3 rounded-md border border-[var(--border-hairline)] bg-[var(--bg-canvas)] space-y-2 text-xs">
              <div className="font-semibold flex items-center gap-1.5">
                <Plus className="w-3.5 h-3.5" /> 新增专名变量（术语 / 势力 / 器物等）
              </div>
              <div className="grid sm:grid-cols-2 gap-2">
                <select
                  value={newCat}
                  onChange={(e) => setNewCat(e.target.value as EntityCategory)}
                  className="px-2 py-1.5 rounded border border-[var(--border-hairline)] bg-[var(--bg-surface)]"
                >
                  {CATEGORY_TABS.filter((t) => t.id !== 'all').map((t) => (
                    <option key={t.id} value={t.id}>
                      {t.label}
                    </option>
                  ))}
                </select>
                <input
                  value={newCanon}
                  onChange={(e) => setNewCanon(e.target.value)}
                  placeholder="现用正名（如：封河勘合符）"
                  className="px-2 py-1.5 rounded border border-[var(--border-hairline)] bg-[var(--bg-surface)]"
                />
                <input
                  value={newAliases}
                  onChange={(e) => setNewAliases(e.target.value)}
                  placeholder="别称/简称（逗号分隔）"
                  className="px-2 py-1.5 rounded border border-[var(--border-hairline)] bg-[var(--bg-surface)]"
                />
                <input
                  value={newEn}
                  onChange={(e) => setNewEn(e.target.value)}
                  placeholder="英文名（用于生图 Prompt 锚点）"
                  className="px-2 py-1.5 rounded border border-[var(--border-hairline)] bg-[var(--bg-surface)]"
                />
              </div>
              <div className="flex gap-2">
                <input
                  value={newVoice}
                  onChange={(e) => setNewVoice(e.target.value)}
                  placeholder="可选 TTS 配音音色 ID（供下游音频 Agent 对接）"
                  className="flex-1 px-2 py-1.5 rounded border border-[var(--border-hairline)] bg-[var(--bg-surface)]"
                />
                <button
                  type="button"
                  onClick={handleCreate}
                  className="px-3 py-1.5 rounded bg-[var(--accent-primary)] hover:bg-[var(--accent-primary-hover)] text-white font-medium cursor-pointer"
                >
                  添加变量
                </button>
              </div>
            </div>

            {/* Category filter */}
            <div className="flex gap-1.5 flex-wrap text-xs">
              {CATEGORY_TABS.map((t) => (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => setCategory(t.id)}
                  className={`px-2.5 py-1 rounded border cursor-pointer ${
                    category === t.id
                      ? 'bg-[var(--bg-stage)] text-white border-[var(--bg-stage)] font-medium'
                      : 'border-[var(--border-hairline)] bg-[var(--bg-canvas)] text-[var(--ink-muted)]'
                  }`}
                >
                  {t.label}
                </button>
              ))}
            </div>

            {/* Entity cards */}
            {loading ? (
              <div className="text-xs text-[var(--ink-muted)] py-6 text-center">正在同步专名变量...</div>
            ) : visible.length === 0 ? (
              <div className="text-xs text-[var(--ink-muted)] py-6 text-center">当前分类暂无变量。</div>
            ) : (
              <div className="space-y-2.5">
                {visible.map((ent) => (
                  <div
                    key={ent.id}
                    className={`p-3 rounded-md border text-xs space-y-2 ${
                      refactorTarget?.id === ent.id
                        ? 'selected-stamp border-[var(--accent-primary)]'
                        : 'border-[var(--border-hairline)] bg-[var(--bg-canvas)]'
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2 flex-wrap">
                      <div>
                        <div className="flex items-center gap-2 flex-wrap">
                          <span className="font-bold text-sm text-[var(--ink-primary)]">{ent.canonical_name}</span>
                          <span className="px-1.5 py-0.5 rounded bg-[var(--accent-primary-soft)] text-[var(--accent-primary)] text-[10px]">
                            {CATEGORY_TABS.find((t) => t.id === ent.category)?.label || ent.category}
                          </span>
                          <code className="text-[10px] text-[var(--ink-muted)] font-mono">{ent.id}</code>
                        </div>
                        {ent.en_name && (
                          <div className="text-[11px] text-[#35526E] font-prompt mt-0.5">EN: {ent.en_name}</div>
                        )}
                        {ent.aliases.length > 0 && (
                          <div className="text-[11px] text-[var(--ink-muted)] mt-0.5">
                            别称：{ent.aliases.join(' / ')}
                          </div>
                        )}
                        {ent.former_names.length > 0 && (
                          <div className="text-[11px] text-[var(--accent-signal)] mt-0.5">
                            ⛔ 曾用名（自动拦截回退）：{ent.former_names.join(' / ')}
                          </div>
                        )}
                      </div>
                      <div className="flex items-center gap-1.5">
                        <button
                          type="button"
                          onClick={() => openRefactor(ent)}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded border border-[var(--accent-primary)] text-[var(--accent-primary)] hover:bg-[var(--accent-primary-soft)] cursor-pointer font-medium"
                        >
                          <RefreshCw className="w-3 h-3" /> 全局改名重构
                        </button>
                        {!ent.linked_asset_id && (
                          <button
                            type="button"
                            onClick={() => handleDelete(ent)}
                            title="删除变量"
                            className="p-1 rounded text-[var(--ink-muted)] hover:text-[var(--accent-signal)] cursor-pointer"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        )}
                      </div>
                    </div>

                    {ent.category === 'character' && (
                      <div className="flex items-center gap-2 pt-1.5 border-t border-[var(--border-hairline)]">
                        <Volume2 className="w-3.5 h-3.5 text-[var(--ink-muted)] shrink-0" />
                        <input
                          defaultValue={ent.voice_profile_id}
                          onBlur={(e) => {
                            if (e.target.value.trim() !== ent.voice_profile_id) {
                              void handleSaveVoice(ent, e.target.value.trim());
                            }
                          }}
                          placeholder="绑定 TTS 配音音色 ID（如 cosyvoice_male_deep，失焦保存）"
                          className="flex-1 px-2 py-1 rounded border border-[var(--border-hairline)] bg-[var(--bg-surface)] text-[11px]"
                        />
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Right: Refactor Dry-Run & Execute Console */}
          <div className="lg:col-span-5 space-y-3">
            {!refactorTarget ? (
              <div className="p-6 rounded-md border border-dashed border-[var(--border-hairline)] text-center text-xs text-[var(--ink-muted)]">
                点击左侧任意专名变量的「全局改名重构」，在此预检影响范围并一键同步修改整本书、剧本与分镜。
              </div>
            ) : (
              <div className="p-4 rounded-md border border-[var(--accent-primary)] bg-[var(--bg-canvas)] space-y-3 text-xs">
                <div className="font-bold text-sm">
                  重构变量：{refactorTarget.canonical_name}
                </div>

                <div className="space-y-2">
                  <label className="block">
                    <span className="text-[var(--ink-muted)]">新现用正名：</span>
                    <input
                      value={refNewName}
                      onChange={(e) => {
                        setRefNewName(e.target.value);
                        setPreview(null);
                      }}
                      className="mt-1 w-full px-2.5 py-1.5 rounded border border-[var(--border-hairline)] bg-[var(--bg-surface)]"
                    />
                  </label>
                  <label className="block">
                    <span className="text-[var(--ink-muted)]">新英文锚点名（同步更新 EN 分镜提示词）：</span>
                    <input
                      value={refNewEn}
                      onChange={(e) => {
                        setRefNewEn(e.target.value);
                        setPreview(null);
                      }}
                      placeholder="可选"
                      className="mt-1 w-full px-2.5 py-1.5 rounded border border-[var(--border-hairline)] bg-[var(--bg-surface)] font-prompt"
                    />
                  </label>
                </div>

                {refactorTarget.aliases.length > 0 && (
                  <div className="space-y-1.5">
                    <div className="text-[var(--ink-muted)]">别称映射（可选同步改写）：</div>
                    {refactorTarget.aliases.map((a) => (
                      <div key={a} className="flex items-center gap-2">
                        <span className="px-2 py-1 rounded bg-[var(--bg-surface)] border border-[var(--border-hairline)] shrink-0">
                          {a}
                        </span>
                        <span>→</span>
                        <input
                          value={refAliasMap[a] ?? a}
                          onChange={(e) =>
                            setRefAliasMap((prev) => ({ ...prev, [a]: e.target.value }))
                          }
                          className="flex-1 px-2 py-1 rounded border border-[var(--border-hairline)] bg-[var(--bg-surface)]"
                        />
                      </div>
                    ))}
                  </div>
                )}

                <div className="space-y-1.5">
                  <div className="text-[var(--ink-muted)]">同步范围：</div>
                  <div className="flex flex-wrap gap-1.5">
                    {SCOPE_OPTIONS.map((sc) => {
                      const on = refScopes.includes(sc.id);
                      return (
                        <button
                          key={sc.id}
                          type="button"
                          onClick={() => toggleScope(sc.id)}
                          className={`px-2 py-0.5 rounded border text-[11px] cursor-pointer ${
                            on
                              ? 'bg-[var(--accent-primary-soft)] border-[var(--accent-primary)] text-[var(--accent-primary)] font-medium'
                              : 'border-[var(--border-hairline)] bg-[var(--bg-surface)] text-[var(--ink-muted)]'
                          }`}
                        >
                          {sc.label}
                        </button>
                      );
                    })}
                  </div>
                </div>

                <div className="flex gap-2 pt-1">
                  <button
                    type="button"
                    disabled={busy}
                    onClick={handlePreview}
                    className="flex-1 inline-flex items-center justify-center gap-1.5 py-2 rounded border border-[var(--accent-primary)] text-[var(--accent-primary)] hover:bg-[var(--accent-primary-soft)] font-medium cursor-pointer disabled:opacity-50"
                  >
                    <Search className="w-3.5 h-3.5" /> 预检影响范围 (Dry-Run)
                  </button>
                  <button
                    type="button"
                    disabled={busy || !preview}
                    onClick={handleApply}
                    className="flex-1 inline-flex items-center justify-center gap-1.5 py-2 rounded bg-[var(--accent-primary)] hover:bg-[var(--accent-primary-hover)] text-white font-medium cursor-pointer disabled:opacity-40"
                  >
                    <CheckCircle2 className="w-3.5 h-3.5" /> 确认全局同步替换
                  </button>
                </div>

                {preview && (
                  <div className="mt-2 pt-3 border-t border-[var(--border-hairline)] space-y-2.5">
                    <div className="font-semibold">
                      预检结果：命中 <span className="text-[var(--accent-primary)]">{preview.total_occurrences}</span> 处（涉及 {preview.affected_fields} 个字段）
                    </div>
                    {preview.warnings.map((w, i) => (
                      <div key={i} className="p-2 rounded bg-[#FBF3E4] border border-[#D7B983] text-[#7A5412] flex gap-1.5 text-[11px]">
                        <AlertTriangle className="w-3.5 h-3.5 shrink-0 mt-0.5" />
                        <span>{w}</span>
                      </div>
                    ))}
                    <div className="max-h-56 overflow-y-auto space-y-2">
                      {preview.by_scope.map((b) => (
                        <div key={b.scope} className="p-2 rounded bg-[var(--bg-surface)] border border-[var(--border-hairline)] space-y-1">
                          <div className="flex justify-between font-medium text-[11px]">
                            <span>{b.label}</span>
                            <span className="text-[var(--accent-primary)]">{b.count} 处</span>
                          </div>
                          {b.samples.slice(0, 2).map((s, si) => (
                            <div key={si} className="text-[10px] text-[var(--ink-muted)] space-y-0.5">
                              <div className="line-through text-[var(--accent-signal)]">{s.before}</div>
                              <div className="text-[var(--accent-verified)]">{s.after}</div>
                            </div>
                          ))}
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
