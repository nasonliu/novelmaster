import { useEffect, useRef, useState } from 'react';
import {
  GitBranch,
  Plus,
  Link2,
  Trash2,
  Check,
  ZoomIn,
  ZoomOut,
  RotateCcw,
  ArrowLeftRight,
  Clapperboard,
  FileText,
  X,
} from 'lucide-react';
import type { ProjectState, SceneCard, WorldlineEdge } from '../types/studio';

interface WorldlineGraphProps {
  project: ProjectState;
  selectedSceneId: string;
  onSelectScene: (sceneId: string) => void;
  onSaveGraph: (cards: SceneCard[], edges: WorldlineEdge[], syncOrderByX?: boolean) => Promise<void>;
  onAddNode: (title: string, strand: string, afterSceneId: string) => Promise<void>;
  onForkBranch: (sourceSceneId: string, idea: string) => Promise<void>;
  onAdoptBranch: (sceneId: string) => Promise<void>;
  onDeleteNode: (sceneId: string) => Promise<void>;
  onExpandChapters: () => Promise<void>;
  expanding?: boolean;
  onEnterTheater: (sceneId: string) => void;
  onGoDeliverables: (sceneId: string) => void;
}

const NODE_W = 224;
const NODE_H = 122;

const EDGE_STYLE: Record<
  WorldlineEdge['edge_type'],
  { color: string; dash: string; label: string }
> = {
  causal: { color: '#E5A93B', dash: '', label: '主线因果' },
  branch: { color: '#E05A72', dash: '7 5', label: 'Nexus分叉' },
  flashback: { color: '#A78BFA', dash: '5 4', label: '倒叙/插叙' },
  foreshadow: { color: '#4CC3A2', dash: '2 5', label: '草蛇灰线' },
};

function ensureCoords(cards: SceneCard[]): SceneCard[] {
  const sacred = cards.filter((c) => (c.worldline_status || 'sacred') === 'sacred');
  const sorted = [...sacred].sort((a, b) => a.discourse_order - b.discourse_order);
  const indexMap = new Map(sorted.map((s, i) => [s.id, i]));
  return cards.map((c, idx) => {
    const x =
      typeof c.graph_x === 'number'
        ? c.graph_x
        : (indexMap.get(c.id) ?? idx) * 290 + 70;
    const strand = c.strand || 'A线';
    const defaultY =
      c.worldline_status === 'branch'
        ? 420
        : strand.includes('合流') || strand.includes('A/B')
          ? 210
          : strand.includes('B')
            ? 340
            : 80;
    const y = typeof c.graph_y === 'number' ? c.graph_y : defaultY;
    return { ...c, graph_x: x, graph_y: y };
  });
}

