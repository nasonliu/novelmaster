import { Check, Copy, ChevronDown, ChevronUp } from 'lucide-react';
import { useState } from 'react';

interface PromptCopyCardProps {
  title: string;
  subtitle?: string;
  promptZh: string;
  promptEn: string;
  negativePrompt?: string;
  anchors?: string[];
  aspectBadge?: string;
  dark?: boolean;
  defaultLang?: 'en' | 'zh';
}

export function PromptCopyCard({
  title,
  subtitle,
  promptZh,
  promptEn,
  negativePrompt,
  anchors = [],
  aspectBadge,
  dark = false,
  defaultLang = 'en',
}: PromptCopyCardProps) {
  const [lang, setLang] = useState<'en' | 'zh'>(defaultLang);
  const [showNeg, setShowNeg] = useState(false);
  const [copied, setCopied] = useState<'main' | 'neg' | null>(null);

  const activePrompt = lang === 'en' ? promptEn : promptZh;

  const copyText = async (text: string, which: 'main' | 'neg') => {
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      const ta = document.createElement('textarea');
      ta.value = text;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand('copy');
      document.body.removeChild(ta);
    }
    setCopied(which);
    setTimeout(() => setCopied(null), 1600);
  };

  const containerCls = dark
    ? 'bg-[#1F2630] border-[#2D3643] text-[#E6EDF3]'
    : 'bg-[var(--bg-surface)] border-[var(--border-hairline)] text-[var(--ink-primary)]';

  const mutedCls = dark ? 'text-[#9BA7B4]' : 'text-[var(--ink-muted)]';
  const promptBoxCls = dark
    ? 'bg-[#12161C] border-[#2D3643] text-[#D7E2EE]'
    : 'bg-[var(--bg-canvas)] border-[var(--border-hairline)] text-[#1D2B3A]';

  return (
    <div className={`border rounded-md p-3.5 ${containerCls}`}>
      <div className="flex items-start justify-between gap-3 mb-2">
        <div className="min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <h4 className="text-sm font-semibold">{title}</h4>
            {aspectBadge && (
              <span
                className={`text-[11px] px-1.5 py-0.5 rounded border ${
                  dark ? 'border-[#3A4656] text-[#9BA7B4]' : 'border-[var(--border-hairline)] text-[var(--ink-muted)]'
                }`}
              >
                {aspectBadge}
              </span>
            )}
          </div>
          {subtitle && <p className={`text-xs mt-0.5 ${mutedCls}`}>{subtitle}</p>}
        </div>

        <div className="flex items-center gap-1.5 shrink-0">
          <div
            className={`inline-flex rounded border overflow-hidden text-xs ${
              dark ? 'border-[#3A4656]' : 'border-[var(--border-hairline)]'
            }`}
          >
            <button
              type="button"
              onClick={() => setLang('en')}
              className={`px-2 py-1 transition-colors cursor-pointer ${
                lang === 'en'
                  ? 'bg-[var(--accent-primary)] text-white'
                  : dark
                    ? 'text-[#9BA7B4] hover:bg-[#2A3340]'
                    : 'text-[var(--ink-muted)] hover:bg-[var(--bg-subtle)]'
              }`}
            >
              EN
            </button>
            <button
              type="button"
              onClick={() => setLang('zh')}
              className={`px-2 py-1 transition-colors cursor-pointer ${
                lang === 'zh'
                  ? 'bg-[var(--accent-primary)] text-white'
                  : dark
                    ? 'text-[#9BA7B4] hover:bg-[#2A3340]'
                    : 'text-[var(--ink-muted)] hover:bg-[var(--bg-subtle)]'
              }`}
            >
              中文
            </button>
          </div>
          <button
            type="button"
            onClick={() => copyText(activePrompt, 'main')}
            className={`inline-flex items-center gap-1 text-xs px-2.5 py-1 rounded border font-medium transition-colors cursor-pointer ${
              copied === 'main'
                ? 'border-[var(--accent-verified)] bg-[var(--accent-verified-soft)] text-[var(--accent-verified)]'
                : dark
                  ? 'border-[#3A4656] hover:bg-[#2B3544] text-[#E6EDF3]'
                  : 'border-[var(--border-hairline)] hover:bg-[var(--bg-subtle)] text-[var(--ink-primary)]'
            }`}
          >
            {copied === 'main' ? <Check className="w-3.5 h-3.5" /> : <Copy className="w-3.5 h-3.5" />}
            {copied === 'main' ? '已复制' : '复制提示词'}
          </button>
        </div>
      </div>

      {anchors.length > 0 && (
        <div className="flex flex-wrap gap-1.5 mb-2">
          {anchors.map((a, idx) => (
            <span
              key={idx}
              className={`text-[11px] px-1.5 py-0.5 rounded ${
                dark
                  ? 'bg-[#20332C] text-[#7AC4AF]'
                  : 'bg-[var(--accent-verified-soft)] text-[var(--accent-verified)]'
              }`}
            >
              锚点：{a}
            </span>
          ))}
        </div>
      )}

      <pre
        className={`font-prompt text-xs leading-relaxed whitespace-pre-wrap break-words border rounded p-2.5 max-h-44 overflow-y-auto ${promptBoxCls}`}
      >
        {activePrompt || '（暂无提示词）'}
      </pre>

      {negativePrompt && (
        <div className="mt-2">
          <div className="flex items-center justify-between">
            <button
              type="button"
              onClick={() => setShowNeg((v) => !v)}
              className={`inline-flex items-center gap-1 text-xs cursor-pointer ${mutedCls} hover:underline`}
            >
              {showNeg ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
              反向提示词（Negative Prompt）
            </button>
            {showNeg && (
              <button
                type="button"
                onClick={() => copyText(negativePrompt, 'neg')}
                className={`text-xs cursor-pointer ${mutedCls} hover:underline`}
              >
                {copied === 'neg' ? '已复制反向词' : '复制反向词'}
              </button>
            )}
          </div>
          {showNeg && (
            <pre
              className={`font-prompt text-[11px] leading-relaxed whitespace-pre-wrap break-words mt-1.5 p-2 rounded border ${promptBoxCls}`}
            >
              {negativePrompt}
            </pre>
          )}
        </div>
      )}
    </div>
  );
}
