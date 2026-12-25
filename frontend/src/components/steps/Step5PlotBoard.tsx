import { useState } from 'react';
import { Clapperboard, Activity, Loader2, AlertTriangle, CheckCircle2, GitBranch, LineChart } from 'lucide-react';
import { api } from '../../lib/api';
import type { EpistemicStatus, PacingIssue, ProjectState, SceneCard, WorldlineEdge } from '../../types/studio';
import { NarrativeChart } from '../NarrativeChart';
import { WorldlineGraph } from '../WorldlineGraph';

interface Step5Props {
  project: ProjectState;
  selectedSceneId: string;
  onSelectScene: (sceneId: string) => void;
  onUpdateProject: (p: ProjectState) => void;
  onEnterTheater: (sceneId: string) => void;
  onGoDeliverables: (sceneId: string) => void;
  onNotify: (msg: string, tone?: 'ok' | 'err') => void;
}

const EPI_CYCLE: EpistemicStatus[] = ['unknown', 'suspected', 'believed_false', 'known'];
const EPI_LABELS: Record<EpistemicStatus, { label: string; cls: string }> = {
  unknown: { label: '未知', cls: 'bg-[var(--bg-subtle)] text-[var(--ink-muted)]' },
  suspected: { label: '怀疑', cls: 'bg-[#FBF3E4] text-[#8B5E12]' },
  believed_false: { label: '误判', cls: 'bg-[var(--accent-signal-soft)] text-[var(--accent-signal)]' },
  known: { label: '确知', cls: 'bg-[var(--accent-verified-soft)] text-[var(--accent-verified)]' },
};

