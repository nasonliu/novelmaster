import { useState } from 'react';
import { BookOpen, Eye, Users, Bookmark, History, Variable } from 'lucide-react';
import { api } from '../lib/api';
import type { EpistemicStatus, ForeshadowingItem, ProjectState } from '../types/studio';

const STATUS_BADGE: Record<EpistemicStatus, { label: string; cls: string }> = {
  known: { label: '确知', cls: 'bg-[var(--accent-verified-soft)] text-[var(--accent-verified)]' },
  suspected: { label: '怀疑', cls: 'bg-[#FBF3E4] text-[#8B5E12]' },
  believed_false: { label: '误判', cls: 'bg-[var(--accent-signal-soft)] text-[var(--accent-signal)]' },
  unknown: { label: '未知', cls: 'bg-[var(--bg-subtle)] text-[var(--ink-muted)]' },
};

const FS_CYCLE: ForeshadowingItem['status'][] = ['planted', 'reinforced', 'paid_off'];

interface CanonDrawerProps {
  project: ProjectState;
  onUpdateProject?: (p: ProjectState) => void;
  onOpenEntities?: () => void;
  onNotify?: (msg: string, tone?: 'ok' | 'err') => void;
}

export function CanonDrawer({
  project,
  onUpdateProject,
  onOpenEntities,
  onNotify,
}: CanonDrawerProps) {
  const [tab, setTab] = useState<'world' | 'chars' | 'fs' | 'state' | 'epi'>('world');

  const sceneOrderMap = new Map(
    project.scene_cards.map((s) => [s.id, s.discourse_order]),
  );

  const cycleForeshadow = async (fsId: string) => {
    const nextList = project.foreshadowing.map((fs) => {
      if (fs.id !== fsId) return fs;
      const idx = FS_CYCLE.indexOf(fs.status === 'overdue' ? 'reinforced' : fs.status);
      const next = FS_CYCLE[(idx + 1) % FS_CYCLE.length];
      return { ...fs, status: next };
    });
    try {
      const res = await api.saveContinuityForeshadowing(project.id, nextList);
      onUpdateProject?.(res.project);
      onNotify?.('已更新伏笔状态');
    } catch (e) {
      onNotify?.((e as Error).message, 'err');
    }
  };

  const sortedStates = [...(project.character_states || [])].sort(
    (a, b) => a.chapter_order - b.chapter_order,
  );

  return (
    <aside className="w-76 shrink-0 border-r border-[var(--border-hairline)] bg-[var(--bg-surface)] flex flex-col h-full overflow-hidden">
      <div className="px-3 py-2.5 border-b border-[var(--border-hairline)] bg-[var(--bg-subtle)] flex items-start justify-between gap-2">
        <div className="min-w-0">
          <div className="text-xs font-semibold text-[var(--ink-primary)]">设定真相账本（Canon）</div>
          <div className="text-[11px] text-[var(--ink-muted)] mt-0.5 truncate">
            画风锁：{project.visual_style_lock.name} / 保真度 {project.realism_dial}/5
          </div>
        </div>
        {onOpenEntities && (
          <button
            type="button"
            onClick={onOpenEntities}
            className="inline-flex items-center gap-1 px-2 py-1 rounded border border-[var(--accent-primary)] text-[var(--accent-primary)] bg-[var(--bg-surface)] hover:bg-[var(--accent-primary-soft)] text-[10px] font-medium cursor-pointer shrink-0"
          >
            <Variable className="w-3 h-3" /> 变量表
          </button>
        )}
      </div>

      <div className="grid grid-cols-5 border-b border-[var(--border-hairline)] text-[10px]">
        {[
          { id: 'world' as const, label: '考据', icon: BookOpen },
          { id: 'chars' as const, label: '锚点', icon: Users },
          { id: 'fs' as const, label: '伏笔', icon: Bookmark },
          { id: 'state' as const, label: '状态', icon: History },
          { id: 'epi' as const, label: '认知', icon: Eye },
        ].map((item) => {
          const Icon = item.icon;
          const active = tab === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => setTab(item.id)}
              className={`flex flex-col items-center gap-0.5 py-2 cursor-pointer border-b-2 transition-colors ${
                active
                  ? 'border-[var(--accent-primary)] text-[var(--accent-primary)] bg-[var(--accent-primary-soft)] font-medium'
                  : 'border-transparent text-[var(--ink-muted)] hover:bg-[var(--bg-canvas)]'
              }`}
            >
              <Icon className="w-3.5 h-3.5" />
              {item.label}
            </button>
          );
        })}
      </div>

      <div className="flex-1 overflow-y-auto p-3 space-y-3 text-xs">
        {tab === 'world' && (
          <>
            {project.world_rules.length === 0 && project.research_dossiers.length === 0 && (
              <p className="text-[var(--ink-muted)] leading-relaxed">
                完成第 3 步后，锁定的考据演绎结论、时代红线和世界法则将常驻此处，持续约束下游剧场与正文。
              </p>
            )}
            {project.research_dossiers.map((d) => (
              <div key={d.id} className="border border-[var(--border-hairline)] rounded p-2.5 bg-[var(--bg-canvas)]">
                <div className="font-semibold text-[var(--ink-primary)]">{d.topic}</div>
                {d.locked_canon_note && (
                  <p className="text-[11px] text-[var(--accent-verified)] mt-1 leading-relaxed">
                    {d.locked_canon_note}
                  </p>
                )}
                {d.anachronism_guards.length > 0 && (
                  <div className="mt-1.5 text-[11px] text-[var(--accent-signal)]">
                    红线：{d.anachronism_guards[0]}
                  </div>
                )}
              </div>
            ))}
            {project.world_rules.slice(0, 6).map((r) => (
              <div key={r.id} className="border-l-2 border-[var(--accent-primary)] pl-2.5 py-0.5">
                <div className="font-medium text-[var(--ink-primary)]">{r.title}</div>
                <p className="text-[11px] text-[var(--ink-muted)] mt-0.5 leading-relaxed">{r.rule_statement}</p>
              </div>
            ))}
          </>
        )}

        {tab === 'chars' && (
          <>
            {project.characters.length === 0 && (
              <p className="text-[var(--ink-muted)] leading-relaxed">
                完成第 4 步后，每位核心人物的视觉定妆锚点词将固定于此，自动注入漫剧分镜提示词。
              </p>
            )}
            {project.characters.map((c) => (
              <div key={c.id} className="border border-[var(--border-hairline)] rounded p-2.5 bg-[var(--bg-canvas)]">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-[var(--ink-primary)]">{c.name}</span>
                  <span className="text-[10px] text-[var(--ink-muted)]">{c.signature_palette}</span>
                </div>
                <p className="text-[11px] text-[var(--ink-muted)] mt-1 leading-relaxed">欲望：{c.want}</p>
                <div className="font-prompt text-[10px] text-[#35526E] mt-1.5 p-1.5 rounded bg-[var(--bg-surface)] border border-[var(--border-hairline)] break-words">
                  {c.visual_anchor_en}
                </div>
              </div>
            ))}
          </>
        )}

        {tab === 'fs' && (
          <>
            {project.foreshadowing.length === 0 && (
              <p className="text-[var(--ink-muted)] leading-relaxed">
                完成第 5 步后，草蛇灰线与契诃夫之枪回收状态会在此实时追踪。
              </p>
            )}
            {project.foreshadowing.map((fs) => {
              const plantCh = sceneOrderMap.get(fs.plant_scene_id) || 1;
              const dueCh =
                fs.due_chapter && fs.due_chapter > 0
                  ? fs.due_chapter
                  : sceneOrderMap.get(fs.payoff_scene_id) || plantCh + 3;
              return (
                <div key={fs.id} className="border border-[var(--border-hairline)] rounded p-2.5 bg-[var(--bg-canvas)] space-y-1">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-[var(--ink-primary)]">{fs.title}</span>
                    <button
                      type="button"
                      title="点击切换伏笔状态"
                      onClick={() => void cycleForeshadow(fs.id)}
                      className={`text-[10px] px-1.5 py-0.5 rounded shrink-0 cursor-pointer ${
                        fs.status === 'paid_off'
                          ? 'bg-[var(--accent-verified-soft)] text-[var(--accent-verified)]'
                          : fs.status === 'overdue'
                            ? 'bg-[var(--accent-signal-soft)] text-[var(--accent-signal)] font-semibold'
                            : 'bg-[var(--accent-primary-soft)] text-[var(--accent-primary)]'
                      }`}
                    >
                      {fs.status === 'paid_off'
                        ? '已回收'
                        : fs.status === 'reinforced'
                          ? '已强化'
                          : fs.status === 'overdue'
                            ? '逾期⚠'
                            : '已埋设'}
                    </button>
                  </div>
                  <div className="text-[10px] text-[var(--ink-muted)]">
                    第 {plantCh} 章埋设 → 预计第 {dueCh} 章到期
                  </div>
                  <p className="text-[11px] text-[var(--ink-muted)] leading-relaxed">{fs.detail_note}</p>
                  {fs.payoff_note && (
                    <p className="text-[10px] text-[var(--accent-verified)]">{fs.payoff_note}</p>
                  )}
                </div>
              );
            })}
          </>
        )}

        {tab === 'state' && (
          <>
            {sortedStates.length === 0 && (
              <p className="text-[var(--ink-muted)] leading-relaxed">
                在第 7 步点击「从正文提取状态快照」，此处将按章记录每位角色的位置、伤势、情绪、立场与随身物品，防长篇吃书。
              </p>
            )}
            {sortedStates.map((st) => (
              <div key={st.id} className="border border-[var(--border-hairline)] rounded p-2.5 bg-[var(--bg-canvas)] space-y-1">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold text-[var(--ink-primary)]">{st.character_name}</span>
                  <span className="text-[10px] px-1.5 py-0.5 rounded bg-[var(--accent-primary-soft)] text-[var(--accent-primary)]">
                    第 {st.chapter_order} 章
                  </span>
                </div>
                {st.location && <div className="text-[11px] text-[var(--ink-muted)]">方位：{st.location}</div>}
                {st.physical_status && <div className="text-[11px] text-[var(--ink-muted)]">状态：{st.physical_status}</div>}
                {st.emotional_state && <div className="text-[11px] text-[var(--ink-muted)]">心境：{st.emotional_state}</div>}
                {st.stance_changes && <div className="text-[11px] text-[var(--accent-primary)]">立场：{st.stance_changes}</div>}
                {st.inventory && st.inventory.length > 0 && (
                  <div className="text-[10px] text-[var(--ink-muted)]">随身：{st.inventory.join('、')}</div>
                )}
              </div>
            ))}
          </>
        )}

        {tab === 'epi' && (
          <>
            {project.epistemic_facts.length === 0 && (
              <p className="text-[var(--ink-muted)] leading-relaxed">
                完成第 5 步后，谁知道真相、谁被蒙在鼓里，将严格用于隔离盲盒剧场上下文。
              </p>
            )}
            {project.epistemic_facts.map((fact) => (
              <div key={fact.id} className="border border-[var(--border-hairline)] rounded p-2.5 bg-[var(--bg-canvas)]">
                <div className="font-semibold text-[var(--ink-primary)]">{fact.label}</div>
                <div className="mt-2 space-y-1">
                  {project.characters.map((c) => {
                    const st = fact.character_states[c.id] || 'unknown';
                    const badge = STATUS_BADGE[st];
                    return (
                      <div key={c.id} className="flex items-center justify-between text-[11px]">
                        <span className="text-[var(--ink-muted)]">{c.name}</span>
                        <span className={`px-1.5 py-0.5 rounded text-[10px] font-medium ${badge.cls}`}>
                          {badge.label}
                        </span>
                      </div>
                    );
                  })}
                </div>
              </div>
            ))}
          </>
        )}
      </div>
    </aside>
  );
}
