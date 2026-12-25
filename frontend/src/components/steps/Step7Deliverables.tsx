import { useEffect, useRef, useState } from 'react';
import {
  FileText,
  Clapperboard,
  ImageIcon,
  Film,
  Sparkles,
  Download,
  Loader2,
  Wand2,
  Copy,
  Check,
  Lock,
  Unlock,
  GitBranch,
  Edit3,
  BookOpen,
  ShieldCheck,
  ShieldAlert,
  History,
  RotateCcw,
  Terminal,
  AlertTriangle,
  ScanSearch,
  Sparkle,
} from 'lucide-react';
import { api } from '../../lib/api';
import type {
  AntiSlopReport,
  CharacterChapterState,
  ForeshadowingAlert,
  OutputMode,
  PresetsResponse,
  ProjectState,
  ProseStyleProfile,
} from '../../types/studio';
import { PromptCopyCard } from '../PromptCopyCard';
import { ProseDiffView } from '../ProseDiffView';

interface Step7Props {
  project: ProjectState;
  presets: PresetsResponse;
  selectedSceneId: string;
  onSelectScene: (sceneId: string) => void;
  onUpdateProject: (p: ProjectState) => void;
  onGoStep: (step: number) => void;
  onNotify: (msg: string, tone?: 'ok' | 'err') => void;
}