export function Step5PlotBoard({
  project,
  selectedSceneId,
  onSelectScene,
  onUpdateProject,
  onEnterTheater,
  onGoDeliverables,
  onNotify,
}: Step5Props) {
  const [loading, setLoading] = useState(false);
  const [diagnosing, setDiagnosing] = useState(false);
  const [issues, setIssues] = useState<PacingIssue[]>([]);
  const [viewMode, setViewMode] = useState<'graph' | 'metrics'>('graph');
  const [expanding, setExpanding] = useState(false);

  const handleExpandChapters = async () => {
    setExpanding(true);
    try {
      const res = await api.expandWorldline(project.id, 4);
      onUpdateProject(res.project);
      onNotify(`已滚雪球续排 ${res.added_count} 个新章节节点`);
    } catch (e) {
      onNotify((e as Error).message, 'err');
    } finally {
      setExpanding(false);
    }
  };

  const handleSaveGraph = async (cards: SceneCard[], edges: WorldlineEdge[], syncOrderByX?: boolean) => {
    try {
      const res = await api.saveWorldlineGraph(project.id, {
        scene_cards: cards,
        worldline_edges: edges,
        sync_order_by_x: syncOrderByX,
      });
      onUpdateProject(res.project);
      if (syncOrderByX) onNotify('已按画布横轴顺序同步主时间线章序');
    } catch (e) {
      onNotify((e as Error).message, 'err');
    }
  };

  const handleAddNode = async (title: string, strand: string, afterSceneId: string) => {
    try {
      const res = await api.addWorldlineNode(project.id, { title, strand, after_scene_id: afterSceneId });
      onUpdateProject(res.project);
      onSelectScene(res.scene.id);
      onNotify(`已插入新节点「${res.scene.title}」`);
    } catch (e) {
      onNotify((e as Error).message, 'err');
    }
  };

  const handleForkBranch = async (sourceSceneId: string, branchIdea: string) => {
    try {
      const res = await api.forkWorldlineBranch(project.id, {
        source_scene_id: sourceSceneId,
        branch_idea: branchIdea,
      });
      onUpdateProject(res.project);
      onSelectScene(res.scene.id);
      onNotify(`已开辟 Nexus 分叉世界线「${res.scene.title}」`);
    } catch (e) {
      onNotify((e as Error).message, 'err');
    }
  };

  const handleAdoptBranch = async (sceneId: string) => {
    try {
      const res = await api.adoptWorldlineBranch(project.id, sceneId);
      onUpdateProject(res.project);
      onNotify(res.message);
    } catch (e) {
      onNotify((e as Error).message, 'err');
    }
  };

  const handleDeleteNode = async (sceneId: string) => {
    try {
      const res = await api.deleteWorldlineNode(project.id, sceneId);
      onUpdateProject(res.project);
      onNotify('已删除该时间线节点');
    } catch (e) {
      onNotify((e as Error).message, 'err');
    }
  };

  const handleGenerate = async () => {
    setLoading(true);
    try {
      const res = await api.step5Generate(project.id);
      onUpdateProject(res.project);
      setIssues(res.issues);
      if (res.project.scene_cards.length > 0) {
        const preferred = res.project.scene_cards.find((s) => s.scene_tier === 'S') || res.project.scene_cards[0];
        onSelectScene(preferred.id);
      }
      onNotify('节拍场景卡、伏笔账本与认识论信息雾矩阵已生成');
    } catch (e) {
      onNotify((e as Error).message, 'err');
    } finally {
      setLoading(false);
    }
  };

  const handleDiagnose = async (fixAction?: string, targetSceneId?: string | null) => {
    setDiagnosing(true);
    try {
      const res = await api.step5Optimize(project.id, {
        fix_action: fixAction,
        target_scene_id: targetSceneId,
      });
      onUpdateProject(res.project);
      setIssues(res.issues);
      onNotify(res.message);
    } catch (e) {
      onNotify((e as Error).message, 'err');
    } finally {
      setDiagnosing(false);
    }
  };

  const cycleEpistemic = async (factId: string, charId: string) => {
    const nextFacts = project.epistemic_facts.map((f) => {
      if (f.id !== factId) return f;
      const cur = f.character_states[charId] || 'unknown';
      const next = EPI_CYCLE[(EPI_CYCLE.indexOf(cur) + 1) % EPI_CYCLE.length];
      return {
        ...f,
        character_states: { ...f.character_states, [charId]: next },
      };
    });
    try {
      const res = await api.step5UpdateEpistemic(project.id, nextFacts);
      onUpdateProject(res.project);
    } catch (e) {
      onNotify((e as Error).message, 'err');
    }
  };

  const charMap = new Map(project.characters.map((c) => [c.id, c.name]));
  const sortedCards = [...project.scene_cards].sort((a, b) => a.discourse_order - b.discourse_order);

  return (
    <div className="max-w-6xl mx-auto p-6 space-y-5">
      <div className="flex items-start justify-between gap-4 flex-wrap">
        <div>
          <h1 className="font-literary text-2xl font-bold">情节节拍板、张力曲线与认知盲区矩阵</h1>
          <p className="text-sm text-[var(--ink-muted)] mt-1">
            每场戏标定麦基价值电荷、张力分与算力等级（Tier S/A/B）；点击认知矩阵单元格即可切换谁知真相、谁被蒙在鼓里。
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            disabled={loading}
            onClick={handleGenerate}
            className="inline-flex items-center gap-1.5 text-xs px-4 py-2 rounded bg-[var(--accent-primary)] hover:bg-[var(--accent-primary-hover)] text-white font-medium cursor-pointer disabled:opacity-60"
          >
            {loading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Clapperboard className="w-3.5 h-3.5" />}
            生成节拍与认知矩阵
          </button>
          <button
            type="button"
            disabled={diagnosing || sortedCards.length === 0}
            onClick={() => handleDiagnose()}
            className="inline-flex items-center gap-1.5 text-xs px-3.5 py-2 rounded border border-[var(--accent-primary)] text-[var(--accent-primary)] hover:bg-[var(--accent-primary-soft)] font-medium cursor-pointer disabled:opacity-50"
          >
            {diagnosing ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Activity className="w-3.5 h-3.5" />}
            一键诊断节奏
          </button>
        </div>
      </div>

      {sortedCards.length === 0 && (
        <div className="bg-[var(--bg-surface)] border border-[var(--border-hairline)] rounded-md p-8 text-center text-sm text-[var(--ink-muted)]">
          点击「生成节拍与认知矩阵」，系统将依据双轨结构自动装配场景价值翻转、草蛇灰线伏笔和角色信息差。
        </div>
      )}

      {sortedCards.length > 0 && (
        <>
          <div className="flex items-center justify-between gap-2 flex-wrap">
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => setViewMode('graph')}
                className={`inline-flex items-center gap-1.5 text-xs px-3 py-1.5 rounded border cursor-pointer ${
                  viewMode === 'graph'
                    ? 'bg-[var(--bg-stage)] border-[var(--bg-stage)] text-[#F4C46B] font-medium'
                    : 'bg-[var(--bg-surface)] border-[var(--border-hairline)] text-[var(--ink-muted)]'
                }`}
              >
                <GitBranch className="w-3.5 h-3.5" /> 时间管理局 · 世界线图谱
              </button>
              <button
                type="button"
                onClick={() => setViewMode('metrics')}
                className={`inline-flex items-center gap-1.5 text-xs px-3 py-1.5 rounded border cursor-pointer ${
                  viewMode === 'metrics'
                    ? 'bg-[var(--accent-primary)] border-[var(--accent-primary)] text-white font-medium'
                    : 'bg-[var(--bg-surface)] border-[var(--border-hairline)] text-[var(--ink-muted)]'
                }`}
              >
                <LineChart className="w-3.5 h-3.5" /> 心跳曲线与认知矩阵
              </button>
            </div>
            <span className="text-xs px-2.5 py-1 rounded bg-[var(--bg-surface)] border border-[var(--border-hairline)] text-[var(--ink-muted)]">
              已排 {sortedCards.filter((c) => (c.worldline_status || 'sacred') === 'sacred').length} / 全书规划{' '}
              {project.book_length?.planned_chapters || 60} 章 · 单章目标{' '}
              {project.book_length?.chapter_word_target || 3000} 字 · 预计全书{' '}
              {((project.book_length?.target_total_words || 180000) / 10000).toFixed(1)} 万字
            </span>
          </div>

          {viewMode === 'graph' && (
            <WorldlineGraph
              project={project}
              selectedSceneId={selectedSceneId}
              onSelectScene={onSelectScene}
              onSaveGraph={handleSaveGraph}
              onAddNode={handleAddNode}
              onForkBranch={handleForkBranch}
              onAdoptBranch={handleAdoptBranch}
              onDeleteNode={handleDeleteNode}
              onExpandChapters={handleExpandChapters}
              expanding={expanding}
              onEnterTheater={onEnterTheater}
              onGoDeliverables={onGoDeliverables}
            />
          )}

          {viewMode === 'metrics' && (
            <>
              <NarrativeChart
                scenes={sortedCards}
                selectedSceneId={selectedSceneId}
                onSelectScene={onSelectScene}
              />

          {issues.length > 0 && (
            <div className="space-y-2">
              {issues.map((iss) => (
                <div
                  key={iss.id}
                  className={`flex items-center justify-between gap-3 p-3 rounded border text-xs ${
                    iss.severity === 'warning'
                      ? 'bg-[var(--accent-signal-soft)] border-[var(--accent-signal)]'
                      : 'bg-[var(--accent-primary-soft)] border-[var(--accent-primary)]'
                  }`}
                >
                  <div className="flex items-start gap-2">
                    <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5 text-[var(--accent-signal)]" />
                    <div>
                      <span className="font-semibold">{iss.title}</span>
                      <span className="text-[var(--ink-muted)] ml-2">{iss.detail}</span>
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => handleDiagnose(iss.fix_action, iss.target_scene_id)}
                    className="px-2.5 py-1 rounded bg-[var(--bg-surface)] border border-[var(--border-hairline)] hover:bg-[var(--bg-subtle)] font-medium cursor-pointer shrink-0"
                  >
                    {iss.fix_label}
                  </button>
                </div>
              ))}
            </div>
          )}

          {issues.length === 0 && diagnosing === false && sortedCards.length > 0 && (
            <div className="text-xs text-[var(--accent-verified)] flex items-center gap-1.5">
              <CheckCircle2 className="w-3.5 h-3.5" /> 当前节奏健康：各场价值电荷均有翻转，且存在认识论信息差。
            </div>
          )}

          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
            {sortedCards.map((sc) => {
              const isSelected = sc.id === selectedSceneId;
              const flipped = sc.value_start !== sc.value_end;
              return (
                <article
                  key={sc.id}
                  onClick={() => onSelectScene(sc.id)}
                  className={`bg-[var(--bg-surface)] border rounded-md p-4 flex flex-col gap-2.5 cursor-pointer transition-colors ${
                    isSelected
                      ? 'selected-stamp border-[var(--accent-primary)]'
                      : 'border-[var(--border-hairline)] hover:bg-[var(--bg-canvas)]'
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <h3 className="text-sm font-semibold text-[var(--ink-primary)]">{sc.title}</h3>
                    <span
                      className={`text-[10px] px-1.5 py-0.5 rounded font-semibold shrink-0 ${
                        sc.scene_tier === 'S'
                          ? 'bg-[var(--accent-signal-soft)] text-[var(--accent-signal)]'
                          : 'bg-[var(--bg-subtle)] text-[var(--ink-muted)]'
                      }`}
                    >
                      Tier {sc.scene_tier}
                    </span>
                  </div>

                  <div className="flex flex-wrap gap-1.5 text-[11px]">
                    <span
                      className={`px-1.5 py-0.5 rounded font-medium ${
                        flipped
                          ? 'bg-[var(--accent-verified-soft)] text-[var(--accent-verified)]'
                          : 'bg-[var(--accent-signal-soft)] text-[var(--accent-signal)]'
                      }`}
                    >
                      {sc.value_axis} ({sc.value_start} → {sc.value_end})
                    </span>
                    <span className="px-1.5 py-0.5 rounded bg-[var(--bg-subtle)] text-[var(--ink-muted)]">
                      张力 {sc.tension_score}/10
                    </span>
                    <span className="px-1.5 py-0.5 rounded bg-[var(--bg-subtle)] text-[var(--ink-muted)]">
                      {sc.strand}
                    </span>
                  </div>

                  <p className="text-xs text-[var(--ink-muted)] leading-relaxed">{sc.given_circumstances}</p>
                  <div className="text-[11px] text-[var(--ink-primary)]">
                    <strong>压力导火索：</strong>{sc.inciting_pressure}
                  </div>

                  <div className="mt-auto pt-2 border-t border-[var(--border-hairline)] flex items-center justify-between gap-2">
                    <span className="text-[11px] text-[var(--ink-muted)]">
                      聚焦：{charMap.get(sc.pov_character_id) || '默认'}
                    </span>
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        onEnterTheater(sc.id);
                      }}
                      className="text-xs px-2.5 py-1 rounded bg-[var(--bg-stage)] text-white hover:opacity-90 font-medium cursor-pointer"
                    >
                      进入盲盒剧场
                    </button>
                  </div>
                </article>
              );
            })}
          </div>

          {/* Epistemic Matrix */}
          {project.epistemic_facts.length > 0 && (
            <section className="bg-[var(--bg-surface)] border border-[var(--border-hairline)] rounded-md p-4">
              <h3 className="text-sm font-semibold mb-1">认识论信息雾矩阵（点击状态格循环切换）</h3>
              <p className="text-xs text-[var(--ink-muted)] mb-3">
                在盲盒剧场中，标为「未知」的事实会被彻底剥离角色上下文；标为「误判」的事实只会向角色呈现错误信念，绝不泄密。
              </p>
              <div className="overflow-x-auto">
                <table className="w-full text-xs border-collapse">
                  <thead>
                    <tr className="border-b border-[var(--border-hairline)] text-left text-[var(--ink-muted)]">
                      <th className="py-2 pr-4 font-medium">秘密 / 关键事实</th>
                      {project.characters.map((c) => (
                        <th key={c.id} className="py-2 px-3 font-medium text-center">
                          {c.name}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {project.epistemic_facts.map((fact) => (
                      <tr key={fact.id} className="border-b border-[var(--border-hairline)] last:border-b-0">
                        <td className="py-2.5 pr-4">
                          <div className="font-medium text-[var(--ink-primary)]">{fact.label}</div>
                          <div className="text-[11px] text-[var(--ink-muted)] mt-0.5">{fact.objective_truth}</div>
                        </td>
                        {project.characters.map((c) => {
                          const st = fact.character_states[c.id] || 'unknown';
                          const badge = EPI_LABELS[st];
                          return (
                            <td key={c.id} className="py-2.5 px-3 text-center">
                              <button
                                type="button"
                                onClick={() => cycleEpistemic(fact.id, c.id)}
                                className={`px-2.5 py-1 rounded text-[11px] font-medium cursor-pointer ${badge.cls}`}
                              >
                                {badge.label}
                              </button>
                            </td>
                          );
                        })}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          )}
            </>
          )}
        </>
      )}
    </div>
  );
}
