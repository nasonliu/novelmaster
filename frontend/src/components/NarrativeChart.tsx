import type { SceneCard } from '../types/studio';

interface NarrativeChartProps {
  scenes: SceneCard[];
  selectedSceneId: string;
  onSelectScene: (sceneId: string) => void;
}

export function NarrativeChart({ scenes, selectedSceneId, onSelectScene }: NarrativeChartProps) {
  const sorted = [...scenes].sort((a, b) => a.discourse_order - b.discourse_order);
  if (sorted.length === 0) return null;

  const w = 780;
  const h = 190;
  const padX = 48;
  const padTop = 28;
  const padBottom = 42;
  const innerW = w - padX * 2;
  const innerH = h - padTop - padBottom;

  const points = sorted.map((s, idx) => {
    const x = sorted.length === 1 ? w / 2 : padX + (innerW * idx) / (sorted.length - 1);
    const y = padTop + innerH * (1 - (s.tension_score - 1) / 9);
    return { scene: s, x, y };
  });

  const linePath = points.map((p, i) => `${i === 0 ? 'M' : 'L'} ${p.x.toFixed(1)} ${p.y.toFixed(1)}`).join(' ');
  const areaPath =
    linePath +
    ` L ${points[points.length - 1].x.toFixed(1)} ${(h - padBottom).toFixed(1)}` +
    ` L ${points[0].x.toFixed(1)} ${(h - padBottom).toFixed(1)} Z`;

  return (
    <div className="bg-[var(--bg-surface)] border border-[var(--border-hairline)] rounded-md p-4">
      <div className="flex items-center justify-between gap-4 mb-2 flex-wrap">
        <div>
          <h3 className="text-sm font-semibold text-[var(--ink-primary)]">叙事心跳曲线（张力与麦基价值电荷）</h3>
          <p className="text-xs text-[var(--ink-muted)] mt-0.5">
            点击曲线节点可定位对应场景卡片；绿标代表终结价值为正（+），绛红代表终结价值为负（-）。
          </p>
        </div>
        <div className="flex items-center gap-4 text-xs text-[var(--ink-muted)]">
          <span className="inline-flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-[var(--accent-verified)] inline-block" /> 终结 +
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-[var(--accent-signal)] inline-block" /> 终结 -
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full border-2 border-[var(--accent-primary)] inline-block" /> 当前选中
          </span>
        </div>
      </div>

      <svg viewBox={`0 0 ${w} ${h}`} className="w-full h-auto overflow-visible" role="img" aria-label="叙事张力曲线">
        {[2, 5, 8, 10].map((val) => {
          const y = padTop + innerH * (1 - (val - 1) / 9);
          return (
            <g key={val}>
              <line x1={padX} x2={w - padX} y1={y} y2={y} stroke="#E4EAF0" strokeDasharray="3 4" />
              <text x={padX - 10} y={y + 4} textAnchor="end" fill="#768595" fontSize="11">
                {val}
              </text>
            </g>
          );
        })}

        <path d={areaPath} fill="rgba(29, 78, 137, 0.08)" />
        <path d={linePath} fill="none" stroke="var(--accent-primary)" strokeWidth="2.2" />

        {points.map(({ scene, x, y }) => {
          const isSelected = scene.id === selectedSceneId;
          const fillColor = scene.value_end === '+' ? 'var(--accent-verified)' : 'var(--accent-signal)';
          const flatValue = scene.value_start === scene.value_end;
          return (
            <g
              key={scene.id}
              onClick={() => onSelectScene(scene.id)}
              className="cursor-pointer"
            >
              {isSelected && (
                <circle cx={x} cy={y} r={11} fill="none" stroke="var(--accent-primary)" strokeWidth="2" />
              )}
              <circle
                cx={x}
                cy={y}
                r={flatValue ? 7 : 6}
                fill={fillColor}
                stroke="#FFFFFF"
                strokeWidth="2"
              />
              <text x={x} y={y - 13} textAnchor="middle" fill="#18212D" fontSize="11" fontWeight="600">
                {scene.value_start}→{scene.value_end}
              </text>
              <text x={x} y={h - padBottom + 18} textAnchor="middle" fill="#526071" fontSize="11">
                第{scene.discourse_order}场
              </text>
              <text x={x} y={h - padBottom + 33} textAnchor="middle" fill="#7D8C9C" fontSize="10">
                Tier {scene.scene_tier}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}