export function Step7Deliverables({
  project,
  presets,
  selectedSceneId,
  onSelectScene,
  onUpdateProject,
  onGoStep,
  onNotify,
}: Step7Props) {
  const [tab, setTab] = useState<'novel' | 'screenplay' | 'concepts' | 'storyboard'>('novel');
  const [generating, setGenerating] = useState(false);
  const [reviewing, setReviewing] = useState(false);
  const [patching, setPatching] = useState(false);
  const [copiedScript, setCopiedScript] = useState(false);
  const [styleDraft, setStyleDraft] = useState<ProseStyleProfile>({
    preset_id: project.prose_style_profile?.preset_id || 'era_vernacular',
    sentence_rhythm: project.prose_style_profile?.sentence_rhythm ?? 50,
    sensory_density: project.prose_style_profile?.sensory_density ?? 70,
    dialogue_ratio: project.prose_style_profile?.dialogue_ratio ?? 48,
    environment_depth: project.prose_style_profile?.environment_depth ?? 78,
    object_texture: project.prose_style_profile?.object_texture ?? 78,
    era_atmosphere: project.prose_style_profile?.era_atmosphere ?? 80,
    psychology_depth: project.prose_style_profile?.psychology_depth ?? 68,
    custom_notes: project.prose_style_profile?.custom_notes || '',
    locked: Boolean(project.prose_style_profile?.locked),
    calibrated_scene_id: project.prose_style_profile?.calibrated_scene_id || '',
    style_anchor_excerpt: project.prose_style_profile?.style_anchor_excerpt || '',
  });
  const [styleCategory, setStyleCategory] = useState<string>('全部');
  const [expanding, setExpanding] = useState(false);
  const [styleNoteInput, setStyleNoteInput] = useState('');

  // v2: Sample style imitation & red/black lists
  const [showSamplePanel, setShowSamplePanel] = useState(false);
  const [sampleTitle, setSampleTitle] = useState('');
  const [sampleText, setSampleText] = useState('');
  const [analyzingSample, setAnalyzingSample] = useState(false);
  const [bannedInput, setBannedInput] = useState('');
  const [motifInput, setMotifInput] = useState('');

  // v2: Manual editor, selection rewrite, diff lock & snapshots
  const [editorMode, setEditorMode] = useState<'read' | 'edit'>('read');
  const [manualProse, setManualProse] = useState('');
  const [manualScript, setManualScript] = useState('');
  const [savingManual, setSavingManual] = useState(false);
  const [selectedSpan, setSelectedSpan] = useState('');
  const [rewriteMode, setRewriteMode] = useState<'environment' | 'objects' | 'psychology' | 'anti_slop' | 'custom'>('anti_slop');
  const [rewriteNote, setRewriteNote] = useState('');
  const [rewritingSpan, setRewritingSpan] = useState(false);
  const [resolvingCandidate, setResolvingCandidate] = useState(false);
  const [showRevisions, setShowRevisions] = useState(false);
  const proseAreaRef = useRef<HTMLTextAreaElement | null>(null);

  // v2: Anti-slop scanner & continuity ledger
  const [slopReport, setSlopReport] = useState<AntiSlopReport | null>(null);
  const [scanningSlop, setScanningSlop] = useState(false);
  const [cleaningSlop, setCleaningSlop] = useState(false);
  const [continuityAlerts, setContinuityAlerts] = useState<ForeshadowingAlert[]>([]);
  const [extractingContinuity, setExtractingContinuity] = useState(false);
  const [showMcpModal, setShowMcpModal] = useState(false);
  const [copiedMcpKey, setCopiedMcpKey] = useState('');

  const chapterTargetWords = project.book_length?.chapter_word_target || 3000;
  const styleCategories = ['全部', '写实与年代', '古典与东方', '现代与深度', '影视与强节奏'];
  const visibleProseStyles =
    styleCategory === '全部'
      ? presets.prose_styles
      : presets.prose_styles.filter((ps) => ps.category === styleCategory);

  const handleSetChapterTarget = async (words: number) => {
    const cur = project.book_length || {
      scale_preset: 'novel_standard' as const,
      target_total_words: 180000,
      planned_chapters: 60,
      batch_chapters: 6,
      chapter_word_target: 3000,
    };
    try {
      const updated = await api.patchProject(project.id, {
        book_length: {
          ...cur,
          chapter_word_target: words,
          target_total_words: cur.planned_chapters * words,
        },
      });
      onUpdateProject(updated);
      onNotify(`单章目标字数已设为 ${words} 字（多段流式接力生成）`);
    } catch (e) {
      onNotify((e as Error).message, 'err');
    }
  };

  const handleExpand = async (focus: 'environment' | 'objects' | 'psychology' | 'full') => {
    if (!activeScene) return;
    setExpanding(true);
    try {
      await api.updateProseStyle(project.id, styleDraft);
      const res = await api.expandChapterProse(project.id, activeScene.id, {
        focus,
        target_words: chapterTargetWords,
      });
      onUpdateProject(res.project);
      onNotify('已完成本章深度扩写');
    } catch (e) {
      onNotify((e as Error).message, 'err');
    } finally {
      setExpanding(false);
    }
  };

  const sortedScenes = [...project.scene_cards]
    .filter((s) => (s.worldline_status || 'sacred') === 'sacred')
    .sort((a, b) => a.discourse_order - b.discourse_order);
  const activeScene = sortedScenes.find((s) => s.id === selectedSceneId) || sortedScenes[0];
  const activeChapterIdx = sortedScenes.findIndex((s) => s.id === activeScene?.id);
  const isChapter1 = activeChapterIdx === 0;
  const deliverable = activeScene ? project.deliverables_by_scene[activeScene.id] : undefined;
  const isStyleLocked = Boolean(project.prose_style_profile?.locked);
  const isManualLocked = Boolean(deliverable?.manual_locked);

  // Keep styleDraft & manual editor buffers synchronized on project / chapter switches
  useEffect(() => {
    const sp = project.prose_style_profile;
    if (!sp) return;
    setStyleDraft({
      preset_id: sp.preset_id || 'era_vernacular',
      sentence_rhythm: sp.sentence_rhythm ?? 50,
      sensory_density: sp.sensory_density ?? 70,
      dialogue_ratio: sp.dialogue_ratio ?? 48,
      environment_depth: sp.environment_depth ?? 78,
      object_texture: sp.object_texture ?? 78,
      era_atmosphere: sp.era_atmosphere ?? 80,
      psychology_depth: sp.psychology_depth ?? 68,
      custom_notes: sp.custom_notes || '',
      locked: Boolean(sp.locked),
      calibrated_scene_id: sp.calibrated_scene_id || '',
      style_anchor_excerpt: sp.style_anchor_excerpt || '',
      banned_phrases: sp.banned_phrases || [],
      preferred_motifs: sp.preferred_motifs || [],
      anti_slop_strictness: sp.anti_slop_strictness ?? 75,
      imitation_summary: sp.imitation_summary || '',
      imitation_rules: sp.imitation_rules || [],
      imitation_sample_title: sp.imitation_sample_title || '',
    });
  }, [project.id, project.prose_style_profile]);

  useEffect(() => {
    setManualProse(deliverable?.novel_prose || '');
    setManualScript(deliverable?.screenplay_text || '');
    setSelectedSpan('');
    setSlopReport(null);
  }, [activeScene?.id, deliverable?.novel_prose, deliverable?.screenplay_text]);

  useEffect(() => {
    if (!activeScene) return;
    api
      .getContinuity(project.id, activeScene.discourse_order)
      .then((res) => setContinuityAlerts(res.foreshadowing_alerts))
      .catch(() => {});
  }, [project.id, activeScene?.id, activeScene?.discourse_order, project.foreshadowing, project.character_states]);

  const handleAnalyzeSample = async () => {
    if (sampleText.trim().length < 60) {
      onNotify('请至少粘贴 60 字以上的样章段落', 'err');
      return;
    }
    setAnalyzingSample(true);
    try {
      const res = await api.analyzeStyleSample(project.id, {
        sample_text: sampleText.trim(),
        sample_title: sampleTitle.trim(),
        apply_to_profile: true,
      });
      onUpdateProject(res.project);
      setStyleDraft(res.project.prose_style_profile);
      setShowSamplePanel(false);
      onNotify('已解析样章文风 DNA、仿写规则与红黑榜');
    } catch (e) {
      onNotify((e as Error).message, 'err');
    } finally {
      setAnalyzingSample(false);
    }
  };

  const addTag = async (kind: 'banned_phrases' | 'preferred_motifs', raw: string) => {
    const val = raw.trim();
    if (!val) return;
    const cur = styleDraft[kind] || [];
    if (cur.includes(val)) return;
    const next = { ...styleDraft, [kind]: [...cur, val] };
    await handleSaveStyle(next);
    if (kind === 'banned_phrases') setBannedInput('');
    else setMotifInput('');
  };

  const removeTag = async (kind: 'banned_phrases' | 'preferred_motifs', val: string) => {
    const next = {
      ...styleDraft,
      [kind]: (styleDraft[kind] || []).filter((x) => x !== val),
    };
    await handleSaveStyle(next);
  };

  const handleSaveManual = async (kind: 'novel' | 'screenplay', lockOverride?: boolean) => {
    if (!activeScene) return;
    setSavingManual(true);
    try {
      const res = await api.saveManualDeliverable(project.id, activeScene.id, {
        novel_prose: kind === 'novel' ? manualProse : undefined,
        screenplay_text: kind === 'screenplay' ? manualScript : undefined,
        manual_locked: lockOverride,
        summary: kind === 'novel' ? '作者手动修订小说正文' : '作者手动修订剧本',
      });
      onUpdateProject(res.project);
      onNotify(kind === 'novel' ? '手动修改已保存并留存旧稿快照' : '剧本修订已保存并留存快照');
    } catch (e) {
      onNotify((e as Error).message, 'err');
    } finally {
      setSavingManual(false);
    }
  };

  const handleToggleManualLock = async () => {
    if (!activeScene || !deliverable) return;
    try {
      const nextLock = !isManualLocked;
      const res = await api.saveManualDeliverable(project.id, activeScene.id, {
        manual_locked: nextLock,
      });
      onUpdateProject(res.project);
      onNotify(
        nextLock
          ? '已开启手写保护锁：AI 扩写与精修将先输出 Diff 候选稿，不直接覆盖原稿'
          : '已关闭手写保护锁',
      );
    } catch (e) {
      onNotify((e as Error).message, 'err');
    }
  };

  const handleCaptureSelection = () => {
    const el = proseAreaRef.current;
    if (!el) return;
    const picked = el.value.slice(el.selectionStart, el.selectionEnd).trim();
    if (picked) setSelectedSpan(picked);
  };

  const handleRewriteSelection = async () => {
    if (!activeScene || !selectedSpan.trim()) {
      onNotify('请先在编辑框中划选（或粘贴）需要局部改写的文本片段', 'err');
      return;
    }
    setRewritingSpan(true);
    try {
      if (manualProse !== (deliverable?.novel_prose || '')) {
        await api.saveManualDeliverable(project.id, activeScene.id, {
          novel_prose: manualProse,
          summary: '局部改写前自动保存手改稿',
        });
      }
      const res = await api.rewriteSelection(project.id, activeScene.id, {
        selected_text: selectedSpan.trim(),
        mode: rewriteMode,
        instruction: rewriteNote.trim(),
      });
      onUpdateProject(res.project);
      onNotify('已生成划词改写 Diff 候选稿，请审阅后决定采纳或放弃');
    } catch (e) {
      onNotify((e as Error).message, 'err');
    } finally {
      setRewritingSpan(false);
    }
  };

  const handleResolveCandidate = async (action: 'accept' | 'reject') => {
    if (!activeScene) return;
    setResolvingCandidate(true);
    try {
      const res = await api.resolveCandidate(project.id, activeScene.id, action);
      onUpdateProject(res.project);
      onNotify(action === 'accept' ? '已采纳候选稿并留存原稿快照' : '已放弃候选稿，保留原稿');
    } catch (e) {
      onNotify((e as Error).message, 'err');
    } finally {
      setResolvingCandidate(false);
    }
  };

  const handleRollback = async (revisionId: string) => {
    if (!activeScene) return;
    try {
      const res = await api.rollbackRevision(project.id, activeScene.id, revisionId);
      onUpdateProject(res.project);
      setShowRevisions(false);
      onNotify('已回滚至所选历史快照');
    } catch (e) {
      onNotify((e as Error).message, 'err');
    }
  };

  const handleScanSlop = async () => {
    if (!activeScene) return;
    setScanningSlop(true);
    try {
      const rep = await api.scanAntiSlop(project.id, activeScene.id);
      setSlopReport(rep);
      onNotify(`扫描完成：套话命中 ${rep.total_hits} 处，旧名残留 ${rep.former_name_leaks.length} 项`);
    } catch (e) {
      onNotify((e as Error).message, 'err');
    } finally {
      setScanningSlop(false);
    }
  };

  const handleCleanSlop = async () => {
    if (!activeScene) return;
    setCleaningSlop(true);
    try {
      const res = await api.cleanAntiSlop(project.id, activeScene.id, true);
      onUpdateProject(res.project);
      setSlopReport(res.after_report);
      onNotify('已生成去 AI 味净化候选稿，请在上方 Diff 区对比审阅');
    } catch (e) {
      onNotify((e as Error).message, 'err');
    } finally {
      setCleaningSlop(false);
    }
  };

  const handleExtractContinuity = async () => {
    if (!activeScene) return;
    setExtractingContinuity(true);
    try {
      const res = await api.extractContinuity(project.id, activeScene.id);
      onUpdateProject(res.project);
      setContinuityAlerts(res.foreshadowing_alerts);
      onNotify(
        `已提取 ${res.extracted_states.length} 条人物状态快照，更新 ${res.foreshadowing_updates.length} 条伏笔`,
      );
    } catch (e) {
      onNotify((e as Error).message, 'err');
    } finally {
      setExtractingContinuity(false);
    }
  };

  const copyMcp = async (key: string, text: string) => {
    await navigator.clipboard.writeText(text).catch(() => {});
    setCopiedMcpKey(key);
    setTimeout(() => setCopiedMcpKey(''), 1500);
  };

  const chapterStates: CharacterChapterState[] = (project.character_states || []).filter(
    (st) => st.scene_id === activeScene?.id || st.chapter_order === activeScene?.discourse_order,
  );
  const urgentAlerts = continuityAlerts.filter(
    (a) => a.alert_level === 'overdue' || a.alert_level === 'due_now' || a.alert_level === 'upcoming',
  );

  const handleSaveStyle = async (next: ProseStyleProfile) => {
    setStyleDraft(next);
    try {
      const res = await api.updateProseStyle(project.id, next);
      onUpdateProject(res.project);
    } catch (e) {
      onNotify((e as Error).message, 'err');
    }
  };

  const handleLockStyle = async () => {
    if (!activeScene) return;
    try {
      const res = await api.lockProseStyle(project.id, activeScene.id);
      onUpdateProject(res.project);
      setStyleDraft(res.project.prose_style_profile);
      onNotify('已锁定全书文风 DNA！后续逐章生成将延续本章语感与节奏');
    } catch (e) {
      onNotify((e as Error).message, 'err');
    }
  };

  const handleUnlockStyle = async () => {
    try {
      const res = await api.unlockProseStyle(project.id);
      onUpdateProject(res.project);
      setStyleDraft(res.project.prose_style_profile);
      onNotify('已解锁文风 DNA，可重新微调第一章文风');
    } catch (e) {
      onNotify((e as Error).message, 'err');
    }
  };

  const handleGenerate = async (modes?: OutputMode[]) => {
    if (!activeScene) {
      onNotify('请先在第 5 步生成场景卡片', 'err');
      return;
    }
    setGenerating(true);
    try {
      await api.updateProseStyle(project.id, styleDraft);
      const res = await api.generateDeliverables(project.id, activeScene.id, modes, styleNoteInput);
      onUpdateProject(res.project);
      setStyleDraft(res.project.prose_style_profile);
      setStyleNoteInput('');
      onNotify(
        modes?.length === 1 && modes[0] === 'novel'
          ? `已生成「${activeScene.title}」小说试读章节，可审阅文风后再决定是否锁定`
          : `已生成「${activeScene.title}」成品（仅本章，不一次性生成整本）`,
      );
    } catch (e) {
      onNotify((e as Error).message, 'err');
    } finally {
      setGenerating(false);
    }
  };

  const handleReview = async () => {
    if (!activeScene) return;
    setReviewing(true);
    try {
      const res = await api.criticsReview(project.id, activeScene.id);
      onUpdateProject(res.project);
      onNotify('文学批评评审团已完成四维诊断');
    } catch (e) {
      onNotify((e as Error).message, 'err');
    } finally {
      setReviewing(false);
    }
  };

  const handlePatch = async () => {
    if (!activeScene) return;
    setPatching(true);
    try {
      const res = await api.criticsPatch(project.id, activeScene.id);
      onUpdateProject(res.project);
      onNotify('已按批评院建议完成定向精修');
    } catch (e) {
      onNotify((e as Error).message, 'err');
    } finally {
      setPatching(false);
    }
  };

  const copyPlain = async (text: string) => {
    await navigator.clipboard.writeText(text).catch(() => {});
    setCopiedScript(true);
    setTimeout(() => setCopiedScript(false), 1600);
  };

  return (
    <div className="max-w-7xl mx-auto p-6 space-y-5">
      <div className="flex items-start justify-between gap-4 flex-wrap">
        <div>
          <h1 className="font-literary text-2xl font-bold">成稿阅览与 AI 漫剧分镜生产车间</h1>
          <p className="text-sm text-[var(--ink-muted)] mt-1">
            一鱼三吃：同一场戏同步输出小说正文、标准剧本、概念图资产库以及可直接投喂 AI 生成漫剧的分镜生图/图生视频提示词。
          </p>
        </div>

        <div className="flex items-center gap-2 flex-wrap">
          <button
            type="button"
            onClick={() => onGoStep(5)}
            className="inline-flex items-center gap-1 text-xs px-3 py-2 rounded border border-[var(--border-hairline)] bg-[var(--bg-surface)] hover:bg-[var(--bg-subtle)] cursor-pointer"
          >
            <GitBranch className="w-3.5 h-3.5" /> 返回世界线图谱
          </button>
          <button
            type="button"
            disabled={generating || !activeScene}
            onClick={() => handleGenerate(['novel', 'screenplay', 'comic_drama'])}
            className="inline-flex items-center gap-1.5 text-xs px-4 py-2 rounded bg-[var(--accent-primary)] hover:bg-[var(--accent-primary-hover)] text-white font-medium cursor-pointer disabled:opacity-50"
          >
            {generating ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Sparkles className="w-3.5 h-3.5" />}
            生成本章三态成品
          </button>

          <div className="flex items-center gap-1">
            <a
              href={api.exportUrl(project.id, 'markdown')}
              className="inline-flex items-center gap-1 text-xs px-2.5 py-2 rounded border border-[var(--border-hairline)] bg-[var(--bg-surface)] hover:bg-[var(--bg-subtle)] text-[var(--ink-primary)]"
            >
              <Download className="w-3.5 h-3.5" /> MD全案
            </a>
            <a
              href={api.exportUrl(project.id, 'storyboard_csv')}
              className="inline-flex items-center gap-1 text-xs px-2.5 py-2 rounded border border-[var(--border-hairline)] bg-[var(--bg-surface)] hover:bg-[var(--bg-subtle)] text-[var(--ink-primary)]"
            >
              <Download className="w-3.5 h-3.5" /> 分镜CSV
            </a>
            <a
              href={api.exportUrl(project.id, 'json')}
              className="inline-flex items-center gap-1 text-xs px-2.5 py-2 rounded border border-[var(--border-hairline)] bg-[var(--bg-surface)] hover:bg-[var(--bg-subtle)] text-[var(--ink-primary)]"
            >
              <Download className="w-3.5 h-3.5" /> JSON
            </a>
            <a
              href={api.exportUrl(project.id, 'av_handoff', activeScene?.id)}
              className="inline-flex items-center gap-1 text-xs px-2.5 py-2 rounded border border-[var(--accent-verified)] bg-[var(--accent-verified-soft)] text-[var(--accent-verified)] font-medium hover:opacity-90"
            >
              <Download className="w-3.5 h-3.5" /> AV 交接包
            </a>
            <button
              type="button"
              onClick={() => setShowMcpModal(true)}
              className="inline-flex items-center gap-1 text-xs px-2.5 py-2 rounded border border-[var(--border-hairline)] bg-[var(--bg-stage)] text-white hover:opacity-90 cursor-pointer"
            >
              <Terminal className="w-3.5 h-3.5" /> MCP 接入
            </button>
          </div>
        </div>
      </div>

      {/* Chapter-by-chapter Rail (never dumps whole novel at once) */}
      {sortedScenes.length > 0 && (
        <div className="bg-[var(--bg-surface)] border border-[var(--border-hairline)] rounded-md p-3 space-y-2">
          <div className="flex items-center justify-between gap-2 text-xs flex-wrap">
            <span className="font-semibold text-[var(--ink-primary)]">
              逐章推进轨（先试读第 1 章定调文风，满意锁定后再逐章续写）
            </span>
            <span
              className={`inline-flex items-center gap-1 px-2 py-0.5 rounded font-medium ${
                isStyleLocked
                  ? 'bg-[var(--accent-verified-soft)] text-[var(--accent-verified)]'
                  : 'bg-[#FBF3E4] text-[#8B5E12]'
              }`}
            >
              {isStyleLocked ? <Lock className="w-3 h-3" /> : <Unlock className="w-3 h-3" />}
              {isStyleLocked ? '全书文风 DNA 已锁定' : '文风定调中（第 1 章试读门）'}
            </span>
          </div>
          <div className="flex gap-2 overflow-x-auto pb-1">
            {sortedScenes.map((sc, idx) => {
              const isCur = sc.id === activeScene?.id;
              const hasProse = Boolean(project.deliverables_by_scene[sc.id]?.novel_prose);
              const isCalibrated = project.prose_style_profile?.calibrated_scene_id === sc.id && isStyleLocked;
              return (
                <button
                  key={sc.id}
                  type="button"
                  onClick={() => onSelectScene(sc.id)}
                  className={`px-3 py-1.5 rounded border text-xs whitespace-nowrap cursor-pointer flex items-center gap-1.5 ${
                    isCur
                      ? 'selected-stamp border-[var(--accent-primary)] font-semibold'
                      : 'border-[var(--border-hairline)] bg-[var(--bg-canvas)] hover:bg-[var(--bg-subtle)]'
                  }`}
                >
                  <span>第 {idx + 1} 章{idx === 0 ? ' · 定调' : ''}</span>
                  <span
                    className={`text-[10px] px-1.5 py-0.5 rounded ${
                      sc.outdated
                        ? 'bg-[#FBF3E4] text-[#8B5E12]'
                        : isCalibrated
                          ? 'bg-[var(--accent-verified-soft)] text-[var(--accent-verified)]'
                          : hasProse
                            ? 'bg-[var(--accent-primary-soft)] text-[var(--accent-primary)]'
                            : 'bg-[var(--bg-subtle)] text-[var(--ink-muted)]'
                    }`}
                  >
                    {sc.outdated ? '待重写' : isCalibrated ? '已锁定' : hasProse ? '已成稿' : '待生成'}
                  </span>
                </button>
              );
            })}
          </div>
        </div>
      )}

      {/* 4 Tabs */}
      <div className="flex gap-2 border-b border-[var(--border-hairline)] overflow-x-auto">
        {[
          { id: 'novel' as const, label: '小说正文与批评院', icon: FileText },
          { id: 'screenplay' as const, label: '标准剧本', icon: Clapperboard },
          { id: 'concepts' as const, label: '概念图资产库（人物/场景/道具）', icon: ImageIcon },
          { id: 'storyboard' as const, label: 'AI 漫剧分镜车间', icon: Film },
        ].map((item) => {
          const Icon = item.icon;
          const active = tab === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => setTab(item.id)}
              className={`inline-flex items-center gap-1.5 px-4 py-2.5 text-xs font-medium border-b-2 whitespace-nowrap cursor-pointer ${
                active
                  ? 'border-[var(--accent-primary)] text-[var(--accent-primary)]'
                  : 'border-transparent text-[var(--ink-muted)] hover:text-[var(--ink-primary)]'
              }`}
            >
              <Icon className="w-3.5 h-3.5" />
              {item.label}
            </button>
          );
        })}
      </div>

      {/* Tab 1: Novel + Voice Calibration Gate + Critics */}
      {tab === 'novel' && (
        <div className="space-y-4">
          {!isChapter1 && !isStyleLocked && sortedScenes[0] && (
            <div className="p-3 rounded border border-[#D7B983] bg-[#FBF3E4] text-xs text-[#7A5412] flex items-center justify-between gap-3 flex-wrap">
              <span>建议先完成第 1 章试读并锁定全书文风 DNA，再逐章生成后续章节，以确保全书语感一致。</span>
              <button
                type="button"
                onClick={() => onSelectScene(sortedScenes[0].id)}
                className="px-2.5 py-1 rounded bg-white border border-[#D7B983] font-medium cursor-pointer"
              >
                切回第 1 章试读定调
              </button>
            </div>
          )}

          {/* Prose Style & Rich Description Calibration Console */}
          <div className="bg-[var(--bg-surface)] border border-[var(--border-hairline)] rounded-md p-4 space-y-4">
            <div className="flex items-start justify-between gap-3 flex-wrap">
              <div>
                <h3 className="text-sm font-semibold">文风、篇幅与描写浓度定调控制台（12 种流派）</h3>
                <p className="text-xs text-[var(--ink-muted)] mt-0.5">
                  长篇小说采用独立纯文本多段接力流式生成（≥1,800 字自动拆段），彻底摆脱 500 字梗概感。
                </p>
              </div>
              <div className="flex items-center gap-2 flex-wrap">
                <button
                  type="button"
                  onClick={() => setShowSamplePanel((v) => !v)}
                  className="inline-flex items-center gap-1 text-xs px-3 py-1.5 rounded border border-[var(--accent-primary)] text-[var(--accent-primary)] hover:bg-[var(--accent-primary-soft)] font-medium cursor-pointer"
                >
                  <Sparkle className="w-3.5 h-3.5" /> 样章拆书仿写
                </button>
                <button
                  type="button"
                  disabled={generating || expanding || !activeScene}
                  onClick={() => handleGenerate(['novel'])}
                  className="inline-flex items-center gap-1.5 text-xs px-3 py-1.5 rounded bg-[var(--accent-primary)] hover:bg-[var(--accent-primary-hover)] text-white font-medium cursor-pointer disabled:opacity-50"
                >
                  {generating ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Sparkles className="w-3.5 h-3.5" />}
                  按目标字数生成/重写本章
                </button>
                {isStyleLocked ? (
                  <button
                    type="button"
                    onClick={handleUnlockStyle}
                    className="inline-flex items-center gap-1 text-xs px-3 py-1.5 rounded border border-[var(--border-hairline)] text-[var(--ink-primary)] hover:bg-[var(--bg-subtle)] cursor-pointer"
                  >
                    <Unlock className="w-3.5 h-3.5" /> 解锁重调文风
                  </button>
                ) : (
                  <button
                    type="button"
                    disabled={!deliverable?.novel_prose}
                    onClick={handleLockStyle}
                    className="inline-flex items-center gap-1 text-xs px-3 py-1.5 rounded bg-[var(--accent-verified)] hover:opacity-90 text-white font-medium cursor-pointer disabled:opacity-40"
                  >
                    <Lock className="w-3.5 h-3.5" /> 满意，锁定本书文风 DNA
                  </button>
                )}
              </div>
            </div>

            {/* Chapter Word Target Bar */}
            <div className="flex items-center justify-between gap-2 flex-wrap p-2.5 rounded bg-[var(--bg-canvas)] border border-[var(--border-hairline)] text-xs">
              <div className="flex items-center gap-1.5 flex-wrap">
                <span className="font-medium text-[var(--ink-primary)]">单章目标字数：</span>
                {[1500, 2500, 3000, 4000, 5000].map((w) => (
                  <button
                    key={w}
                    type="button"
                    onClick={() => handleSetChapterTarget(w)}
                    className={`px-2 py-0.5 rounded border cursor-pointer ${
                      chapterTargetWords === w
                        ? 'bg-[var(--accent-primary)] border-[var(--accent-primary)] text-white font-medium'
                        : 'bg-[var(--bg-surface)] border-[var(--border-hairline)] hover:bg-[var(--bg-subtle)]'
                    }`}
                  >
                    {w} 字
                  </button>
                ))}
              </div>
              <span className="text-[var(--ink-muted)]">
                当前本章 <strong className="text-[var(--ink-primary)]">{deliverable?.novel_word_count || 0}</strong> 字 / 目标{' '}
                <strong className="text-[var(--accent-primary)]">{chapterTargetWords}</strong> 字
                {chapterTargetWords > 3800 ? '（3段接力）' : chapterTargetWords > 1800 ? '（2段接力）' : '（单段直出）'}
              </span>
            </div>

            {/* 12 Categorized Prose Styles */}
            <div className="space-y-2.5">
              <div className="flex gap-1.5 flex-wrap text-xs">
                {styleCategories.map((cat) => (
                  <button
                    key={cat}
                    type="button"
                    onClick={() => setStyleCategory(cat)}
                    className={`px-2.5 py-1 rounded border cursor-pointer ${
                      styleCategory === cat
                        ? 'bg-[var(--bg-stage)] border-[var(--bg-stage)] text-white font-medium'
                        : 'border-[var(--border-hairline)] bg-[var(--bg-canvas)] text-[var(--ink-muted)] hover:bg-[var(--bg-subtle)]'
                    }`}
                  >
                    {cat}
                  </button>
                ))}
              </div>
              <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-2 max-h-[250px] overflow-y-auto pr-1">
                {visibleProseStyles.map((ps) => {
                  const active = styleDraft.preset_id === ps.id;
                  return (
                    <button
                      key={ps.id}
                      type="button"
                      disabled={isStyleLocked}
                      onClick={() => handleSaveStyle({ ...styleDraft, preset_id: ps.id })}
                      className={`text-left p-2.5 rounded border text-xs cursor-pointer disabled:opacity-60 ${
                        active
                          ? 'selected-stamp border-[var(--accent-primary)]'
                          : 'border-[var(--border-hairline)] hover:bg-[var(--bg-canvas)]'
                      }`}
                    >
                      <div className="flex items-center justify-between gap-1">
                        <span className="font-semibold">{ps.name}</span>
                        {ps.category && (
                          <span className="text-[10px] text-[var(--ink-muted)] shrink-0">{ps.category}</span>
                        )}
                      </div>
                      {ps.reference_flavor && (
                        <div className="text-[10px] text-[var(--accent-primary)] mt-0.5">{ps.reference_flavor}</div>
                      )}
                      <div className="text-[11px] text-[var(--ink-muted)] mt-1 line-clamp-2 leading-relaxed">
                        {ps.desc}
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>

            {/* 6-Dimensional Descriptive & Rhythm Sliders */}
            <div className="grid md:grid-cols-3 gap-x-5 gap-y-3 text-xs pt-2 border-t border-[var(--border-hairline)]">
              {[
                { key: 'environment_depth' as const, label: '环境与空间铺陈', left: '点到为止', right: '纵深饱满' },
                { key: 'object_texture' as const, label: '器物与行业质感', left: '简洁带过', right: '精密肌理' },
                { key: 'era_atmosphere' as const, label: '时代背景与群像烟火', left: '聚焦核心', right: '社会全景' },
                { key: 'psychology_depth' as const, label: '心理层次与潜台词', left: '纯外化白描', right: '内心折返' },
                { key: 'sentence_rhythm' as const, label: '句式节奏', left: '短句冷切', right: '绵长复句' },
                { key: 'dialogue_ratio' as const, label: '对白占比', left: '叙述描写主导', right: '对白驱动' },
              ].map((sl) => (
                <div key={sl.key}>
                  <div className="flex justify-between text-[11px] mb-1">
                    <span className="font-medium text-[var(--ink-primary)]">{sl.label}</span>
                    <span className="text-[var(--accent-primary)]">{styleDraft[sl.key]}</span>
                  </div>
                  <input
                    type="range"
                    min={0}
                    max={100}
                    disabled={isStyleLocked}
                    value={styleDraft[sl.key]}
                    onChange={(e) => setStyleDraft({ ...styleDraft, [sl.key]: Number(e.target.value) })}
                    onMouseUp={() => void handleSaveStyle(styleDraft)}
                    onTouchEnd={() => void handleSaveStyle(styleDraft)}
                    className="w-full"
                  />
                  <div className="flex justify-between text-[10px] text-[var(--ink-muted)]">
                    <span>{sl.left}</span>
                    <span>{sl.right}</span>
                  </div>
                </div>
              ))}
            </div>

            <div className="flex items-center gap-2 flex-wrap pt-2 border-t border-[var(--border-hairline)]">
              <input
                value={styleNoteInput}
                onChange={(e) => setStyleNoteInput(e.target.value)}
                placeholder="可选微调备注（如：多写八十年代港口雾气、票证规矩和天津口语质感）"
                className="flex-1 min-w-[260px] px-2.5 py-1.5 rounded border border-[var(--border-hairline)] bg-[var(--bg-canvas)] text-xs"
              />
              {deliverable?.novel_prose && (
                <div className="flex items-center gap-1.5 flex-wrap text-xs">
                  <span className="text-[var(--ink-muted)]">一键扩写：</span>
                  {[
                    { id: 'environment' as const, label: '补环境与氛围' },
                    { id: 'objects' as const, label: '深挖器物与背景' },
                    { id: 'psychology' as const, label: '拉长心理潜台词' },
                    { id: 'full' as const, label: '全面丰满至目标字数' },
                  ].map((btn) => (
                    <button
                      key={btn.id}
                      type="button"
                      disabled={expanding || generating}
                      onClick={() => handleExpand(btn.id)}
                      className="px-2.5 py-1 rounded border border-[var(--accent-primary)] text-[var(--accent-primary)] hover:bg-[var(--accent-primary-soft)] cursor-pointer disabled:opacity-50"
                    >
                      {expanding ? '扩写中...' : btn.label}
                    </button>
                  ))}
                </div>
              )}
            </div>

            {/* Collapsible Sample Style Imitation Panel */}
            {showSamplePanel && (
              <div className="p-3 rounded border border-[var(--accent-primary)] bg-[var(--bg-canvas)] space-y-2.5 text-xs">
                <div className="font-semibold">粘贴 1～3 段名家或自写样章（逆向提取文风 DNA + 红黑榜规则）</div>
                <input
                  value={sampleTitle}
                  onChange={(e) => setSampleTitle(e.target.value)}
                  placeholder="样章来源/标题（可选，如：汪曾祺《受戒》节选）"
                  className="w-full px-2.5 py-1.5 rounded border border-[var(--border-hairline)] bg-[var(--bg-surface)]"
                />
                <textarea
                  rows={4}
                  value={sampleText}
                  onChange={(e) => setSampleText(e.target.value)}
                  placeholder="粘贴不少于 60 字的代表性段落..."
                  className="w-full px-2.5 py-1.5 rounded border border-[var(--border-hairline)] bg-[var(--bg-surface)] leading-relaxed"
                />
                <div className="flex justify-end gap-2">
                  <button
                    type="button"
                    onClick={() => setShowSamplePanel(false)}
                    className="px-3 py-1 rounded border border-[var(--border-hairline)] bg-[var(--bg-surface)] cursor-pointer"
                  >
                    收起
                  </button>
                  <button
                    type="button"
                    disabled={analyzingSample}
                    onClick={handleAnalyzeSample}
                    className="inline-flex items-center gap-1 px-3 py-1 rounded bg-[var(--accent-primary)] text-white font-medium cursor-pointer disabled:opacity-50"
                  >
                    {analyzingSample && <Loader2 className="w-3 h-3 animate-spin" />}
                    解析并应用文风 DNA
                  </button>
                </div>
              </div>
            )}

            {/* Imitation summary + Anti-Slop Red/Black List Tag Editors */}
            <div className="grid md:grid-cols-2 gap-3 pt-2 border-t border-[var(--border-hairline)] text-xs">
              <div className="space-y-1.5">
                <div className="font-medium text-[var(--accent-verified)]">红榜技法/意象（鼓励出现）</div>
                <div className="flex flex-wrap gap-1.5">
                  {(styleDraft.preferred_motifs || []).map((t) => (
                    <span
                      key={t}
                      className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-[var(--accent-verified-soft)] text-[var(--accent-verified)] text-[11px]"
                    >
                      {t}
                      <button type="button" onClick={() => void removeTag('preferred_motifs', t)} className="cursor-pointer opacity-70 hover:opacity-100">×</button>
                    </span>
                  ))}
                </div>
                <div className="flex gap-1.5">
                  <input
                    value={motifInput}
                    onChange={(e) => setMotifInput(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && void addTag('preferred_motifs', motifInput)}
                    placeholder="添加鼓励技法（回车添加）"
                    className="flex-1 px-2 py-1 rounded border border-[var(--border-hairline)] bg-[var(--bg-canvas)] text-[11px]"
                  />
                  <button
                    type="button"
                    onClick={() => void addTag('preferred_motifs', motifInput)}
                    className="px-2 py-1 rounded border border-[var(--border-hairline)] bg-[var(--bg-surface)] cursor-pointer text-[11px]"
                  >
                    添加
                  </button>
                </div>
              </div>
              <div className="space-y-1.5">
                <div className="font-medium text-[var(--accent-signal)]">黑名单套话（生成与扫描自动拦截）</div>
                <div className="flex flex-wrap gap-1.5">
                  {(styleDraft.banned_phrases || []).map((t) => (
                    <span
                      key={t}
                      className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-[var(--accent-signal-soft)] text-[var(--accent-signal)] text-[11px]"
                    >
                      {t}
                      <button type="button" onClick={() => void removeTag('banned_phrases', t)} className="cursor-pointer opacity-70 hover:opacity-100">×</button>
                    </span>
                  ))}
                </div>
                <div className="flex gap-1.5">
                  <input
                    value={bannedInput}
                    onChange={(e) => setBannedInput(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && void addTag('banned_phrases', bannedInput)}
                    placeholder="添加禁用套话（回车添加）"
                    className="flex-1 px-2 py-1 rounded border border-[var(--border-hairline)] bg-[var(--bg-canvas)] text-[11px]"
                  />
                  <button
                    type="button"
                    onClick={() => void addTag('banned_phrases', bannedInput)}
                    className="px-2 py-1 rounded border border-[var(--border-hairline)] bg-[var(--bg-surface)] cursor-pointer text-[11px]"
                  >
                    添加
                  </button>
                </div>
              </div>
            </div>
            {styleDraft.imitation_summary && (
              <div className="text-[11px] text-[var(--ink-muted)] bg-[var(--bg-canvas)] border border-[var(--border-hairline)] rounded px-3 py-2">
                <strong className="text-[var(--ink-primary)]">仿写 DNA：</strong>{styleDraft.imitation_summary}
              </div>
            )}
          </div>

          {/* Pending Candidate Diff Review Panel */}
          {deliverable?.pending_candidate_prose && (
            <ProseDiffView
              label={deliverable.pending_candidate_label || 'AI 候选修改稿'}
              originalProse={deliverable.novel_prose}
              candidateProse={deliverable.pending_candidate_prose}
              busy={resolvingCandidate}
              onAccept={() => void handleResolveCandidate('accept')}
              onReject={() => void handleResolveCandidate('reject')}
            />
          )}

          <div className="grid lg:grid-cols-12 gap-5">
          <div className="lg:col-span-8 bg-[var(--bg-surface)] border border-[var(--border-hairline)] rounded-md p-6">
            {!deliverable?.novel_prose ? (
              <div className="text-center py-12 text-sm text-[var(--ink-muted)]">
                点击「按目标字数生成/重写本章」或「生成本章三态成品」，执笔叙事者将按当前聚焦视角与冰山细节生成小说正文。
              </div>
            ) : (
              <div className="space-y-4">
                <div className="flex items-center justify-between gap-2 pb-3 border-b border-[var(--border-hairline)] flex-wrap">
                  <div className="flex items-center gap-2 flex-wrap">
                    <h2 className="font-literary text-xl font-bold">{activeScene?.title}</h2>
                    <span className="text-xs text-[var(--ink-muted)]">{deliverable.novel_word_count} 字</span>
                    {deliverable.manual_edited && (
                      <span className="text-[10px] px-1.5 py-0.5 rounded bg-[var(--accent-primary-soft)] text-[var(--accent-primary)]">
                        已人工修订
                      </span>
                    )}
                  </div>
                  <div className="flex items-center gap-1.5 flex-wrap text-xs">
                    <button
                      type="button"
                      onClick={() => void handleToggleManualLock()}
                      className={`inline-flex items-center gap-1 px-2.5 py-1 rounded border cursor-pointer ${
                        isManualLocked
                          ? 'bg-[var(--accent-verified-soft)] border-[var(--accent-verified)] text-[var(--accent-verified)] font-medium'
                          : 'border-[var(--border-hairline)] text-[var(--ink-muted)] hover:bg-[var(--bg-subtle)]'
                      }`}
                    >
                      {isManualLocked ? <ShieldCheck className="w-3.5 h-3.5" /> : <ShieldAlert className="w-3.5 h-3.5" />}
                      {isManualLocked ? '手写保护已开启' : '开启手写保护'}
                    </button>
                    <button
                      type="button"
                      onClick={() => setEditorMode(editorMode === 'read' ? 'edit' : 'read')}
                      className={`inline-flex items-center gap-1 px-2.5 py-1 rounded border cursor-pointer ${
                        editorMode === 'edit'
                          ? 'bg-[var(--accent-primary)] border-[var(--accent-primary)] text-white font-medium'
                          : 'border-[var(--border-hairline)] text-[var(--ink-primary)] hover:bg-[var(--bg-subtle)]'
                      }`}
                    >
                      {editorMode === 'edit' ? <BookOpen className="w-3.5 h-3.5" /> : <Edit3 className="w-3.5 h-3.5" />}
                      {editorMode === 'edit' ? '返回阅读排版' : '手动编辑 / 划词改写'}
                    </button>
                    <button
                      type="button"
                      onClick={() => setShowRevisions((v) => !v)}
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded border border-[var(--border-hairline)] text-[var(--ink-muted)] hover:bg-[var(--bg-subtle)] cursor-pointer"
                    >
                      <History className="w-3.5 h-3.5" /> 快照 ({deliverable.revisions?.length || 0})
                    </button>
                  </div>
                </div>

                {showRevisions && (
                  <div className="p-3 rounded bg-[var(--bg-canvas)] border border-[var(--border-hairline)] space-y-2 text-xs max-h-52 overflow-y-auto">
                    {!(deliverable.revisions && deliverable.revisions.length) ? (
                      <div className="text-[var(--ink-muted)]">暂无历史快照；手动修改、AI 改稿或专名全局重构时会自动归档。</div>
                    ) : (
                      deliverable.revisions.map((rev) => (
                        <div key={rev.id} className="flex items-center justify-between gap-2 p-2 rounded bg-[var(--bg-surface)] border border-[var(--border-hairline)]">
                          <div className="min-w-0">
                            <div className="font-medium truncate">{rev.summary}</div>
                            <div className="text-[10px] text-[var(--ink-muted)]">
                              {rev.source} · {rev.word_count} 字 · {rev.created_at}
                            </div>
                          </div>
                          <button
                            type="button"
                            onClick={() => void handleRollback(rev.id)}
                            className="inline-flex items-center gap-1 px-2 py-1 rounded border border-[var(--accent-primary)] text-[var(--accent-primary)] hover:bg-[var(--accent-primary-soft)] shrink-0 cursor-pointer"
                          >
                            <RotateCcw className="w-3 h-3" /> 回滚
                          </button>
                        </div>
                      ))
                    )}
                  </div>
                )}

                {editorMode === 'edit' ? (
                  <div className="space-y-3">
                    <textarea
                      ref={proseAreaRef}
                      rows={18}
                      value={manualProse}
                      onChange={(e) => setManualProse(e.target.value)}
                      onMouseUp={handleCaptureSelection}
                      onKeyUp={handleCaptureSelection}
                      className="w-full p-4 rounded border border-[var(--border-hairline)] bg-[var(--bg-canvas)] font-literary text-sm leading-loose focus:outline-none focus:border-[var(--accent-primary)]"
                    />
                    <div className="flex items-center justify-between gap-2 flex-wrap">
                      <span className="text-[11px] text-[var(--ink-muted)]">
                        提示：选中一段文字后，可直接用下方工具条做局部 AI 改写（生成 Diff 候选稿，不直接覆盖原稿）。
                      </span>
                      <button
                        type="button"
                        disabled={savingManual}
                        onClick={() => void handleSaveManual('novel')}
                        className="inline-flex items-center gap-1.5 px-4 py-1.5 rounded bg-[var(--accent-primary)] hover:bg-[var(--accent-primary-hover)] text-white text-xs font-medium cursor-pointer disabled:opacity-50"
                      >
                        {savingManual && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
                        保存手动修改（自动留快照）
                      </button>
                    </div>

                    {/* Selection-based local rewrite toolbar */}
                    <div className="p-3 rounded border border-[var(--accent-primary)] bg-[var(--accent-primary-soft)] space-y-2 text-xs">
                      <div className="font-semibold text-[var(--accent-primary)]">
                        划词局部改写（输出 Diff 候选稿）
                      </div>
                      <input
                        value={selectedSpan}
                        onChange={(e) => setSelectedSpan(e.target.value)}
                        placeholder="在上方编辑器划选文字会自动填入此处，也可手动粘贴片段"
                        className="w-full px-2.5 py-1.5 rounded border border-[var(--border-hairline)] bg-[var(--bg-surface)]"
                      />
                      <div className="flex items-center gap-1.5 flex-wrap">
                        {[
                          { id: 'environment' as const, label: '补环境' },
                          { id: 'objects' as const, label: '挖器物' },
                          { id: 'psychology' as const, label: '拉潜台词' },
                          { id: 'anti_slop' as const, label: '去 AI 味' },
                          { id: 'custom' as const, label: '自定义' },
                        ].map((m) => (
                          <button
                            key={m.id}
                            type="button"
                            onClick={() => setRewriteMode(m.id)}
                            className={`px-2 py-0.5 rounded border cursor-pointer ${
                              rewriteMode === m.id
                                ? 'bg-[var(--accent-primary)] border-[var(--accent-primary)] text-white'
                                : 'bg-[var(--bg-surface)] border-[var(--border-hairline)]'
                            }`}
                          >
                            {m.label}
                          </button>
                        ))}
                        <input
                          value={rewriteNote}
                          onChange={(e) => setRewriteNote(e.target.value)}
                          placeholder="补充改写要求（可选）"
                          className="flex-1 min-w-[160px] px-2 py-1 rounded border border-[var(--border-hairline)] bg-[var(--bg-surface)]"
                        />
                        <button
                          type="button"
                          disabled={rewritingSpan || !selectedSpan.trim()}
                          onClick={() => void handleRewriteSelection()}
                          className="inline-flex items-center gap-1 px-3 py-1 rounded bg-[var(--bg-stage)] text-white font-medium cursor-pointer disabled:opacity-50"
                        >
                          {rewritingSpan && <Loader2 className="w-3 h-3 animate-spin" />}
                          局部改写生成 Diff
                        </button>
                      </div>
                    </div>
                  </div>
                ) : (
                  <div className="prose-sheet">
                    {deliverable.novel_prose
                      .split(/\n{2,}/)
                      .filter(Boolean)
                      .map((para, i) => (
                        <p key={i}>{para}</p>
                      ))}
                  </div>
                )}
              </div>
            )}
          </div>

          <aside className="lg:col-span-4 space-y-3">
            {/* Anti-Slop & Former-Name Leak Scanner Card */}
            <div className="bg-[var(--bg-surface)] border border-[var(--border-hairline)] rounded-md p-4 space-y-2.5 text-xs">
              <div className="flex items-center justify-between gap-2">
                <h3 className="text-sm font-semibold flex items-center gap-1.5">
                  <ScanSearch className="w-4 h-4 text-[var(--accent-primary)]" /> 去 AI 味与旧名扫描
                </h3>
                <button
                  type="button"
                  disabled={scanningSlop || !deliverable?.novel_prose}
                  onClick={() => void handleScanSlop()}
                  className="px-2.5 py-1 rounded border border-[var(--accent-primary)] text-[var(--accent-primary)] hover:bg-[var(--accent-primary-soft)] cursor-pointer disabled:opacity-50"
                >
                  {scanningSlop ? '扫描中...' : '实时扫描'}
                </button>
              </div>
              {slopReport && (
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-[var(--ink-muted)]">
                      套话命中 <strong>{slopReport.total_hits}</strong> 处 · 旧名残留{' '}
                      <strong className={slopReport.former_name_leaks.length > 0 ? 'text-[var(--accent-signal)]' : ''}>
                        {slopReport.former_name_leaks.length}
                      </strong>{' '}
                      项
                    </span>
                    <span
                      className={`px-1.5 py-0.5 rounded font-semibold ${
                        slopReport.slop_score <= 15
                          ? 'bg-[var(--accent-verified-soft)] text-[var(--accent-verified)]'
                          : 'bg-[var(--accent-signal-soft)] text-[var(--accent-signal)]'
                      }`}
                    >
                      AI味指数 {slopReport.slop_score}
                    </span>
                  </div>
                  {slopReport.former_name_leaks.map((lk) => (
                    <div key={lk.old_name} className="p-2 rounded bg-[var(--accent-signal-soft)] text-[var(--accent-signal)] text-[11px]">
                      ⚠ 发现已弃用旧名「{lk.old_name}」（×{lk.count}），应改为「{lk.canonical_name}」
                    </div>
                  ))}
                  {slopReport.hits.slice(0, 6).map((h) => (
                    <div key={h.phrase} className="p-1.5 rounded bg-[var(--bg-canvas)] border border-[var(--border-hairline)] text-[11px]">
                      <span className="font-medium text-[var(--accent-signal)]">{h.phrase}</span>
                      <span className="text-[var(--ink-muted)]">（×{h.count} · {h.category}）</span>
                    </div>
                  ))}
                  {(slopReport.total_hits > 0 || slopReport.former_name_leaks.length > 0) && (
                    <button
                      type="button"
                      disabled={cleaningSlop}
                      onClick={() => void handleCleanSlop()}
                      className="w-full py-1.5 rounded bg-[var(--accent-primary)] hover:bg-[var(--accent-primary-hover)] text-white font-medium cursor-pointer disabled:opacity-50"
                    >
                      {cleaningSlop ? '净化中...' : '一键净化生成 Diff 候选稿'}
                    </button>
                  )}
                </div>
              )}
            </div>

            {/* Continuity Ledger & Foreshadowing Alerts Card */}
            <div className="bg-[var(--bg-surface)] border border-[var(--border-hairline)] rounded-md p-4 space-y-2.5 text-xs">
              <div className="flex items-center justify-between gap-2">
                <h3 className="text-sm font-semibold">连续性状态 & 伏笔提醒</h3>
                <button
                  type="button"
                  disabled={extractingContinuity || !deliverable?.novel_prose}
                  onClick={() => void handleExtractContinuity()}
                  className="px-2.5 py-1 rounded border border-[var(--accent-verified)] text-[var(--accent-verified)] hover:bg-[var(--accent-verified-soft)] cursor-pointer disabled:opacity-50"
                >
                  {extractingContinuity ? '提取中...' : '从正文提取快照'}
                </button>
              </div>
              {urgentAlerts.length > 0 && (
                <div className="space-y-1.5">
                  {urgentAlerts.map((a) => (
                    <div
                      key={a.id}
                      className={`p-2 rounded text-[11px] flex items-start gap-1.5 ${
                        a.alert_level === 'overdue'
                          ? 'bg-[var(--accent-signal-soft)] text-[var(--accent-signal)]'
                          : 'bg-[#FBF3E4] text-[#7A5412]'
                      }`}
                    >
                      <AlertTriangle className="w-3.5 h-3.5 shrink-0 mt-0.5" />
                      <span>
                        <strong>{a.alert_level === 'overdue' ? '已逾期' : a.alert_level === 'due_now' ? '本章到期' : '下章到期'}</strong>
                        「{a.title}」（埋设第 {a.plant_chapter} → 预计第 {a.effective_due_chapter} 章）
                      </span>
                    </div>
                  ))}
                </div>
              )}
              {chapterStates.length === 0 ? (
                <div className="text-[11px] text-[var(--ink-muted)]">
                  尚未提取本章角色状态快照，点击右上角按钮即可入账（同步至左侧真相账本「状态」栏）。
                </div>
              ) : (
                <div className="space-y-1.5">
                  {chapterStates.map((st) => (
                    <div key={st.id} className="p-2 rounded bg-[var(--bg-canvas)] border border-[var(--border-hairline)] text-[11px] space-y-0.5">
                      <div className="font-semibold">{st.character_name} · {st.location || '主场景'}</div>
                      <div className="text-[var(--ink-muted)]">{st.physical_status} / {st.emotional_state}</div>
                      {st.stance_changes && <div className="text-[var(--accent-primary)]">立场：{st.stance_changes}</div>}
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="bg-[var(--bg-surface)] border border-[var(--border-hairline)] rounded-md p-4 space-y-3">
              <div className="flex items-center justify-between gap-2">
                <h3 className="text-sm font-semibold">文学批评评审团</h3>
                <button
                  type="button"
                  disabled={reviewing || !deliverable?.novel_prose}
                  onClick={handleReview}
                  className="text-xs px-2.5 py-1 rounded border border-[var(--accent-primary)] text-[var(--accent-primary)] hover:bg-[var(--accent-primary-soft)] cursor-pointer disabled:opacity-50"
                >
                  {reviewing ? '评审中...' : '启动四维评审'}
                </button>
              </div>

              {deliverable?.critics && deliverable.critics.length > 0 && (
                <>
                  <div className="space-y-2.5">
                    {deliverable.critics.map((c, idx) => (
                      <div key={idx} className="p-3 rounded bg-[var(--bg-canvas)] border border-[var(--border-hairline)] text-xs space-y-1.5">
                        <div className="flex items-center justify-between">
                          <span className="font-semibold">{c.critic_name}</span>
                          <span
                            className={`px-1.5 py-0.5 rounded font-semibold ${
                              c.score >= 8
                                ? 'bg-[var(--accent-verified-soft)] text-[var(--accent-verified)]'
                                : 'bg-[var(--accent-signal-soft)] text-[var(--accent-signal)]'
                            }`}
                          >
                            {c.score}/10
                          </span>
                        </div>
                        <p className="text-[var(--ink-muted)] leading-relaxed">{c.verdict}</p>
                        {c.issues.map((iss, j) => (
                          <div key={j} className="p-2 rounded bg-[var(--bg-surface)] border border-[var(--border-hairline)] text-[11px]">
                            <div className="text-[var(--accent-signal)]">原句：“{iss.excerpt}”</div>
                            <div className="text-[var(--ink-muted)] mt-0.5">{iss.problem}</div>
                            <div className="text-[var(--accent-verified)] mt-0.5">建议：{iss.fix_suggestion}</div>
                          </div>
                        ))}
                      </div>
                    ))}
                  </div>
                  <button
                    type="button"
                    disabled={patching}
                    onClick={handlePatch}
                    className="w-full inline-flex items-center justify-center gap-1.5 py-2 rounded bg-[var(--accent-primary)] hover:bg-[var(--accent-primary-hover)] text-white text-xs font-medium cursor-pointer disabled:opacity-60"
                  >
                    {patching ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Wand2 className="w-3.5 h-3.5" />}
                    按评审意见一键定向精修
                  </button>
                </>
              )}
            </div>
          </aside>
        </div>
        </div>
      )}

      {/* Tab 2: Screenplay (readable & editable) */}
      {tab === 'screenplay' && (
        <div className="bg-[var(--bg-surface)] border border-[var(--border-hairline)] rounded-md p-6 space-y-4">
          <div className="flex items-center justify-between border-b border-[var(--border-hairline)] pb-3 gap-2 flex-wrap">
            <h2 className="text-sm font-semibold">标准影视 / 漫剧剧本格式（支持直接手动修订）</h2>
            {deliverable?.screenplay_text !== undefined && deliverable?.novel_prose !== undefined && (
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  disabled={savingManual || !deliverable}
                  onClick={() => void handleSaveManual('screenplay')}
                  className="inline-flex items-center gap-1 text-xs px-3 py-1 rounded bg-[var(--accent-primary)] text-white hover:bg-[var(--accent-primary-hover)] cursor-pointer disabled:opacity-50"
                >
                  保存剧本修改
                </button>
                {deliverable?.screenplay_text && (
                  <button
                    type="button"
                    onClick={() => copyPlain(manualScript || deliverable.screenplay_text)}
                    className="inline-flex items-center gap-1 text-xs px-3 py-1 rounded border border-[var(--border-hairline)] hover:bg-[var(--bg-subtle)] cursor-pointer"
                  >
                    {copiedScript ? <Check className="w-3.5 h-3.5 text-[var(--accent-verified)]" /> : <Copy className="w-3.5 h-3.5" />}
                    {copiedScript ? '已复制剧本' : '复制剧本全文'}
                  </button>
                )}
              </div>
            )}
          </div>
          {!deliverable?.screenplay_text ? (
            <div className="text-center py-12 text-sm text-[var(--ink-muted)]">
              尚未生成本场剧本，请点击上方「生成本章三态成品」。
            </div>
          ) : (
            <textarea
              rows={20}
              value={manualScript}
              onChange={(e) => setManualScript(e.target.value)}
              className="w-full p-4 rounded border border-[var(--border-hairline)] bg-[var(--bg-canvas)] font-literary text-sm leading-loose text-[var(--ink-primary)] focus:outline-none focus:border-[var(--accent-primary)]"
            />
          )}
        </div>
      )}

      {/* Tab 3: Centralized Concept Art Library */}
      {tab === 'concepts' && (
        <div className="space-y-6">
          <PromptCopyCard
            title={`全局主画风锁：${project.visual_style_lock.name}`}
            subtitle="所有角色、场景、道具与漫剧分镜生图提示词均已自动绑定此画风锁"
            promptZh={project.visual_style_lock.style_prompt_zh}
            promptEn={project.visual_style_lock.style_prompt_en}
            negativePrompt={project.visual_style_lock.negative_prompt}
            aspectBadge={project.visual_style_lock.aspect_ratio}
          />

          <section className="space-y-3">
            <h3 className="text-sm font-semibold">人物设定、概念图与三视图提示词</h3>
            <div className="grid lg:grid-cols-2 gap-4">
              {project.characters.map((c) => (
                <div key={c.id} className="space-y-2.5 border border-[var(--border-hairline)] rounded-md p-4 bg-[var(--bg-surface)]">
                  <div>
                    <h4 className="font-literary text-base font-bold">{c.name}</h4>
                    <p className="text-xs text-[var(--ink-muted)] mt-0.5">{c.appearance_description}</p>
                    <p className="text-xs text-[var(--ink-muted)]">{c.costume_and_props}</p>
                  </div>
                  <PromptCopyCard
                    title={`${c.name} · 角色定妆概念图`}
                    promptZh={c.concept_prompt_zh}
                    promptEn={c.concept_prompt_en}
                    negativePrompt={c.negative_prompt}
                    anchors={[c.visual_anchor_en]}
                  />
                  <PromptCopyCard
                    title={`${c.name} · 三视图与表情差分表`}
                    promptZh={c.turnaround_sheet_prompt_zh}
                    promptEn={c.turnaround_sheet_prompt_en}
                    aspectBadge="Turnaround"
                  />
                </div>
              ))}
            </div>
          </section>

          <section className="space-y-3">
            <h3 className="text-sm font-semibold">场景与道具概念图提示词</h3>
            <div className="grid lg:grid-cols-2 gap-4">
              {project.scene_assets.map((sa) => (
                <PromptCopyCard
                  key={sa.id}
                  title={`场景：${sa.name}`}
                  subtitle={sa.scene_description}
                  promptZh={sa.concept_prompt_zh}
                  promptEn={sa.concept_prompt_en}
                  negativePrompt={sa.negative_prompt}
                  anchors={[sa.visual_anchor_en]}
                  aspectBadge={project.visual_style_lock.aspect_ratio}
                />
              ))}
              {project.prop_assets.map((pa) => (
                <PromptCopyCard
                  key={pa.id}
                  title={`道具：${pa.name}`}
                  subtitle={pa.prop_description}
                  promptZh={pa.concept_prompt_zh}
                  promptEn={pa.concept_prompt_en}
                  negativePrompt={pa.negative_prompt}
                  anchors={[pa.visual_anchor_en]}
                />
              ))}
            </div>
          </section>
        </div>
      )}

      {/* Tab 4: AI Comic-Drama Storyboard Workshop */}
      {tab === 'storyboard' && (
        <div className="space-y-5">
          {!deliverable?.shots?.length ? (
            <div className="bg-[var(--bg-surface)] border border-[var(--border-hairline)] rounded-md p-10 text-center text-sm text-[var(--ink-muted)]">
              点击上方「一键生成全部成品」，产出本集 3 秒视觉钩子、4 格总览分镜图提示词、逐镜分镜脚本、首尾帧分镜生图提示词及图生视频动态提示词。
            </div>
          ) : (
            <>
              {/* Dark Filmstrip Header */}
              <div className="cinema-stage rounded-md p-4 border border-[#2D3643] space-y-3">
                <div className="grid md:grid-cols-2 gap-3 text-xs">
                  <div className="p-3 rounded bg-[#1F2630] border border-[#2D3643]">
                    <div className="text-[#7BD1B8] font-semibold mb-1">开篇 3 秒视觉钩子</div>
                    <p className="text-[#E6EDF3] leading-relaxed">{deliverable.opening_hook_3s}</p>
                  </div>
                  <div className="p-3 rounded bg-[#1F2630] border border-[#2D3643]">
                    <div className="text-[#F18BA0] font-semibold mb-1">集尾悬念卡点</div>
                    <p className="text-[#E6EDF3] leading-relaxed">{deliverable.cliffhanger_ending}</p>
                  </div>
                </div>

                {deliverable.storyboard_grid_prompt && (
                  <PromptCopyCard
                    dark
                    title={`多格连贯分镜总览图提示词（${deliverable.storyboard_grid_prompt.panel_count} 格故事板）`}
                    subtitle="适合先用一张 2x2 图快速锁死整场构图与光影节奏，再逐镜精出高清首帧"
                    promptZh={deliverable.storyboard_grid_prompt.grid_prompt_zh}
                    promptEn={deliverable.storyboard_grid_prompt.grid_prompt_en}
                    negativePrompt={deliverable.storyboard_grid_prompt.negative_prompt}
                    aspectBadge="2x2 Grid Sheet"
                  />
                )}
              </div>

              {/* Shot-by-Shot Cards */}
              <div className="space-y-4">
                {deliverable.shots.map((sh) => (
                  <article
                    key={sh.shot_number}
                    className="bg-[var(--bg-surface)] border border-[var(--border-hairline)] rounded-md overflow-hidden"
                  >
                    <div className="px-4 py-2.5 bg-[var(--bg-subtle)] border-b border-[var(--border-hairline)] flex items-center justify-between gap-2 flex-wrap">
                      <div className="flex items-center gap-2 flex-wrap text-xs">
                        <span className="px-2 py-0.5 rounded bg-[var(--bg-stage)] text-white font-semibold">
                          镜号 {sh.shot_number}
                        </span>
                        <span className="font-medium text-[var(--ink-primary)]">{sh.duration_sec}s</span>
                        <span className="px-1.5 py-0.5 rounded bg-[var(--bg-surface)] border border-[var(--border-hairline)]">
                          {sh.shot_size}
                        </span>
                        <span className="px-1.5 py-0.5 rounded bg-[var(--bg-surface)] border border-[var(--border-hairline)]">
                          {sh.camera_angle}
                        </span>
                        <span className="px-1.5 py-0.5 rounded bg-[var(--bg-surface)] border border-[var(--border-hairline)]">
                          {sh.camera_movement}
                        </span>
                      </div>
                      <span className="text-[11px] text-[var(--accent-primary)]">{sh.visual_focus}</span>
                    </div>

                    <div className="p-4 space-y-3">
                      <div className="grid md:grid-cols-2 gap-3 text-xs">
                        <div className="p-3 rounded bg-[var(--bg-canvas)] border border-[var(--border-hairline)]">
                          <div className="font-semibold mb-1">分镜脚本画面与调度描述</div>
                          <p className="leading-relaxed text-[var(--ink-primary)]">{sh.storyboard_script_prompt}</p>
                        </div>
                        <div className="p-3 rounded bg-[var(--bg-canvas)] border border-[var(--border-hairline)] space-y-1">
                          <div>
                            <strong>台词：</strong>
                            {sh.dialogue_line ? `${sh.speaker_name}：“${sh.dialogue_line}”（${sh.voice_direction}）` : '（纯画面留白）'}
                          </div>
                          <div className="text-[var(--ink-muted)]"><strong>音效 SFX：</strong>{sh.sfx}</div>
                          <div className="text-[var(--ink-muted)]"><strong>BGM 情绪：</strong>{sh.bgm_mood}</div>
                        </div>
                      </div>

                      <div className="grid lg:grid-cols-2 gap-3">
                        <PromptCopyCard
                          title="首帧分镜生图提示词（T2I Frame Prompt）"
                          subtitle="已自动注入全局画风锁、场景锚点与出场人物定妆锚点"
                          promptZh={sh.frame_image_prompt_zh}
                          promptEn={sh.frame_image_prompt_en}
                          negativePrompt={sh.negative_prompt}
                          anchors={sh.present_character_names}
                          aspectBadge={project.visual_style_lock.aspect_ratio}
                        />
                        <PromptCopyCard
                          title="图生视频动态提示词（I2V Motion Prompt）"
                          subtitle="直接用于即梦 / 可灵 / Runway / Veo 等图生视频引擎"
                          promptZh={sh.i2v_motion_prompt_zh}
                          promptEn={sh.i2v_motion_prompt_en}
                          aspectBadge={`${sh.duration_sec}s`}
                        />
                      </div>

                      {sh.end_frame_image_prompt_en && (
                        <PromptCopyCard
                          title="尾帧分镜生图提示词（适配首尾帧可控视频）"
                          promptZh={sh.frame_image_prompt_zh}
                          promptEn={sh.end_frame_image_prompt_en}
                          defaultLang="en"
                        />
                      )}
                    </div>
                  </article>
                ))}
              </div>
            </>
          )}
        </div>
      )}

      {/* MCP Server Handoff Modal */}
      {showMcpModal && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <div className="w-full max-w-2xl bg-[var(--bg-surface)] border border-[var(--border-hairline)] rounded-lg overflow-hidden shadow-xl text-xs">
            <div className="px-5 py-3.5 bg-[var(--bg-stage)] text-white flex items-center justify-between">
              <div className="font-semibold flex items-center gap-2">
                <Terminal className="w-4 h-4" /> NovelMaster 文学编辑 MCP Server 接入说明
              </div>
              <button type="button" onClick={() => setShowMcpModal(false)} className="cursor-pointer opacity-80 hover:opacity-100">
                关闭
              </button>
            </div>
            <div className="p-5 space-y-4">
              <p className="text-[var(--ink-muted)] leading-relaxed">
                把 NovelMaster 专注为「文学编辑 + 专名变量库 + 连续性账本」，通过 MCP 把稳定 <code>entity_id</code>、配音音色与分镜提示词交给外部音频 / 视频 Agent 工作流：
              </p>
              {[
                {
                  key: 'stdio',
                  title: 'stdio 模式（Claude Code / Cursor / Codex 等客户端直接拉起）',
                  cmd: 'cd /Volumes/新加卷/novelmaster/backend && uv run python -m app.mcp_server',
                },
                {
                  key: 'http',
                  title: 'Streamable HTTP 模式（供独立音视频 Agent / n8n / LangGraph 调用）',
                  cmd: 'cd /Volumes/新加卷/novelmaster/backend && uv run python -m app.mcp_server --transport streamable-http --host 127.0.0.1 --port 8081',
                },
              ].map((item) => (
                <div key={item.key} className="space-y-1">
                  <div className="font-medium">{item.title}</div>
                  <div className="flex items-center gap-2 p-2.5 rounded bg-[var(--bg-canvas)] border border-[var(--border-hairline)]">
                    <code className="flex-1 break-all font-mono text-[11px]">{item.cmd}</code>
                    <button
                      type="button"
                      onClick={() => void copyMcp(item.key, item.cmd)}
                      className="px-2 py-1 rounded border border-[var(--border-hairline)] bg-[var(--bg-surface)] cursor-pointer shrink-0"
                    >
                      {copiedMcpKey === item.key ? '已复制' : '复制'}
                    </button>
                  </div>
                </div>
              ))}
              <div className="p-3 rounded bg-[var(--accent-primary-soft)] text-[var(--accent-primary)] leading-relaxed">
                核心工具：<code>get_av_production_package</code>（输出 <code>audio_tracks</code> / <code>video_shots</code>）、<code>refactor_entity_name</code>、<code>upsert_entity</code>、<code>get_continuity_ledger</code>、<code>scan_chapter_anti_slop</code>、<code>generate_chapter_literary</code>、<code>save_manual_chapter_edit</code>、<code>review_and_patch_chapter</code>。
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
