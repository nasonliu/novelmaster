import { useState } from 'react';
import {
  Play,
  Plus,
  Zap,
  Eye,
  EyeOff,
  MessageSquarePlus,
  AlertOctagon,
  Loader2,
  FileOutput,
} from 'lucide-react';
import { api } from '../../lib/api';
import type {
  ComplicationCard,
  EpistemicStatus,
  ProjectState,
  RebellionProposal,
  TheaterTurn,
} from '../../types/studio';

interface Step6Props {
  project: ProjectState;
  selectedSceneId: string;
  onSelectScene: (sceneId: string) => void;
  onUpdateProject: (p: ProjectState) => void;
  onGoDeliverables: (sceneId: string) => void;
  onNotify: (msg: string, tone?: 'ok' | 'err') => void;
}

const EPI_COLORS: Record<EpistemicStatus, string> = {
  known: 'bg-[#1E3B33] text-[#7BD1B8]',
  suspected: 'bg-[#3D311B] text-[#E6B86A]',
  believed_false: 'bg-[#45212A] text-[#F18BA0]',
  unknown: 'bg-[#262E3A] text-[#8B97A6]',
};
const EPI_TEXT: Record<EpistemicStatus, string> = {
  known: '确知',
  suspected: '怀疑',
  believed_false: '误判',
  unknown: '未知',
};

