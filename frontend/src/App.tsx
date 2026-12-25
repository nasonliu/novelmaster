import { useEffect, useState, useCallback } from 'react';
import { api, subscribeBusy } from './lib/api';
import type {
  ActivitySnapshot,
  ClientSettings,
  PresetsResponse,
  ProjectState,
  ProjectSummary,
} from './types/studio';
import { TopStepper } from './components/TopStepper';
import { CanonDrawer } from './components/CanonDrawer';
import { EntityGlossaryModal } from './components/EntityGlossaryModal';
import { SettingsModal } from './components/SettingsModal';
import { LiveActivityBar } from './components/LiveActivityBar';
import { Step1Brainstorm } from './components/steps/Step1Brainstorm';
import { Step2Structure } from './components/steps/Step2Structure';
import { Step3WorldResearch } from './components/steps/Step3WorldResearch';
import { Step4Characters } from './components/steps/Step4Characters';
import { Step5PlotBoard } from './components/steps/Step5PlotBoard';
import { Step6Theater } from './components/steps/Step6Theater';
import { Step7Deliverables } from './components/steps/Step7Deliverables';
import { Loader2, AlertCircle, X } from 'lucide-react';

export function App() {
  const [presets, setPresets] = useState<PresetsResponse | null>(null);
  const [settings, setSettings] = useState<ClientSettings | null>(null);
  const [projects, setProjects] = useState<ProjectSummary[]>([]);
  const [activeProject, setActiveProject] = useState<ProjectState | null>(null);
  const [viewStep, setViewStep] = useState<number>(1);
  const [selectedSceneId, setSelectedSceneId] = useState<string>('');
  const [drawerOpen, setDrawerOpen] = useState<boolean>(true);
  const [settingsOpen, setSettingsOpen] = useState<boolean>(false);
  const [entitiesOpen, setEntitiesOpen] = useState<boolean>(false);
  const [bootError, setBootError] = useState<string | null>(null);
  const [toast, setToast] = useState<{ msg: string; tone: 'ok' | 'err' } | null>(null);
  const [errorBanner, setErrorBanner] = useState<string | null>(null);
  const [busyCount, setBusyCount] = useState<number>(0);
  const [activity, setActivity] = useState<ActivitySnapshot | null>(null);
  const [localElapsed, setLocalElapsed] = useState<number>(0);

  useEffect(() => subscribeBusy(setBusyCount), []);

  const notify = useCallback((msg: string, tone: 'ok' | 'err' = 'ok') => {
    setToast({ msg, tone });
    if (tone === 'err') {
      setErrorBanner(msg);
    } else {
      setErrorBanner(null);
    }
    setTimeout(() => setToast((cur) => (cur?.msg === msg ? null : cur)), 3200);
  }, []);

  const refreshProjects = useCallback(async () => {
    const list = await api.listProjects();
    setProjects(list);
    return list;
  }, []);

  const loadProjectById = useCallback(async (id: string) => {
    const proj = await api.getProject(id);
    setActiveProject(proj);
    setViewStep(proj.current_step || 1);
    const preferred = proj.scene_cards.find((s) => s.scene_tier === 'S') || proj.scene_cards[0];
    setSelectedSceneId(preferred?.id || '');
    api
      .getActivity(id)
      .then((snap) => {
        if (snap.active) {
          setActivity(snap);
          setLocalElapsed(snap.elapsed_sec || 0);
        } else {
          setActivity(null);
        }
      })
      .catch(() => {});
  }, []);

  // Live poll backend activity while any mutation is in-flight or backend reports active
  const activeProjId = activeProject?.id;
  const shouldPollActivity = busyCount > 0 || Boolean(activity?.active);
  useEffect(() => {
    if (!activeProjId || !shouldPollActivity) return;
    let alive = true;
    const poll = async () => {
      try {
        const snap = await api.getActivity(activeProjId);
        if (!alive) return;
        setActivity(snap);
        setLocalElapsed((prev) => Math.max(snap.elapsed_sec || 0, snap.active ? prev : 0));
      } catch {
        // ignore transient poll error
      }
    };
    void poll();
    const timer = setInterval(poll, 650);
    return () => {
      alive = false;
      clearInterval(timer);
    };
  }, [activeProjId, shouldPollActivity]);

  // Smooth elapsed second ticker while running
  useEffect(() => {
    if (!shouldPollActivity) {
      setLocalElapsed(0);
      return;
    }
    const tick = setInterval(() => {
      setLocalElapsed((prev) => prev + 0.5);
    }, 500);
    return () => clearInterval(tick);
  }, [shouldPollActivity]);

  const handleCancelActivity = useCallback(async () => {
    if (!activeProject?.id) return;
    try {
      const snap = await api.cancelActivity(activeProject.id);
      setActivity(snap);
      notify('已发送中止指令，任务已停止');
    } catch (e) {
      notify((e as Error).message, 'err');
    }
  }, [activeProject?.id, notify]);

  useEffect(() => {
    (async () => {
      try {
        const [pData, sData, list] = await Promise.all([
          api.getPresets(),
          api.getSettings(),
          api.listProjects(),
        ]);
        setPresets(pData);
        setSettings(sData);
        setProjects(list);
        if (list.length > 0) {
          await loadProjectById(list[0].id);
        } else {
          const created = await api.createProject({
            title: '新叙事企划',
            seed_idea: '',
            output_modes: ['novel', 'comic_drama'],
            literary_school_id: 'mckee_cinema',
            visual_style_id: 'guofeng_impasto',
          });
          setActiveProject(created);
          setViewStep(1);
          await refreshProjects();
        }
      } catch (e) {
        setBootError((e as Error).message);
      }
    })();
  }, [loadProjectById, refreshProjects]);

  const handleUpdateProject = useCallback(
    (next: ProjectState) => {
      setActiveProject(next);
      setProjects((prev) => {
        const idx = prev.findIndex((p) => p.id === next.id);
        const summary: ProjectSummary = {
          id: next.id,
          title: next.title,
          current_step: next.current_step,
          output_modes: next.output_modes,
          literary_school_id: next.literary_school_id,
          logline: next.selected_logline?.logline || '',
          scene_count: next.scene_cards.length,
          character_count: next.characters.length,
          created_at: next.created_at,
          updated_at: next.updated_at,
        };
        if (idx === -1) return [summary, ...prev];
        const copy = [...prev];
        copy[idx] = summary;
        return copy;
      });
    },
    [],
  );

  const handleCreateProject = async () => {
    try {
      const created = await api.createProject({
        title: `新企划 ${projects.length + 1}`,
        seed_idea: '',
        output_modes: ['novel', 'comic_drama'],
        literary_school_id: 'mckee_cinema',
        visual_style_id: 'guofeng_impasto',
      });
      await refreshProjects();
      setActiveProject(created);
      setViewStep(1);
      setSelectedSceneId('');
      notify('已新建空白企划');
    } catch (e) {
      notify((e as Error).message, 'err');
    }
  };

  if (bootError) {
    return (
      <div className="h-full flex flex-col items-center justify-center p-6 text-center space-y-2">
        <h1 className="text-lg font-semibold text-[var(--accent-signal)]">无法连接后端服务</h1>
        <p className="text-sm text-[var(--ink-muted)] max-w-md">{bootError}</p>
        <p className="text-xs text-[var(--ink-muted)]">
          请确认后端服务已运行在 <code>http://127.0.0.1:8000</code>（或运行根目录 <code>./start.sh</code>）。
        </p>
      </div>
    );
  }

  if (!presets || !settings || !activeProject) {
    return (
      <div className="h-full flex items-center justify-center gap-2 text-sm text-[var(--ink-muted)]">
        <Loader2 className="w-4 h-4 animate-spin" />
        正在开启叙事工坊...
      </div>
    );
  }

  return (
    <div className="h-screen flex flex-col overflow-hidden bg-[var(--bg-canvas)]">
      <TopStepper
        projects={projects}
        activeProjectId={activeProject.id}
        currentStep={viewStep}
        maxReachedStep={Math.max(activeProject.current_step || 1, viewStep)}
        onSelectProject={loadProjectById}
        onCreateProject={handleCreateProject}
        onStepChange={setViewStep}
        onOpenSettings={() => setSettingsOpen(true)}
        onOpenEntities={() => setEntitiesOpen(true)}
        drawerOpen={drawerOpen}
        onToggleDrawer={() => setDrawerOpen((v) => !v)}
        settings={settings}
        providers={presets.providers}
      />

      <div className="flex-1 flex min-h-0 overflow-hidden">
        {drawerOpen && (
          <CanonDrawer
            project={activeProject}
            onUpdateProject={handleUpdateProject}
            onOpenEntities={() => setEntitiesOpen(true)}
            onNotify={notify}
          />
        )}

        <main className="flex-1 overflow-y-auto">
          <LiveActivityBar
            activity={activity}
            busy={busyCount > 0}
            elapsedSec={localElapsed}
            onCancel={handleCancelActivity}
            onDismiss={() => setActivity(null)}
          />
          {errorBanner && (
            <div
              role="alert"
              className="mx-6 mt-4 flex items-start justify-between gap-3 px-4 py-3 rounded border border-[var(--accent-signal)] bg-[var(--accent-signal-soft)] text-xs text-[var(--accent-signal)]"
            >
              <div className="flex items-start gap-2 min-w-0">
                <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
                <span className="leading-relaxed break-words">{errorBanner}</span>
              </div>
              <button
                type="button"
                onClick={() => setErrorBanner(null)}
                aria-label="关闭错误提示"
                className="p-0.5 rounded hover:bg-black/5 cursor-pointer shrink-0"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            </div>
          )}
          {viewStep === 1 && (
            <Step1Brainstorm
              project={activeProject}
              presets={presets}
              onUpdateProject={handleUpdateProject}
              onGoStep={setViewStep}
              onNotify={notify}
            />
          )}
          {viewStep === 2 && (
            <Step2Structure
              project={activeProject}
              presets={presets}
              onUpdateProject={handleUpdateProject}
              onGoStep={setViewStep}
              onNotify={notify}
            />
          )}
          {viewStep === 3 && (
            <Step3WorldResearch
              project={activeProject}
              onUpdateProject={handleUpdateProject}
              onGoStep={setViewStep}
              onNotify={notify}
            />
          )}
          {viewStep === 4 && (
            <Step4Characters
              project={activeProject}
              onUpdateProject={handleUpdateProject}
              onGoStep={setViewStep}
              onNotify={notify}
            />
          )}
          {viewStep === 5 && (
            <Step5PlotBoard
              project={activeProject}
              selectedSceneId={selectedSceneId}
              onSelectScene={setSelectedSceneId}
              onUpdateProject={handleUpdateProject}
              onEnterTheater={(sid) => {
                setSelectedSceneId(sid);
                setViewStep(6);
              }}
              onGoDeliverables={(sid) => {
                setSelectedSceneId(sid);
                setViewStep(7);
              }}
              onNotify={notify}
            />
          )}
          {viewStep === 6 && (
            <Step6Theater
              project={activeProject}
              selectedSceneId={selectedSceneId}
              onSelectScene={setSelectedSceneId}
              onUpdateProject={handleUpdateProject}
              onGoDeliverables={(sid) => {
                setSelectedSceneId(sid);
                setViewStep(7);
              }}
              onNotify={notify}
            />
          )}
          {viewStep === 7 && (
            <Step7Deliverables
              project={activeProject}
              presets={presets}
              selectedSceneId={selectedSceneId}
              onSelectScene={setSelectedSceneId}
              onUpdateProject={handleUpdateProject}
              onGoStep={setViewStep}
              onNotify={notify}
            />
          )}
        </main>
      </div>

      <EntityGlossaryModal
        open={entitiesOpen}
        project={activeProject}
        onClose={() => setEntitiesOpen(false)}
        onUpdateProject={handleUpdateProject}
        onNotify={notify}
      />

      <SettingsModal
        open={settingsOpen}
        onClose={() => setSettingsOpen(false)}
        settings={settings}
        providers={presets.providers}
        routingPresets={presets.routing_presets}
        agentRoles={presets.agent_roles}
        onSettingsRefreshed={setSettings}
        onSaved={(next) => {
          setSettings(next);
          notify('模型与检索配置已保存');
        }}
      />

      {toast && (
        <div
          role="status"
          className={`fixed bottom-5 right-5 z-50 px-4 py-2.5 rounded border text-xs font-medium shadow-sm ${
            toast.tone === 'err'
              ? 'bg-[var(--accent-signal-soft)] border-[var(--accent-signal)] text-[var(--accent-signal)]'
              : 'bg-[var(--bg-stage)] border-[#2D3643] text-white'
          }`}
        >
          {toast.msg}
        </div>
      )}
    </div>
  );
}
export default App;