export function WorldlineGraph({
  project,
  selectedSceneId,
  onSelectScene,
  onSaveGraph,
  onAddNode,
  onForkBranch,
  onAdoptBranch,
  onDeleteNode,
  onExpandChapters,
  expanding = false,
  onEnterTheater,
  onGoDeliverables,
}: WorldlineGraphProps) {
  const [nodes, setNodes] = useState<SceneCard[]>(() => ensureCoords(project.scene_cards));
  const [edges, setEdges] = useState<WorldlineEdge[]>(project.worldline_edges || []);
  const [zoom, setZoom] = useState(0.92);
  const [pan, setPan] = useState({ x: 24, y: 20 });
  const [linkMode, setLinkMode] = useState<WorldlineEdge['edge_type'] | null>(null);
  const [linkSource, setLinkSource] = useState<string | null>(null);
  const [forkOpen, setForkOpen] = useState(false);
  const [forkIdea, setForkIdea] = useState('');
  const [newNodeOpen, setNewNodeOpen] = useState(false);
  const [newNodeTitle, setNewNodeTitle] = useState('');
  const [newNodeStrand, setNewNodeStrand] = useState('A线');
  const [draft, setDraft] = useState<SceneCard | null>(null);
  const [saving, setSaving] = useState(false);

  const nodesRef = useRef(nodes);
  nodesRef.current = nodes;
  const edgesRef = useRef(edges);
  edgesRef.current = edges;

  const dragRef = useRef<
    | { kind: 'node'; id: string; startX: number; startY: number; origX: number; origY: number }
    | { kind: 'pan'; startX: number; startY: number; origPanX: number; origPanY: number }
    | null
  >(null);

  useEffect(() => {
    setNodes(ensureCoords(project.scene_cards));
    setEdges(project.worldline_edges || []);
  }, [project.scene_cards, project.worldline_edges]);

  const activeNode = nodes.find((n) => n.id === selectedSceneId) || nodes[0] || null;
  useEffect(() => {
    setDraft(activeNode ? { ...activeNode } : null);
  }, [activeNode?.id, activeNode?.title, activeNode?.value_start, activeNode?.value_end, activeNode?.tension_score, activeNode?.worldline_status]);

  const charMap = new Map(project.characters.map((c) => [c.id, c.name]));

  const onNodePointerDown = (e: React.PointerEvent, node: SceneCard) => {
    e.stopPropagation();
    if (linkMode) {
      if (!linkSource) {
        setLinkSource(node.id);
        return;
      }
      if (linkSource !== node.id) {
        const nextEdge: WorldlineEdge = {
          id: `edge_${Date.now().toString(36)}`,
          source_id: linkSource,
          target_id: node.id,
          edge_type: linkMode,
          label: EDGE_STYLE[linkMode].label,
        };
        const nextEdges = [...edgesRef.current, nextEdge];
        setEdges(nextEdges);
        void onSaveGraph(nodesRef.current, nextEdges, false);
      }
      setLinkSource(null);
      setLinkMode(null);
      return;
    }

    onSelectScene(node.id);
    (e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
    dragRef.current = {
      kind: 'node',
      id: node.id,
      startX: e.clientX,
      startY: e.clientY,
      origX: node.graph_x ?? 80,
      origY: node.graph_y ?? 100,
    };
  };

  const onCanvasPointerDown = (e: React.PointerEvent) => {
    if (e.button !== 0) return;
    if (linkMode) {
      setLinkSource(null);
      setLinkMode(null);
      return;
    }
    dragRef.current = {
      kind: 'pan',
      startX: e.clientX,
      startY: e.clientY,
      origPanX: pan.x,
      origPanY: pan.y,
    };
  };

  const onPointerMove = (e: React.PointerEvent) => {
    const drag = dragRef.current;
    if (!drag) return;
    if (drag.kind === 'pan') {
      setPan({
        x: drag.origPanX + (e.clientX - drag.startX),
        y: drag.origPanY + (e.clientY - drag.startY),
      });
      return;
    }
    const dx = (e.clientX - drag.startX) / zoom;
    const dy = (e.clientY - drag.startY) / zoom;
    setNodes((prev) =>
      prev.map((n) =>
        n.id === drag.id ? { ...n, graph_x: Math.round(drag.origX + dx), graph_y: Math.round(drag.origY + dy) } : n,
      ),
    );
  };

  const onPointerUp = () => {
    const drag = dragRef.current;
    dragRef.current = null;
    if (drag?.kind === 'node') {
      void onSaveGraph(nodesRef.current, edgesRef.current, false);
    }
  };

  const handleDeleteEdge = (edgeId: string) => {
    const nextEdges = edges.filter((e) => e.id !== edgeId);
    setEdges(nextEdges);
    void onSaveGraph(nodes, nextEdges, false);
  };

  const handleSaveDraft = async () => {
    if (!draft) return;
    setSaving(true);
    try {
      const nextNodes = nodes.map((n) => (n.id === draft.id ? { ...draft } : n));
      setNodes(nextNodes);
      await onSaveGraph(nextNodes, edges, false);
    } finally {
      setSaving(false);
    }
  };

  const handleSyncByX = async () => {
    setSaving(true);
    try {
      await onSaveGraph(nodes, edges, true);
    } finally {
      setSaving(false);
    }
  };

  const handleConfirmFork = async () => {
    if (!activeNode) return;
    await onForkBranch(activeNode.id, forkIdea);
    setForkIdea('');
    setForkOpen(false);
  };

  const handleConfirmNewNode = async () => {
    if (!newNodeTitle.trim()) return;
    await onAddNode(newNodeTitle.trim(), newNodeStrand, activeNode?.id || '');
    setNewNodeTitle('');
    setNewNodeOpen(false);
  };

  const maxRight = Math.max(1500, ...nodes.map((n) => (n.graph_x ?? 0) + NODE_W + 220));
  const maxBottom = Math.max(660, ...nodes.map((n) => (n.graph_y ?? 0) + NODE_H + 180));
  const nodeMap = new Map(nodes.map((n) => [n.id, n]));

  return (
    <div className="rounded-md border border-[#2B3340] overflow-hidden bg-[#141920] text-[#E6EDF3]">
      {/* Top TVA Monitor Toolbar */}
      <div className="px-4 py-2.5 bg-[#192029] border-b border-[#2B3340] flex items-center justify-between gap-2 flex-wrap">
        <div className="flex items-center gap-2 flex-wrap text-xs">
          <span className="px-2 py-0.5 rounded bg-[#3A2B14] border border-[#8A6421] text-[#F4C46B] font-semibold">
            时间管理局 · 世界线调控台
          </span>
          <button
            type="button"
            onClick={() => setNewNodeOpen((v) => !v)}
            className="inline-flex items-center gap-1 px-2.5 py-1 rounded border border-[#3B4759] bg-[#1F2733] hover:bg-[#273242] cursor-pointer"
          >
            <Plus className="w-3.5 h-3.5" /> 新增剧情节点
          </button>
          <button
            type="button"
            disabled={expanding}
            onClick={onExpandChapters}
            className="inline-flex items-center gap-1 px-2.5 py-1 rounded border border-[#2E6F5E] bg-[#192F29] text-[#7BD1B8] hover:bg-[#204037] cursor-pointer disabled:opacity-50"
          >
            <Plus className="w-3.5 h-3.5" /> {expanding ? '续排中...' : '续排下 4 章'}
          </button>
          <button
            type="button"
            disabled={!activeNode}
            onClick={() => setForkOpen((v) => !v)}
            className="inline-flex items-center gap-1 px-2.5 py-1 rounded border border-[#7D3546] bg-[#2D1A21] text-[#F3B6C3] hover:bg-[#3E222B] cursor-pointer disabled:opacity-40"
          >
            <GitBranch className="w-3.5 h-3.5" /> 开辟分叉线 (Nexus)
          </button>

          <div className="inline-flex items-center gap-1 pl-1 border-l border-[#2E3847]">
            <Link2 className="w-3.5 h-3.5 text-[#8B97A6]" />
            {(['causal', 'foreshadow', 'flashback'] as const).map((et) => (
              <button
                key={et}
                type="button"
                onClick={() => {
                  setLinkMode(linkMode === et ? null : et);
                  setLinkSource(null);
                }}
                className={`px-2 py-1 rounded text-[11px] border cursor-pointer ${
                  linkMode === et
                    ? 'bg-[#1D4E89] border-[#4E89D0] text-white font-medium'
                    : 'border-[#333F50] text-[#9BA7B4] hover:text-white'
                }`}
              >
                {et === 'causal' ? '连因果' : et === 'foreshadow' ? '连伏笔' : '连倒叙'}
              </button>
            ))}
          </div>

          <button
            type="button"
            onClick={handleSyncByX}
            className="inline-flex items-center gap-1 px-2.5 py-1 rounded border border-[#333F50] text-[#C9D3DE] hover:bg-[#232D3B] cursor-pointer"
            title="按节点左右横轴位置自动重排主时间线章序"
          >
            <ArrowLeftRight className="w-3.5 h-3.5" /> 按横轴重排章序
          </button>
        </div>

        <div className="flex items-center gap-1.5 text-xs">
          <button
            type="button"
            onClick={() => setZoom((z) => Math.max(0.65, Number((z - 0.1).toFixed(2))))}
            className="p-1.5 rounded border border-[#333F50] hover:bg-[#232D3B] cursor-pointer"
            title="缩小"
          >
            <ZoomOut className="w-3.5 h-3.5" />
          </button>
          <span className="w-11 text-center text-[11px] text-[#9BA7B4]">{Math.round(zoom * 100)}%</span>
          <button
            type="button"
            onClick={() => setZoom((z) => Math.min(1.3, Number((z + 0.1).toFixed(2))))}
            className="p-1.5 rounded border border-[#333F50] hover:bg-[#232D3B] cursor-pointer"
            title="放大"
          >
            <ZoomIn className="w-3.5 h-3.5" />
          </button>
          <button
            type="button"
            onClick={() => {
              setZoom(0.92);
              setPan({ x: 24, y: 20 });
            }}
            className="p-1.5 rounded border border-[#333F50] hover:bg-[#232D3B] cursor-pointer"
            title="重置视角"
          >
            <RotateCcw className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* Inline quick bars for adding node / forking branch / link hint */}
      {linkMode && (
        <div className="px-4 py-1.5 bg-[#1D2D3D] border-b border-[#2C6BB5] text-xs text-[#B3D4FC]">
          连线模式（{EDGE_STYLE[linkMode].label}）：
          {linkSource ? `已选中起点，请再点击目标节点建立连线` : '请点击起点剧情节点（点击空白处取消）'}
        </div>
      )}
      {newNodeOpen && (
        <div className="px-4 py-2.5 bg-[#1C2430] border-b border-[#2B3340] flex items-center gap-2 flex-wrap text-xs">
          <input
            value={newNodeTitle}
            onChange={(e) => setNewNodeTitle(e.target.value)}
            placeholder="新剧情节点标题（例如：厂房夜探发现私刻工票）"
            className="flex-1 min-w-[220px] px-2.5 py-1.5 rounded bg-[#141920] border border-[#394557] text-[#E6EDF3]"
          />
          <select
            value={newNodeStrand}
            onChange={(e) => setNewNodeStrand(e.target.value)}
            className="px-2 py-1.5 rounded bg-[#141920] border border-[#394557] text-[#E6EDF3]"
          >
            <option value="A线">A线</option>
            <option value="B线">B线</option>
            <option value="A/B合流">A/B合流</option>
          </select>
          <button
            type="button"
            onClick={handleConfirmNewNode}
            className="px-3 py-1.5 rounded bg-[#1D4E89] text-white font-medium cursor-pointer"
          >
            插入当前节点之后
          </button>
          <button type="button" onClick={() => setNewNodeOpen(false)} className="px-2 py-1 text-[#9BA7B4] cursor-pointer">
            取消
          </button>
        </div>
      )}
      {forkOpen && activeNode && (
        <div className="px-4 py-2.5 bg-[#26181E] border-b border-[#6E3040] flex items-center gap-2 flex-wrap text-xs">
          <span className="text-[#F3B6C3] shrink-0">从「{activeNode.title}」开辟分叉：</span>
          <input
            value={forkIdea}
            onChange={(e) => setForkIdea(e.target.value)}
            placeholder="What If... 如果这里角色做出相反抉择会怎样？（可留空自动起草）"
            className="flex-1 min-w-[240px] px-2.5 py-1.5 rounded bg-[#141920] border border-[#6E3040] text-[#E6EDF3]"
          />
          <button
            type="button"
            onClick={handleConfirmFork}
            className="px-3 py-1.5 rounded bg-[#A63A50] text-white font-medium cursor-pointer"
          >
            生成分叉世界线
          </button>
          <button type="button" onClick={() => setForkOpen(false)} className="px-2 py-1 text-[#9BA7B4] cursor-pointer">
            取消
          </button>
        </div>
      )}

      {/* Main split: Graph Canvas + Right Inspector Drawer */}
      <div className="grid lg:grid-cols-12 min-h-[540px]">
        <div
          className="lg:col-span-8 xl:col-span-9 relative overflow-hidden select-none cursor-grab active:cursor-grabbing min-h-[500px]"
          style={{
            backgroundImage:
              'linear-gradient(to right, rgba(255,255,255,0.035) 1px, transparent 1px), linear-gradient(to bottom, rgba(255,255,255,0.035) 1px, transparent 1px)',
            backgroundSize: '28px 28px',
          }}
          onPointerDown={onCanvasPointerDown}
          onPointerMove={onPointerMove}
          onPointerUp={onPointerUp}
          onPointerLeave={onPointerUp}
        >
          <div
            style={{
              width: maxRight,
              height: maxBottom,
              transform: `translate(${pan.x}px, ${pan.y}px) scale(${zoom})`,
              transformOrigin: '0 0',
              position: 'relative',
            }}
          >
            {/* Glowing SVG worldline edges */}
            <svg width={maxRight} height={maxBottom} className="absolute inset-0 pointer-events-none">
              <defs>
                {Object.entries(EDGE_STYLE).map(([type, st]) => (
                  <marker
                    key={type}
                    id={`arrow-${type}`}
                    markerWidth="8"
                    markerHeight="8"
                    refX="7"
                    refY="4"
                    orient="auto"
                  >
                    <path d="M 0 0 L 8 4 L 0 8 z" fill={st.color} />
                  </marker>
                ))}
              </defs>
              {edges.map((edge) => {
                const s = nodeMap.get(edge.source_id);
                const t = nodeMap.get(edge.target_id);
                if (!s || !t) return null;
                const sx = (s.graph_x ?? 0) + NODE_W;
                const sy = (s.graph_y ?? 0) + NODE_H / 2;
                const tx = t.graph_x ?? 0;
                const ty = (t.graph_y ?? 0) + NODE_H / 2;
                const dx = Math.max(70, Math.abs(tx - sx) * 0.45);
                const arcOffset = edge.edge_type === 'flashback' ? -70 : edge.edge_type === 'foreshadow' ? 75 : 0;
                const d = `M ${sx} ${sy} C ${sx + dx} ${sy + arcOffset}, ${tx - dx} ${ty + arcOffset}, ${tx} ${ty}`;
                const st = EDGE_STYLE[edge.edge_type] || EDGE_STYLE.causal;
                const midX = (sx + tx) / 2;
                const midY = (sy + ty) / 2 + arcOffset * 0.65;
                return (
                  <g key={edge.id}>
                    <path
                      d={d}
                      fill="none"
                      stroke={st.color}
                      strokeWidth={edge.edge_type === 'causal' ? 2.5 : 1.8}
                      strokeDasharray={st.dash}
                      opacity={0.9}
                      markerEnd={`url(#arrow-${edge.edge_type})`}
                    />
                    <g
                      className="pointer-events-auto cursor-pointer"
                      onClick={(ev) => {
                        ev.stopPropagation();
                        handleDeleteEdge(edge.id);
                      }}
                    >
                      <rect
                        x={midX - 38}
                        y={midY - 10}
                        width={76}
                        height={20}
                        rx={4}
                        fill="#141920"
                        stroke={st.color}
                        strokeWidth={1}
                        opacity={0.92}
                      />
                      <text
                        x={midX}
                        y={midY + 4}
                        textAnchor="middle"
                        fill={st.color}
                        fontSize={10}
                      >
                        {(edge.label || st.label).slice(0, 6)} ×
                      </text>
                    </g>
                  </g>
                );
              })}
            </svg>

            {/* Draggable Scene Nodes */}
            {nodes.map((node) => {
              const isSelected = node.id === activeNode?.id;
              const isBranch = node.worldline_status === 'branch';
              const isPruned = node.worldline_status === 'pruned';
              const hasDeliverable = Boolean(project.deliverables_by_scene[node.id]?.novel_prose);
              const isLinkStart = linkSource === node.id;

              return (
                <div
                  key={node.id}
                  onPointerDown={(e) => onNodePointerDown(e, node)}
                  style={{
                    left: node.graph_x ?? 80,
                    top: node.graph_y ?? 100,
                    width: NODE_W,
                    height: NODE_H,
                  }}
                  className={`absolute rounded-md p-3 border transition-colors cursor-move flex flex-col justify-between ${
                    isLinkStart
                      ? 'bg-[#1D2D3D] border-2 border-[#58A6FF]'
                      : isSelected
                        ? 'bg-[#1E2733] border-2 border-[#E5A93B]'
                        : isBranch
                          ? 'bg-[#281A21] border-[#A63A50]'
                          : isPruned
                            ? 'bg-[#1A1D22] border-[#39424E] opacity-60'
                            : 'bg-[#1B222C] border-[#334050] hover:border-[#6A7F99]'
                  }`}
                >
                  <div className="flex items-start justify-between gap-1.5">
                    <span className="text-[10px] font-semibold px-1.5 py-0.5 rounded bg-[#27313F] text-[#F4C46B]">
                      {isBranch ? 'Nexus分叉' : isPruned ? '已剪枝' : `第${node.discourse_order}章`}
                    </span>
                    <div className="flex gap-1">
                      {node.outdated && (
                        <span className="text-[10px] px-1.5 py-0.5 rounded bg-[#4D3411] text-[#F4C46B]">待重写</span>
                      )}
                      {hasDeliverable && !node.outdated && (
                        <span className="text-[10px] px-1.5 py-0.5 rounded bg-[#1E3B33] text-[#7BD1B8]">已成稿</span>
                      )}
                    </div>
                  </div>

                  <div className="text-xs font-semibold text-[#F0F5FA] leading-snug line-clamp-2">
                    {node.title}
                  </div>

                  <div className="flex items-center justify-between text-[10px] text-[#9BA7B4]">
                    <span>{charMap.get(node.pov_character_id) || 'POV未定'}</span>
                    <span
                      className={
                        node.value_end === '+' ? 'text-[#7BD1B8] font-semibold' : 'text-[#F18BA0] font-semibold'
                      }
                    >
                      {node.value_start}→{node.value_end} · 张力{node.tension_score}
                    </span>
                  </div>
                </div>
              );
            })}
          </div>

          <div className="absolute bottom-3 left-3 flex flex-wrap gap-2 text-[10px] px-2.5 py-1.5 rounded bg-[#141920]/90 border border-[#2B3340] text-[#9BA7B4] pointer-events-none">
            {Object.entries(EDGE_STYLE).map(([k, st]) => (
              <span key={k} className="inline-flex items-center gap-1">
                <span className="w-3 h-0.5 inline-block" style={{ backgroundColor: st.color }} />
                {st.label}
              </span>
            ))}
            <span>· 拖动节点或背景画布 · 点连线标签可断开</span>
          </div>
        </div>

        {/* Right: TVA Node Inspector */}
        <aside className="lg:col-span-4 xl:col-span-3 border-l border-[#2B3340] bg-[#192029] p-4 flex flex-col gap-3 text-xs overflow-y-auto max-h-[600px]">
          {!draft ? (
            <div className="text-[#8B97A6] py-8 text-center">点击画布中的任意节点进行编辑或开辟分叉。</div>
          ) : (
            <>
              <div className="flex items-center justify-between gap-2 pb-2 border-b border-[#2B3340]">
                <span className="font-semibold text-sm text-[#F4C46B]">节点剧情剪辑台</span>
                <button
                  type="button"
                  onClick={() => onDeleteNode(draft.id)}
                  className="p-1 rounded hover:bg-[#3A1E26] text-[#F18BA0] cursor-pointer"
                  title="删除此节点"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>

              <label className="space-y-1 block">
                <span className="text-[#9BA7B4]">章节 / 节点标题</span>
                <input
                  value={draft.title}
                  onChange={(e) => setDraft({ ...draft, title: e.target.value })}
                  className="w-full px-2.5 py-1.5 rounded bg-[#141920] border border-[#333F50] text-[#E6EDF3]"
                />
              </label>

              <div className="grid grid-cols-2 gap-2">
                <label className="space-y-1 block">
                  <span className="text-[#9BA7B4]">轨道</span>
                  <select
                    value={draft.strand}
                    onChange={(e) => setDraft({ ...draft, strand: e.target.value })}
                    className="w-full px-2 py-1.5 rounded bg-[#141920] border border-[#333F50] text-[#E6EDF3]"
                  >
                    <option value="A线">A线</option>
                    <option value="B线">B线</option>
                    <option value="A/B合流">A/B合流</option>
                    <option value="Nexus分叉">Nexus分叉</option>
                  </select>
                </label>
                <label className="space-y-1 block">
                  <span className="text-[#9BA7B4]">聚焦视角 (POV)</span>
                  <select
                    value={draft.pov_character_id}
                    onChange={(e) => setDraft({ ...draft, pov_character_id: e.target.value })}
                    className="w-full px-2 py-1.5 rounded bg-[#141920] border border-[#333F50] text-[#E6EDF3]"
                  >
                    {project.characters.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.name}
                      </option>
                    ))}
                  </select>
                </label>
              </div>

              <div className="grid grid-cols-2 gap-2">
                <label className="space-y-1 block">
                  <span className="text-[#9BA7B4]">麦基价值翻转</span>
                  <div className="flex gap-1 items-center">
                    <select
                      value={draft.value_start}
                      onChange={(e) => setDraft({ ...draft, value_start: e.target.value as '+' | '-' })}
                      className="flex-1 px-2 py-1 rounded bg-[#141920] border border-[#333F50] text-[#E6EDF3]"
                    >
                      <option value="+">+</option>
                      <option value="-">-</option>
                    </select>
                    <span className="text-[#9BA7B4]">→</span>
                    <select
                      value={draft.value_end}
                      onChange={(e) => setDraft({ ...draft, value_end: e.target.value as '+' | '-' })}
                      className="flex-1 px-2 py-1 rounded bg-[#141920] border border-[#333F50] text-[#E6EDF3]"
                    >
                      <option value="+">+</option>
                      <option value="-">-</option>
                    </select>
                  </div>
                </label>
                <label className="space-y-1 block">
                  <span className="text-[#9BA7B4]">张力分 ({draft.tension_score}/10)</span>
                  <input
                    type="range"
                    min={1}
                    max={10}
                    value={draft.tension_score}
                    onChange={(e) => setDraft({ ...draft, tension_score: Number(e.target.value) })}
                    className="w-full mt-2"
                  />
                </label>
              </div>

              <label className="space-y-1 block">
                <span className="text-[#9BA7B4]">规定情境（随时改剧情）</span>
                <textarea
                  rows={3}
                  value={draft.given_circumstances}
                  onChange={(e) => setDraft({ ...draft, given_circumstances: e.target.value })}
                  className="w-full px-2.5 py-1.5 rounded bg-[#141920] border border-[#333F50] text-[#E6EDF3] leading-relaxed"
                />
              </label>

              <label className="space-y-1 block">
                <span className="text-[#9BA7B4]">冲突导火索</span>
                <textarea
                  rows={2}
                  value={draft.inciting_pressure}
                  onChange={(e) => setDraft({ ...draft, inciting_pressure: e.target.value })}
                  className="w-full px-2.5 py-1.5 rounded bg-[#141920] border border-[#333F50] text-[#E6EDF3] leading-relaxed"
                />
              </label>

              <button
                type="button"
                disabled={saving}
                onClick={handleSaveDraft}
                className="w-full inline-flex items-center justify-center gap-1.5 py-2 rounded bg-[#E5A93B] hover:bg-[#F0B64D] text-[#141920] font-semibold cursor-pointer"
              >
                <Check className="w-3.5 h-3.5" />
                {saving ? '保存中...' : '保存节点剧情修改'}
              </button>

              {draft.worldline_status === 'branch' && (
                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={() => onAdoptBranch(draft.id)}
                    className="flex-1 py-1.5 rounded bg-[#2E6F5E] hover:bg-[#37826E] text-white font-medium cursor-pointer"
                  >
                    采纳为主时间线
                  </button>
                  <button
                    type="button"
                    onClick={() => onDeleteNode(draft.id)}
                    className="px-3 py-1.5 rounded bg-[#3A1E26] text-[#F18BA0] cursor-pointer inline-flex items-center gap-1"
                  >
                    <X className="w-3.5 h-3.5" /> 剪枝
                  </button>
                </div>
              )}

              <div className="pt-2 border-t border-[#2B3340] space-y-2 mt-auto">
                <button
                  type="button"
                  onClick={() => onEnterTheater(draft.id)}
                  className="w-full inline-flex items-center justify-center gap-1.5 py-2 rounded bg-[#1D4E89] hover:bg-[#245DA0] text-white font-medium cursor-pointer"
                >
                  <Clapperboard className="w-3.5 h-3.5" /> 进入盲盒剧场拍这场
                </button>
                <button
                  type="button"
                  onClick={() => onGoDeliverables(draft.id)}
                  className="w-full inline-flex items-center justify-center gap-1.5 py-2 rounded border border-[#3B4759] text-[#C9D3DE] hover:bg-[#232D3B] font-medium cursor-pointer"
                >
                  <FileText className="w-3.5 h-3.5" /> 去生成本章试读 / 分镜
                </button>
              </div>
            </>
          )}
        </aside>
      </div>
    </div>
  );
}