export function Step6Theater({
  project,
  selectedSceneId,
  onSelectScene,
  onUpdateProject,
  onGoDeliverables,
  onNotify,
}: Step6Props) {
  const [streaming, setStreaming] = useState(false);
  const [streamStatus, setStreamStatus] = useState('');
  const [liveTurns, setLiveTurns] = useState<TheaterTurn[]>([]);
  const [liveRebellion, setLiveRebellion] = useState<RebellionProposal | null>(null);
  const [showSubtext, setShowSubtext] = useState(true);
  const [mood, setMood] = useState('克制试探、暗流涌动');
  const [compCards, setCompCards] = useState<ComplicationCard[]>([]);
  const [loadingComp, setLoadingComp] = useState(false);
  const [cameoText, setCameoText] = useState('');
  const [cameoSpeaker, setCameoSpeaker] = useState(project.characters[0]?.id || '');
  const [whisperTarget, setWhisperTarget] = useState(project.characters[0]?.id || '');
  const [busyAction, setBusyAction] = useState(false);

  const sortedScenes = [...project.scene_cards].sort((a, b) => a.discourse_order - b.discourse_order);
  const activeScene = sortedScenes.find((s) => s.id === selectedSceneId) || sortedScenes[0];

  if (!activeScene) {
    return (
      <div className="max-w-3xl mx-auto p-10 text-center text-sm text-[var(--ink-muted)]">
        请先在第 5 步「节拍与账本」生成场景卡片，再进入盲盒剧场推演角色自然互动。
      </div>
    );
  }

  const takes = project.takes_by_scene[activeScene.id] || [];
  const activeTakeId = project.active_take_by_scene[activeScene.id] || takes[takes.length - 1]?.id;
  const activeTake = takes.find((t) => t.id === activeTakeId) || null;
  const displayedTurns = streaming ? liveTurns : activeTake?.turns || [];
  const displayedRebellion = streaming ? liveRebellion : activeTake?.rebellion || null;

  const handleRunStream = async () => {
    setStreaming(true);
    setStreamStatus('正在为各角色装载认识论认知边界...');
    setLiveTurns([]);
    setLiveRebellion(null);
    setCompCards([]);
    try {
      await api.theaterStream(
        project.id,
        activeScene.id,
        { take_id: activeTake?.id, mood_directive: mood, max_turns: 5 },
        {
          onTurn: (turn) => {
            setStreamStatus('');
            setLiveTurns((prev) => [...prev, turn]);
          },
          onStatus: (msg) => setStreamStatus(msg),
          onRebellion: (reb) => setLiveRebellion(reb),
          onDone: async () => {
            const refreshed = await api.getProject(project.id);
            onUpdateProject(refreshed);
            setStreaming(false);
            setStreamStatus('');
            onNotify('本场盲盒飙戏已落幕，可点击突发并发症加压或直接转译成稿');
          },
          onError: (msg) => {
            setStreaming(false);
            setStreamStatus('');
            onNotify(msg, 'err');
          },
        },
      );
    } catch (e) {
      setStreaming(false);
      onNotify((e as Error).message, 'err');
    }
  };

  const handleNewTake = async () => {
    try {
      const res = await api.theaterCreateTake(project.id, activeScene.id, mood);
      onUpdateProject(res.project);
      onNotify('已新建一条试戏 Take，可切换不同情绪基调再拍一遍对比');
    } catch (e) {
      onNotify((e as Error).message, 'err');
    }
  };

  const handleSwitchTake = async (takeId: string) => {
    try {
      const res = await api.theaterSetActive(project.id, activeScene.id, takeId);
      onUpdateProject(res.project);
    } catch (e) {
      onNotify((e as Error).message, 'err');
    }
  };

  const handleFetchComplications = async () => {
    setLoadingComp(true);
    try {
      const res = await api.theaterComplications(project.id, activeScene.id);
      setCompCards(res.cards);
    } catch (e) {
      onNotify((e as Error).message, 'err');
    } finally {
      setLoadingComp(false);
    }
  };

  const handleInject = async (
    kind: 'director_event' | 'director_whisper' | 'human_cameo',
    content: string,
    targetId?: string,
    speakerId?: string,
  ) => {
    if (!content.trim()) return;
    setBusyAction(true);
    try {
      const res = await api.theaterIntervene(project.id, activeScene.id, {
        kind,
        content: content.trim(),
        target_character_id: targetId,
        speaker_id: speakerId,
      });
      onUpdateProject(res.project);
      setCompCards([]);
      setCameoText('');
      onNotify('导演介入已触发角色后续自然反应');
    } catch (e) {
      onNotify((e as Error).message, 'err');
    } finally {
      setBusyAction(false);
    }
  };

  const handleResolveRebellion = async (choice: 'adapt' | 'pressure') => {
    setBusyAction(true);
    try {
      const res = await api.theaterRebellion(project.id, activeScene.id, choice);
      onUpdateProject(res.project);
      onNotify(res.message);
    } catch (e) {
      onNotify((e as Error).message, 'err');
    } finally {
      setBusyAction(false);
    }
  };

  return (
    <div className="cinema-stage min-h-full p-5 space-y-4">
      {/* Top scene & take bar */}
      <div className="max-w-7xl mx-auto flex flex-wrap items-center justify-between gap-3 pb-3 border-b border-[var(--border-stage)]">
        <div className="flex items-center gap-3 flex-wrap">
          <div className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded bg-[#45212A] text-[#F18BA0] text-[11px] font-medium">
            <span className={`w-1.5 h-1.5 rounded-full bg-[#F18BA0] ${streaming ? 'animate-pulse' : ''}`} />
            {streaming ? '推演中' : '盲盒剧场'}
          </div>
          <select
            value={activeScene.id}
            onChange={(e) => onSelectScene(e.target.value)}
            className="text-sm bg-[#1F2630] border border-[#323D4D] rounded px-3 py-1.5 text-[#E6EDF3] cursor-pointer"
          >
            {sortedScenes.map((s) => (
              <option key={s.id} value={s.id}>
                {s.title}（{s.value_start}→{s.value_end}）
              </option>
            ))}
          </select>

          <div className="flex items-center gap-1">
            {takes.map((tk) => (
              <button
                key={tk.id}
                type="button"
                onClick={() => handleSwitchTake(tk.id)}
                className={`text-xs px-2.5 py-1 rounded border cursor-pointer ${
                  tk.id === activeTake?.id
                    ? 'bg-[#1D4E89] border-[#2C6BB5] text-white font-medium'
                    : 'bg-[#1F2630] border-[#323D4D] text-[#9BA7B4] hover:text-white'
                }`}
              >
                {tk.label}
              </button>
            ))}
            <button
              type="button"
              onClick={handleNewTake}
              className="inline-flex items-center gap-1 text-xs px-2 py-1 rounded border border-[#323D4D] text-[#9BA7B4] hover:text-white hover:bg-[#1F2630] cursor-pointer"
              title="新建一条情绪 Take 对比"
            >
              <Plus className="w-3.5 h-3.5" />
              新 Take
            </button>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setShowSubtext((v) => !v)}
            className="inline-flex items-center gap-1.5 text-xs px-2.5 py-1.5 rounded border border-[#323D4D] text-[#C9D3DE] hover:bg-[#1F2630] cursor-pointer"
          >
            {showSubtext ? <Eye className="w-3.5 h-3.5" /> : <EyeOff className="w-3.5 h-3.5" />}
            {showSubtext ? '隐藏潜台词' : '显示潜台词'}
          </button>
          <button
            type="button"
            onClick={() => onGoDeliverables(activeScene.id)}
            className="inline-flex items-center gap-1.5 text-xs px-3 py-1.5 rounded bg-[#2E6F5E] hover:bg-[#357F6B] text-white font-medium cursor-pointer"
          >
            <FileOutput className="w-3.5 h-3.5" />
            转译小说 / 剧本 / 漫剧分镜
          </button>
        </div>
      </div>

      {/* Main Theater Grid */}
      <div className="max-w-7xl mx-auto grid lg:grid-cols-12 gap-4">
        {/* Left: Epistemic Fog-of-War Monitor */}
        <aside className="lg:col-span-3 space-y-3">
          <div className="bg-[#1F2630] border border-[#2D3643] rounded-md p-3.5">
            <h2 className="text-xs font-semibold text-[#E6EDF3] mb-1">本场规定情境</h2>
            <p className="text-xs text-[#9BA7B4] leading-relaxed">{activeScene.given_circumstances}</p>
            <div className="text-[11px] text-[#7BD1B8] mt-2">
              目标价值翻转：{activeScene.value_axis}（{activeScene.value_start} → {activeScene.value_end}）
            </div>
          </div>

          <div className="bg-[#1F2630] border border-[#2D3643] rounded-md p-3.5 space-y-2.5">
            <div>
              <h2 className="text-xs font-semibold text-[#E6EDF3]">认识论信息雾透视</h2>
              <p className="text-[11px] text-[#8B97A6] mt-0.5">
                演员相互隔离，绝不可见他人潜台词与未知秘密。
              </p>
            </div>
            {project.epistemic_facts.map((fact) => (
              <div key={fact.id} className="p-2.5 rounded bg-[#161B22] border border-[#2D3643] space-y-1.5">
                <div className="text-[11px] font-medium text-[#D7E2EE]">{fact.label}</div>
                <div className="flex flex-wrap gap-1">
                  {project.characters.map((c) => {
                    const st = fact.character_states[c.id] || 'unknown';
                    return (
                      <span key={c.id} className={`text-[10px] px-1.5 py-0.5 rounded ${EPI_COLORS[st]}`}>
                        {c.name}: {EPI_TEXT[st]}
                      </span>
                    );
                  })}
                </div>
              </div>
            ))}
          </div>

          <div className="bg-[#1F2630] border border-[#2D3643] rounded-md p-3.5 space-y-2">
            <label className="block text-xs text-[#9BA7B4]">本条 Take 表演基调</label>
            <div className="flex flex-wrap gap-1.5">
              {['克制试探、暗流涌动', '急促压迫、针锋相对', '冷漠疏离、言不由衷'].map((m) => (
                <button
                  key={m}
                  type="button"
                  onClick={() => setMood(m)}
                  className={`text-[11px] px-2 py-1 rounded border cursor-pointer ${
                    mood === m
                      ? 'bg-[#1D4E89] border-[#2C6BB5] text-white'
                      : 'border-[#323D4D] text-[#9BA7B4] hover:text-white'
                  }`}
                >
                  {m}
                </button>
              ))}
            </div>
            <button
              type="button"
              disabled={streaming}
              onClick={handleRunStream}
              className="w-full inline-flex items-center justify-center gap-1.5 mt-2 py-2 rounded bg-[#1D4E89] hover:bg-[#245DA0] text-white text-xs font-medium cursor-pointer disabled:opacity-60"
            >
              {streaming ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5" />}
              {displayedTurns.length > 0 ? '重新推演本条 Take' : '开拍：自动推演角色飙戏'}
            </button>
          </div>
        </aside>

        {/* Center/Right: Stage Transcript + Rebellion + Director Console */}
        <section className="lg:col-span-9 flex flex-col gap-4">
          <div className="bg-[#1F2630] border border-[#2D3643] rounded-md p-5 min-h-[380px] space-y-4">
            {displayedTurns.length === 0 && !streaming && (
              <div className="py-16 text-center space-y-2">
                <p className="font-literary text-lg text-[#D7E2EE]">舞台灯光已就位，静待演员入场</p>
                <p className="text-xs text-[#8B97A6]">
                  点击左侧「开拍：自动推演角色飙戏」，观看角色在认知盲区与潜台词双轨下的自然博弈。
                </p>
              </div>
            )}

            {displayedTurns.map((t, idx) => {
              if (t.kind === 'director_event' || t.kind === 'director_whisper') {
                return (
                  <div
                    key={`${t.turn_index}-${idx}`}
                    className={`p-3 rounded border text-xs ${
                      t.kind === 'director_whisper'
                        ? 'bg-[#2C2518] border-[#6B5427] text-[#F1D59B]'
                        : 'bg-[#2D1B22] border-[#6E3040] text-[#F3B6C3]'
                    }`}
                  >
                    <div className="font-semibold mb-0.5">{t.speaker_name}</div>
                    <p className="leading-relaxed">{t.external_action}</p>
                  </div>
                );
              }

              return (
                <div
                  key={`${t.turn_index}-${idx}`}
                  className={`p-4 rounded-md border ${
                    t.kind === 'human_cameo'
                      ? 'bg-[#1D2D3D] border-[#2C6BB5]'
                      : 'bg-[#161B22] border-[#2D3643]'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2 mb-2 flex-wrap">
                    <span className="font-literary text-base font-bold text-[#E6EDF3]">{t.speaker_name}</span>
                    {t.value_progress_note && (
                      <span className="text-[11px] px-2 py-0.5 rounded bg-[#222C38] text-[#9BA7B4]">
                        {t.value_progress_note}
                      </span>
                    )}
                  </div>

                  {showSubtext && t.internal_subtext && (
                    <div className="mb-2.5 px-3 py-2 rounded bg-[#1B222D] border-l-2 border-[#6B7F99] text-xs text-[#9AB0C9] leading-relaxed">
                      <span className="text-[#7292BA] font-medium">内心潜台词：</span>
                      {t.internal_subtext}
                    </div>
                  )}

                  {t.external_action && (
                    <p className="text-xs italic text-[#A5B2C2] leading-relaxed mb-1.5">{t.external_action}</p>
                  )}

                  {t.dialogue && (
                    <p className="font-literary text-base text-[#F2F6FA] leading-relaxed">“{t.dialogue}”</p>
                  )}
                </div>
              );
            })}

            {streaming && (
              <div className="flex items-center gap-2 px-3 py-2.5 rounded bg-[#161B22] border border-[#2D3643] text-xs text-[#9AB0C9]">
                <Loader2 className="w-3.5 h-3.5 animate-spin text-[#7BD1B8] shrink-0" />
                <span>{streamStatus || '演员正在认知盲区中酝酿下一轮接戏...'}</span>
              </div>
            )}

            {/* Character Rebellion Proposal */}
            {displayedRebellion && displayedRebellion.triggered && (
              <div className="p-4 rounded-md border-2 border-[#A63A50] bg-[#2C181F] space-y-3">
                <div className="flex items-center gap-2 text-[#F3B6C3] font-semibold text-sm">
                  <AlertOctagon className="w-4 h-4 text-[#A63A50]" />
                  角色涌现反叛提案：{displayedRebellion.rebel_character_name} 拒绝按原定剧本妥协
                </div>
                <p className="text-xs text-[#E4C5CE] leading-relaxed">{displayedRebellion.reason}</p>
                <div className="grid md:grid-cols-2 gap-3 text-xs">
                  <div className="p-3 rounded bg-[#1C1216] border border-[#5B2936]">
                    <div className="font-semibold text-[#7BD1B8] mb-1">选项 A：顺应角色涌现</div>
                    <p className="text-[#D4DDE6] leading-relaxed mb-2">{displayedRebellion.option_adapt_summary}</p>
                    <button
                      type="button"
                      disabled={busyAction || displayedRebellion.resolution !== null}
                      onClick={() => handleResolveRebellion('adapt')}
                      className="px-3 py-1 rounded bg-[#2E6F5E] text-white font-medium cursor-pointer disabled:opacity-50"
                    >
                      {displayedRebellion.resolution === 'adapt' ? '已顺应涌现' : '采用涌现走向'}
                    </button>
                  </div>
                  <div className="p-3 rounded bg-[#1C1216] border border-[#5B2936]">
                    <div className="font-semibold text-[#F18BA0] mb-1">选项 B：加大外部必然压力</div>
                    <p className="text-[#D4DDE6] leading-relaxed mb-2">{displayedRebellion.option_pressure_summary}</p>
                    <button
                      type="button"
                      disabled={busyAction || displayedRebellion.resolution !== null}
                      onClick={() => handleResolveRebellion('pressure')}
                      className="px-3 py-1 rounded bg-[#A63A50] text-white font-medium cursor-pointer disabled:opacity-50"
                    >
                      {displayedRebellion.resolution === 'pressure' ? '已注入压力' : '加大压力拉回主线'}
                    </button>
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Tactile Director Console */}
          <div className="bg-[#1F2630] border border-[#2D3643] rounded-md p-4 space-y-3">
            <div className="flex items-center justify-between gap-2 flex-wrap">
              <h3 className="text-xs font-semibold text-[#E6EDF3]">导演控制台（只加压、不代笔）</h3>
              <button
                type="button"
                disabled={loadingComp || busyAction}
                onClick={handleFetchComplications}
                className="inline-flex items-center gap-1.5 text-xs px-3 py-1.5 rounded bg-[#A63A50] hover:bg-[#BA435B] text-white font-medium cursor-pointer disabled:opacity-60"
              >
                {loadingComp ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Zap className="w-3.5 h-3.5" />}
                生成 3 张考据并发症卡
              </button>
            </div>

            {compCards.length > 0 && (
              <div className="grid md:grid-cols-3 gap-2.5">
                {compCards.map((card) => (
                  <button
                    key={card.id}
                    type="button"
                    disabled={busyAction}
                    onClick={() =>
                      handleInject(
                        card.kind,
                        card.content,
                        card.kind === 'director_whisper' ? whisperTarget : undefined,
                      )
                    }
                    className="text-left p-3 rounded bg-[#161B22] border border-[#3B4759] hover:border-[#A63A50] cursor-pointer space-y-1 transition-colors"
                  >
                    <div className="flex items-center justify-between gap-1">
                      <span className="text-xs font-semibold text-[#E6EDF3]">{card.title}</span>
                      <span className="text-[10px] px-1.5 py-0.5 rounded bg-[#2D1B22] text-[#F18BA0]">
                        {card.theory_tag}
                      </span>
                    </div>
                    <p className="text-[11px] text-[#9BA7B4] leading-relaxed">{card.content}</p>
                    <div className="text-[10px] text-[#7BD1B8] pt-1">
                      点击注入{card.kind === 'director_whisper' ? '（仅目标角色可见）' : '（触发双方反应）'}
                    </div>
                  </button>
                ))}
              </div>
            )}

            <div className="grid sm:grid-cols-12 gap-2 pt-2 border-t border-[#2D3643] items-center">
              <select
                value={cameoSpeaker}
                onChange={(e) => {
                  setCameoSpeaker(e.target.value);
                  setWhisperTarget(e.target.value);
                }}
                className="sm:col-span-3 text-xs bg-[#161B22] border border-[#323D4D] rounded px-2.5 py-2 text-[#E6EDF3]"
              >
                {project.characters.map((c) => (
                  <option key={c.id} value={c.id}>
                    客串 / 私密目标：{c.name}
                  </option>
                ))}
              </select>
              <input
                value={cameoText}
                onChange={(e) => setCameoText(e.target.value)}
                placeholder="可选：替该角色亲自飙一句台词，或输入一条私密观察线索..."
                className="sm:col-span-6 text-xs bg-[#161B22] border border-[#323D4D] rounded px-3 py-2 text-[#E6EDF3]"
              />
              <button
                type="button"
                disabled={busyAction || !cameoText.trim()}
                onClick={() => handleInject('human_cameo', cameoText, undefined, cameoSpeaker)}
                className="sm:col-span-3 inline-flex items-center justify-center gap-1 text-xs py-2 px-3 rounded border border-[#2C6BB5] text-[#8EC0FA] hover:bg-[#1D2D3D] font-medium cursor-pointer disabled:opacity-40"
              >
                <MessageSquarePlus className="w-3.5 h-3.5" />
                亲自客串一句
              </button>
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}
