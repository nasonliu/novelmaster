import { useState } from 'react';
import { ChevronDown, ChevronUp, Square, Loader2, CheckCircle2, AlertCircle } from 'lucide-react';
import type { ActivitySnapshot } from '../types/studio';

interface LiveActivityBarProps {
  activity: ActivitySnapshot | null;
  busy: boolean;
  elapsedSec: number;
  onCancel: () => void;
  onDismiss: () => void;
}

const STAGES = [
  { id: 'connecting', label: '连接接口' },
  { id: 'reasoning', label: '深度推理' },
  { id: 'generating', label: '流式输出' },
  { id: 'parsing', label: '校验入库' },
];

function getStageIndex(phase: string): number {
  if (phase === 'connecting' || phase === 'retrying') return 0;
  if (phase === 'reasoning') return 1;
  if (phase === 'generating') return 2;
  if (phase === 'parsing' || phase === 'done') return 3;
  return 0;
}

export function LiveActivityBar({
  activity,
  busy,
  elapsedSec,
  onCancel,
  onDismiss,
}: LiveActivityBarProps) {
  const [expanded, setExpanded] = useState(false);

  const isRunning = busy || Boolean(activity?.active);
  const showFinished = !isRunning && activity && (activity.status === 'done' || activity.status === 'cancelled');
  if (!isRunning && !showFinished) return null;

  const phase = isRunning ? activity?.phase || 'connecting' : activity?.status || 'done';
  const stageIdx = getStageIndex(phase);
  const livePreview = activity?.output_tail || activity?.reasoning_tail || '';
  const shownElapsed = isRunning ? Math.max(elapsedSec, activity?.elapsed_sec || 0) : activity?.elapsed_sec || 0;
  const displayElapsed = shownElapsed.toFixed(shownElapsed < 10 ? 1 : 0);

  return (
    <div
      role="status"
      aria-live="polite"
      className={`mx-6 mt-4 rounded-md border overflow-hidden ${
        isRunning
          ? 'bg-[var(--bg-stage)] border-[#2D3643] text-[#E6EDF3]'
          : activity?.status === 'cancelled'
            ? 'bg-[#FBF3E4] border-[#D7B983] text-[#7A5412]'
            : 'bg-[var(--accent-verified-soft)] border-[var(--accent-verified)] text-[var(--accent-verified)]'
      }`}
    >
      <div className="px-4 py-2.5 flex items-center justify-between gap-3 flex-wrap">
        <div className="flex items-center gap-2.5 min-w-0">
          {isRunning ? (
            <Loader2 className="w-4 h-4 shrink-0 animate-spin text-[#7BD1B8]" />
          ) : activity?.status === 'cancelled' ? (
            <AlertCircle className="w-4 h-4 shrink-0" />
          ) : (
            <CheckCircle2 className="w-4 h-4 shrink-0" />
          )}

          <div className="min-w-0">
            <div className="flex items-center gap-2 flex-wrap text-xs">
              <span className="font-semibold truncate">
                {activity?.role_label ? `${activity.role_label} · ${activity.task_label}` : '正在执行 AI 生成任务'}
              </span>
              {activity?.model && (
                <span
                  className={`font-prompt text-[10px] px-1.5 py-0.5 rounded ${
                    isRunning ? 'bg-[#26303D] text-[#A8C7FA]' : 'bg-white/60 text-current'
                  }`}
                >
                  {activity.provider_id} / {activity.model}
                </span>
              )}
              <span
                className={`text-[10px] px-1.5 py-0.5 rounded font-medium ${
                  isRunning ? 'bg-[#1E3B33] text-[#7BD1B8]' : 'bg-white/60 text-current'
                }`}
              >
                {activity?.phase_label || '连接模型接口'}
              </span>
            </div>
            <div className={`text-[11px] mt-0.5 flex items-center gap-3 flex-wrap ${isRunning ? 'text-[#9BA7B4]' : ''}`}>
              <span>已耗时 {displayElapsed}s</span>
              {(activity?.reasoning_chars || 0) > 0 && <span>推理 {activity?.reasoning_chars} 字</span>}
              {(activity?.output_chars || 0) > 0 && <span>输出 {activity?.output_chars} 字</span>}
              {isRunning && activity?.message && <span className="truncate max-w-md">{activity.message}</span>}
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          {isRunning && (
            <>
              <div className="hidden md:flex items-center gap-1 text-[10px]">
                {STAGES.map((st, idx) => (
                  <span
                    key={st.id}
                    className={`px-1.5 py-0.5 rounded ${
                      idx === stageIdx
                        ? 'bg-[#1D4E89] text-white font-semibold'
                        : idx < stageIdx
                          ? 'bg-[#1E3B33] text-[#7BD1B8]'
                          : 'bg-[#222B36] text-[#7C8999]'
                    }`}
                  >
                    {st.label}
                  </span>
                ))}
              </div>
              <button
                type="button"
                onClick={onCancel}
                className="inline-flex items-center gap-1 text-[11px] px-2.5 py-1 rounded bg-[#45212A] hover:bg-[#5B2936] text-[#F7B8C5] border border-[#6E3040] font-medium cursor-pointer"
              >
                <Square className="w-3 h-3 fill-current" />
                中止任务
              </button>
            </>
          )}

          {activity && (activity.events.length > 0 || livePreview) && (
            <button
              type="button"
              onClick={() => setExpanded((v) => !v)}
              className={`inline-flex items-center gap-0.5 text-[11px] px-2 py-1 rounded border cursor-pointer ${
                isRunning
                  ? 'border-[#323D4D] text-[#C9D3DE] hover:bg-[#1F2630]'
                  : 'border-current/25 hover:bg-black/5'
              }`}
            >
              {expanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
              {expanded ? '收起实时流' : '查看实时流'}
            </button>
          )}

          {!isRunning && (
            <button
              type="button"
              onClick={onDismiss}
              className="text-[11px] px-2 py-1 rounded hover:bg-black/5 cursor-pointer"
            >
              关闭
            </button>
          )}
        </div>
      </div>

      {/* Live one-line ticker preview while running */}
      {isRunning && livePreview && !expanded && (
        <div className="px-4 py-1.5 bg-[#12161C] border-t border-[#252E3A] font-prompt text-[11px] text-[#9AB0C9] truncate">
          {activity?.output_tail ? '输出流：' : '推理流：'}
          {livePreview.replace(/\s+/g, ' ')}
        </div>
      )}

      {/* Calm hint if reasoning takes over 20s */}
      {isRunning && shownElapsed >= 20 && (
        <div className="px-4 py-1.5 bg-[#202630] border-t border-[#2D3643] text-[11px] text-[#E6C783]">
          推理模型思考较久属于正常现象（当前已 {displayElapsed}s）；如需更快出稿，可随时点击「中止任务」并在右上角切换 gpt-4.1 / gpt-4o / deepseek-chat。
        </div>
      )}

      {/* Expanded real-time log + stream tail */}
      {expanded && activity && (
        <div
          className={`px-4 py-3 border-t space-y-2.5 text-[11px] ${
            isRunning ? 'bg-[#12161C] border-[#252E3A] text-[#C9D3DE]' : 'bg-white/60 border-current/15'
          }`}
        >
          {activity.reasoning_tail && (
            <div>
              <div className="font-semibold mb-1 opacity-80">最近推理片段</div>
              <pre className="font-prompt whitespace-pre-wrap break-words max-h-28 overflow-y-auto p-2 rounded bg-black/20">
                {activity.reasoning_tail}
              </pre>
            </div>
          )}
          {activity.output_tail && (
            <div>
              <div className="font-semibold mb-1 opacity-80">最近输出片段</div>
              <pre className="font-prompt whitespace-pre-wrap break-words max-h-28 overflow-y-auto p-2 rounded bg-black/20">
                {activity.output_tail}
              </pre>
            </div>
          )}
          {activity.events.length > 0 && (
            <div>
              <div className="font-semibold mb-1 opacity-80">执行时间线</div>
              <ul className="space-y-1 max-h-28 overflow-y-auto font-prompt">
                {activity.events.map((ev, i) => (
                  <li key={i} className="opacity-85">
                    <span className="opacity-60 mr-2">[{ev.time}]</span>
                    {ev.text}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
