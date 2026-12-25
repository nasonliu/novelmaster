import { Check, X, GitCompare } from 'lucide-react';

interface DiffRow {
  kind: 'same' | 'removed' | 'added';
  text: string;
}

function splitParagraphs(text: string): string[] {
  return (text || '')
    .split(/\n{2,}/)
    .map((p) => p.trim())
    .filter(Boolean);
}

function computeParagraphDiff(original: string, candidate: string): DiffRow[] {
  const a = splitParagraphs(original);
  const b = splitParagraphs(candidate);
  const m = a.length;
  const n = b.length;

  // LCS matrix for paragraph-level alignment (zero external deps)
  const dp: number[][] = Array.from({ length: m + 1 }, () => new Array<number>(n + 1).fill(0));
  for (let i = m - 1; i >= 0; i--) {
    for (let j = n - 1; j >= 0; j--) {
      dp[i][j] = a[i] === b[j] ? dp[i + 1][j + 1] + 1 : Math.max(dp[i + 1][j], dp[i][j + 1]);
    }
  }

  const rows: DiffRow[] = [];
  let i = 0;
  let j = 0;
  while (i < m && j < n) {
    if (a[i] === b[j]) {
      rows.push({ kind: 'same', text: a[i] });
      i += 1;
      j += 1;
    } else if (dp[i + 1][j] >= dp[i][j + 1]) {
      rows.push({ kind: 'removed', text: a[i] });
      i += 1;
    } else {
      rows.push({ kind: 'added', text: b[j] });
      j += 1;
    }
  }
  while (i < m) rows.push({ kind: 'removed', text: a[i++] });
  while (j < n) rows.push({ kind: 'added', text: b[j++] });
  return rows;
}

interface ProseDiffViewProps {
  label: string;
  originalProse: string;
  candidateProse: string;
  busy?: boolean;
  onAccept: () => void;
  onReject: () => void;
}

export function ProseDiffView({
  label,
  originalProse,
  candidateProse,
  busy = false,
  onAccept,
  onReject,
}: ProseDiffViewProps) {
  const rows = computeParagraphDiff(originalProse, candidateProse);
  const changedCount = rows.filter((r) => r.kind !== 'same').length;

  return (
    <div className="rounded-md border-2 border-[var(--accent-primary)] bg-[var(--bg-surface)] overflow-hidden">
      <div className="px-4 py-2.5 bg-[var(--accent-primary-soft)] border-b border-[var(--border-hairline)] flex items-center justify-between gap-2 flex-wrap">
        <div className="flex items-center gap-2 text-xs">
          <GitCompare className="w-4 h-4 text-[var(--accent-primary)]" />
          <span className="font-semibold text-[var(--ink-primary)]">
            待审阅候选修改稿：{label || 'AI 精修候选'}
          </span>
          <span className="text-[var(--ink-muted)]">（变更 {changedCount} 段，采纳前原稿不会被覆盖）</span>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            disabled={busy}
            onClick={onReject}
            className="inline-flex items-center gap-1 text-xs px-3 py-1 rounded border border-[var(--border-hairline)] bg-[var(--bg-surface)] hover:bg-[var(--bg-subtle)] text-[var(--ink-primary)] cursor-pointer disabled:opacity-50"
          >
            <X className="w-3.5 h-3.5" /> 放弃候选稿
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={onAccept}
            className="inline-flex items-center gap-1 text-xs px-3 py-1 rounded bg-[var(--accent-verified)] hover:opacity-90 text-white font-medium cursor-pointer disabled:opacity-50"
          >
            <Check className="w-3.5 h-3.5" /> 采纳并留存原稿快照
          </button>
        </div>
      </div>

      <div className="max-h-[420px] overflow-y-auto p-4 space-y-2 text-sm leading-relaxed">
        {rows.map((row, idx) => (
          <div
            key={idx}
            className={`px-3 py-2 rounded border-l-3 whitespace-pre-wrap ${
              row.kind === 'removed'
                ? 'bg-[var(--accent-signal-soft)] border-[var(--accent-signal)] text-[#7E2B37] line-through decoration-[#B8505E]/50'
                : row.kind === 'added'
                  ? 'bg-[var(--accent-verified-soft)] border-[var(--accent-verified)] text-[#1E4F40]'
                  : 'bg-[var(--bg-canvas)] border-transparent text-[var(--ink-muted)] text-xs'
            }`}
          >
            <span className="font-mono text-[10px] mr-2 select-none opacity-75">
              {row.kind === 'removed' ? '−' : row.kind === 'added' ? '+' : ' '}
            </span>
            {row.text}
          </div>
        ))}
      </div>
    </div>
  );
}
