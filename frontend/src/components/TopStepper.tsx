import { FolderPlus, Settings, PanelLeftOpen, PanelLeftClose, Variable } from 'lucide-react';
import type { ClientSettings, ProjectSummary, ProviderPreset } from '../types/studio';

const STEP_LABELS = [
  { step: 1, label: '灵感头脑风暴' },
  { step: 2, label: '叙事结构' },
  { step: 3, label: '世界与考据' },
  { step: 4, label: '人物与定妆' },
  { step: 5, label: '节拍与账本' },
  { step: 6, label: '盲盒剧场' },
  { step: 7, label: '成稿与漫剧' },
];

interface TopStepperProps {
  projects: ProjectSummary[];
  activeProjectId: string | null;
  currentStep: number;
  maxReachedStep: number;
  onSelectProject: (id: string) => void;
  onCreateProject: () => void;
  onStepChange: (step: number) => void;
  onOpenSettings: () => void;
  onOpenEntities: () => void;
  drawerOpen: boolean;
  onToggleDrawer: () => void;
  settings: ClientSettings | null;
  providers: ProviderPreset[];
}

export function TopStepper({
  projects,
  activeProjectId,
  currentStep,
  maxReachedStep,
  onSelectProject,
  onCreateProject,
  onStepChange,
  onOpenSettings,
  onOpenEntities,
  drawerOpen,
  onToggleDrawer,
  settings,
  providers,
}: TopStepperProps) {
  const activeProviderMeta = providers.find((p) => p.id === (settings?.active_provider || 'demo'));
  const isDemo = !settings || settings.active_provider === 'demo';
  const activeModel = isDemo ? '' : settings.providers[settings.active_provider]?.default_model || '';
  const engineLabel = isDemo
    ? '内置示例引擎'
    : `${activeProviderMeta?.name.split(' ')[0] || settings.active_provider}${activeModel ? ` · ${activeModel}` : ''}`;

  return (
    <header className="bg-[var(--bg-surface)] border-b border-[var(--border-hairline)] shrink-0 z-20">
      <div className="px-4 h-13 flex items-center justify-between gap-3 border-b border-[var(--border-hairline)]">
        <div className="flex items-center gap-3 min-w-0">
          <button
            type="button"
            onClick={onToggleDrawer}
            title={drawerOpen ? '收起设定档案抽屉' : '展开设定档案抽屉'}
            className="p-1.5 rounded border border-[var(--border-hairline)] text-[var(--ink-muted)] hover:bg-[var(--bg-subtle)] cursor-pointer"
          >
            {drawerOpen ? <PanelLeftClose className="w-4 h-4" /> : <PanelLeftOpen className="w-4 h-4" />}
          </button>

          <div className="flex items-baseline gap-2 shrink-0">
            <span className="font-literary font-bold text-base tracking-tight text-[var(--ink-primary)]">
              叙事工坊
            </span>
            <span className="text-xs text-[var(--ink-muted)] hidden sm:inline">NovelMaster</span>
          </div>

          <span className="text-[var(--border-hairline)]">|</span>

          <div className="flex items-center gap-2 min-w-0">
            <select
              aria-label="切换项目"
              value={activeProjectId || ''}
              onChange={(e) => onSelectProject(e.target.value)}
              className="text-sm bg-[var(--bg-canvas)] border border-[var(--border-hairline)] rounded px-2.5 py-1 text-[var(--ink-primary)] max-w-[200px] truncate cursor-pointer"
            >
              {projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.title}
                </option>
              ))}
            </select>
            <button
              type="button"
              onClick={onCreateProject}
              className="inline-flex items-center gap-1 text-xs px-2.5 py-1.5 rounded border border-[var(--border-hairline)] text-[var(--ink-primary)] hover:bg-[var(--bg-subtle)] cursor-pointer shrink-0"
            >
              <FolderPlus className="w-3.5 h-3.5" />
              新建企划
            </button>
          </div>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          <button
            type="button"
            onClick={onOpenEntities}
            className="inline-flex items-center gap-1.5 text-xs px-3 py-1.5 rounded border border-[var(--accent-primary)] bg-[var(--accent-primary-soft)] text-[var(--accent-primary)] hover:opacity-90 font-medium cursor-pointer shrink-0"
          >
            <Variable className="w-3.5 h-3.5" />
            专名变量
          </button>
          <button
            type="button"
            onClick={onOpenSettings}
            className="inline-flex items-center gap-2 text-xs px-3 py-1.5 rounded border border-[var(--border-hairline)] bg-[var(--bg-canvas)] hover:bg-[var(--bg-subtle)] cursor-pointer shrink-0"
          >
            <span
              className={`w-2 h-2 rounded-full ${
                isDemo ? 'bg-[var(--accent-verified)]' : 'bg-[var(--accent-primary)]'
              }`}
            />
            <span className="text-[var(--ink-primary)] font-medium">当前模型：{engineLabel}</span>
            <Settings className="w-3.5 h-3.5 text-[var(--ink-muted)]" />
          </button>
        </div>
      </div>

      <nav className="px-4 py-2 flex items-center gap-1.5 overflow-x-auto bg-[var(--bg-canvas)]">
        {STEP_LABELS.map((item) => {
          const active = item.step === currentStep;
          const reached = item.step <= maxReachedStep;
          return (
            <button
              key={item.step}
              type="button"
              onClick={() => onStepChange(item.step)}
              className={`flex items-center gap-2 px-3 py-1.5 rounded text-xs whitespace-nowrap transition-colors cursor-pointer border ${
                active
                  ? 'bg-[var(--accent-primary)] text-white border-[var(--accent-primary)] font-medium'
                  : reached
                    ? 'bg-[var(--bg-surface)] text-[var(--ink-primary)] border-[var(--border-hairline)] hover:bg-[var(--accent-primary-soft)]'
                    : 'bg-transparent text-[var(--ink-muted)] border-transparent hover:border-[var(--border-hairline)]'
              }`}
            >
              <span
                className={`inline-flex items-center justify-center w-4 h-4 rounded-full text-[10px] font-semibold ${
                  active
                    ? 'bg-white/20 text-white'
                    : reached
                      ? 'bg-[var(--accent-primary-soft)] text-[var(--accent-primary)]'
                      : 'bg-[var(--bg-subtle)] text-[var(--ink-muted)]'
                }`}
              >
                {item.step}
              </span>
              {item.label}
            </button>
          );
        })}
      </nav>
    </header>
  );
}
