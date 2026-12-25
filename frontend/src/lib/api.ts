import type {
  ActivitySnapshot,
  AntiSlopReport,
  CharacterChapterState,
  ClientSettings,
  ComplicationCard,
  EntityCategory,
  EntityRefactorPreview,
  EntityTerm,
  EpistemicFact,
  ForeshadowingAlert,
  ForeshadowingItem,
  NarrativeConfig,
  OutputMode,
  PacingIssue,
  PresetsResponse,
  ProjectState,
  ProjectSummary,
  ProseStyleProfile,
  RebellionProposal,
  ResearchFileMeta,
  SceneCard,
  StyleSampleAnalysis,
  TheaterTurn,
  TraitSliders,
  WorldlineEdge,
} from '../types/studio';

let inFlightCount = 0;
const busyListeners = new Set<(count: number) => void>();

function notifyBusy() {
  for (const fn of busyListeners) {
    fn(inFlightCount);
  }
}

export function subscribeBusy(listener: (count: number) => void): () => void {
  busyListeners.add(listener);
  listener(inFlightCount);
  return () => busyListeners.delete(listener);
}

function shouldTrackBusy(url: string, init?: RequestInit): boolean {
  const method = (init?.method || 'GET').toUpperCase();
  if (method !== 'POST' && method !== 'PUT') return false;
  if (!url.startsWith('/api/projects/')) return false;
  if (url.includes('/activity')) return false;
  return true;
}

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const tracked = shouldTrackBusy(url, init);
  if (tracked) {
    inFlightCount += 1;
    notifyBusy();
  }
  try {
    const res = await fetch(url, {
      headers:
        init?.body instanceof FormData
          ? undefined
          : { 'Content-Type': 'application/json', ...(init?.headers || {}) },
      ...init,
    });
    if (!res.ok) {
      let msg = `请求失败 (${res.status})`;
      try {
        const err = await res.json();
        msg = err.detail || err.message || msg;
      } catch {
        // ignore
      }
      throw new Error(msg);
    }
    return res.json() as Promise<T>;
  } finally {
    if (tracked) {
      inFlightCount = Math.max(0, inFlightCount - 1);
      notifyBusy();
    }
  }
}

export const api = {
  getPresets: () => request<PresetsResponse>('/api/presets'),
  getSettings: () => request<ClientSettings>('/api/settings'),
  updateSettings: (payload: Record<string, unknown>) =>
    request<ClientSettings>('/api/settings', { method: 'PUT', body: JSON.stringify(payload) }),
  testProvider: (payload: { provider_id: string; api_key?: string; base_url?: string; model?: string }) =>
    request<{ ok: boolean; message: string; latency_ms?: number }>('/api/settings/test', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  fetchProviderModels: (payload: { provider_id: string; api_key?: string; base_url?: string }) =>
    request<{
      ok: boolean;
      provider: string;
      models: string[];
      count: number;
      message: string;
      settings?: ClientSettings;
    }>('/api/settings/models', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  listProjects: () => request<ProjectSummary[]>('/api/projects'),
  createProject: (payload: Partial<ProjectState> & { visual_style_id?: string }) =>
    request<ProjectState>('/api/projects', { method: 'POST', body: JSON.stringify(payload) }),
  getProject: (id: string) => request<ProjectState>(`/api/projects/${id}`),
  patchProject: (id: string, payload: Record<string, unknown>) =>
    request<ProjectState>(`/api/projects/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),
  deleteProject: (id: string) =>
    request<{ deleted: boolean }>(`/api/projects/${id}`, { method: 'DELETE' }),
  getActivity: (id: string) => request<ActivitySnapshot>(`/api/projects/${id}/activity`),
  cancelActivity: (id: string) =>
    request<ActivitySnapshot>(`/api/projects/${id}/activity/cancel`, { method: 'POST' }),

  step1Brainstorm: (
    id: string,
    payload: {
      seed_idea: string;
      output_modes?: OutputMode[];
      literary_school_id?: string;
      visual_style_id?: string;
    },
  ) =>
    request<{ project: ProjectState; used_demo: boolean }>(`/api/projects/${id}/step1/brainstorm`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  step1Fuse: (id: string, payload: { option_a_id: string; option_b_id: string; user_note?: string }) =>
    request<{ project: ProjectState; used_demo: boolean }>(`/api/projects/${id}/step1/fuse`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  step1Select: (id: string, option_id: string) =>
    request<{ project: ProjectState }>(`/api/projects/${id}/step1/select`, {
      method: 'POST',
      body: JSON.stringify({ option_id }),
    }),

  step2Generate: (id: string, narrative_config: NarrativeConfig) =>
    request<{ project: ProjectState; used_demo: boolean }>(`/api/projects/${id}/step2/generate`, {
      method: 'POST',
      body: JSON.stringify({ narrative_config }),
    }),
  step2Reorder: (id: string, ordered_ids: string[]) =>
    request<{ project: ProjectState }>(`/api/projects/${id}/step2/reorder`, {
      method: 'PUT',
      body: JSON.stringify({ ordered_ids }),
    }),

  step3Generate: (id: string) =>
    request<{ project: ProjectState; used_demo: boolean }>(`/api/projects/${id}/step3/generate`, {
      method: 'POST',
    }),
  uploadResearchFile: (id: string, file: File) => {
    const fd = new FormData();
    fd.append('file', file);
    return request<{ file: ResearchFileMeta }>(`/api/projects/${id}/research/upload`, {
      method: 'POST',
      body: fd,
    });
  },
  listResearchFiles: (id: string) => request<ResearchFileMeta[]>(`/api/projects/${id}/research/files`),
  step3RunResearch: (id: string, payload: { topic?: string; realism_dial?: number }) =>
    request<{ project: ProjectState; used_demo: boolean }>(`/api/projects/${id}/step3/research/run`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  step3SelectDossierOption: (id: string, dossierId: string, option_id: string) =>
    request<{ project: ProjectState }>(`/api/projects/${id}/step3/dossier/${dossierId}/select`, {
      method: 'POST',
      body: JSON.stringify({ option_id }),
    }),

  step4Generate: (id: string) =>
    request<{ project: ProjectState; used_demo: boolean }>(`/api/projects/${id}/step4/generate`, {
      method: 'POST',
    }),
  step4TuneCharacter: (id: string, charId: string, trait_sliders: TraitSliders) =>
    request<{ project: ProjectState }>(`/api/projects/${id}/step4/character/${charId}/tune`, {
      method: 'POST',
      body: JSON.stringify({ trait_sliders }),
    }),

  step5Generate: (id: string) =>
    request<{ project: ProjectState; issues: PacingIssue[]; used_demo: boolean }>(
      `/api/projects/${id}/step5/generate`,
      { method: 'POST' },
    ),
  step5Optimize: (id: string, payload?: { fix_action?: string; target_scene_id?: string | null }) =>
    request<{ project: ProjectState; issues: PacingIssue[]; message: string }>(
      `/api/projects/${id}/step5/optimize`,
      { method: 'POST', body: JSON.stringify(payload || {}) },
    ),
  step5UpdateEpistemic: (id: string, epistemic_facts: EpistemicFact[]) =>
    request<{ project: ProjectState }>(`/api/projects/${id}/step5/epistemic`, {
      method: 'PUT',
      body: JSON.stringify({ epistemic_facts }),
    }),

  saveWorldlineGraph: (
    id: string,
    payload: { scene_cards: SceneCard[]; worldline_edges: WorldlineEdge[]; sync_order_by_x?: boolean },
  ) =>
    request<{ project: ProjectState }>(`/api/projects/${id}/worldline/graph`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
  addWorldlineNode: (
    id: string,
    payload: { title: string; strand?: string; after_scene_id?: string; given_circumstances?: string },
  ) =>
    request<{ project: ProjectState; scene: SceneCard }>(`/api/projects/${id}/worldline/node`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  forkWorldlineBranch: (id: string, payload: { source_scene_id: string; branch_idea?: string }) =>
    request<{ project: ProjectState; scene: SceneCard }>(`/api/projects/${id}/worldline/fork`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  adoptWorldlineBranch: (id: string, sceneId: string) =>
    request<{ project: ProjectState; message: string }>(`/api/projects/${id}/worldline/adopt/${sceneId}`, {
      method: 'POST',
    }),
  deleteWorldlineNode: (id: string, sceneId: string) =>
    request<{ project: ProjectState }>(`/api/projects/${id}/worldline/node/${sceneId}`, {
      method: 'DELETE',
    }),
  expandWorldline: (id: string, add_count = 4) =>
    request<{ project: ProjectState; added_count: number; used_demo: boolean }>(
      `/api/projects/${id}/worldline/expand`,
      { method: 'POST', body: JSON.stringify({ add_count }) },
    ),

  updateProseStyle: (id: string, profile: ProseStyleProfile) =>
    request<{ project: ProjectState }>(`/api/projects/${id}/style`, {
      method: 'PUT',
      body: JSON.stringify(profile),
    }),
  lockProseStyle: (id: string, scene_id: string) =>
    request<{ project: ProjectState }>(`/api/projects/${id}/style/lock`, {
      method: 'POST',
      body: JSON.stringify({ scene_id }),
    }),
  unlockProseStyle: (id: string) =>
    request<{ project: ProjectState }>(`/api/projects/${id}/style/unlock`, {
      method: 'POST',
    }),

  theaterCreateTake: (id: string, sceneId: string, mood_directive: string) =>
    request<{ project: ProjectState }>(`/api/projects/${id}/scenes/${sceneId}/theater/take`, {
      method: 'POST',
      body: JSON.stringify({ mood_directive }),
    }),
  theaterSetActive: (id: string, sceneId: string, take_id: string) =>
    request<{ project: ProjectState }>(`/api/projects/${id}/scenes/${sceneId}/theater/active`, {
      method: 'PUT',
      body: JSON.stringify({ take_id }),
    }),
  theaterComplications: (id: string, sceneId: string) =>
    request<{ cards: ComplicationCard[] }>(`/api/projects/${id}/scenes/${sceneId}/theater/complications`, {
      method: 'POST',
    }),
  theaterIntervene: (
    id: string,
    sceneId: string,
    payload: {
      kind: 'director_event' | 'director_whisper' | 'human_cameo';
      content: string;
      target_character_id?: string;
      speaker_id?: string;
    },
  ) =>
    request<{ project: ProjectState; added_turns: TheaterTurn[] }>(
      `/api/projects/${id}/scenes/${sceneId}/theater/intervene`,
      { method: 'POST', body: JSON.stringify(payload) },
    ),
  theaterRebellion: (id: string, sceneId: string, choice: 'adapt' | 'pressure') =>
    request<{ project: ProjectState; message: string }>(
      `/api/projects/${id}/scenes/${sceneId}/theater/rebellion`,
      { method: 'POST', body: JSON.stringify({ choice }) },
    ),

  async theaterStream(
    id: string,
    sceneId: string,
    payload: { take_id?: string; mood_directive?: string; max_turns?: number },
    handlers: {
      onTurn: (turn: TheaterTurn) => void;
      onRebellion: (reb: RebellionProposal) => void;
      onStatus?: (msg: string) => void;
      onDone: () => void;
      onError: (msg: string) => void;
    },
  ) {
    const res = await fetch(`/api/projects/${id}/scenes/${sceneId}/theater/stream`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    if (!res.ok || !res.body) {
      handlers.onError(`剧场流式连接失败 (${res.status})`);
      return;
    }
    const reader = res.body.getReader();
    const decoder = new TextDecoder('utf-8');
    let buffer = '';
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const blocks = buffer.split('\n\n');
      buffer = blocks.pop() || '';
      for (const block of blocks) {
        const lines = block.split('\n');
        let evt = 'message';
        let dataStr = '';
        for (const line of lines) {
          if (line.startsWith('event:')) evt = line.slice(6).trim();
          if (line.startsWith('data:')) dataStr += line.slice(5).trim();
        }
        if (!dataStr) continue;
        try {
          const parsed = JSON.parse(dataStr);
          if (evt === 'turn') handlers.onTurn(parsed as TheaterTurn);
          else if (evt === 'rebellion') handlers.onRebellion(parsed as RebellionProposal);
          else if (evt === 'status') handlers.onStatus?.(parsed.message || '');
          else if (evt === 'done') handlers.onDone();
          else if (evt === 'error') handlers.onError(parsed.message || '推演出错');
        } catch {
          // ignore malformed chunk
        }
      }
    }
  },

  generateDeliverables: (id: string, sceneId: string, modes?: OutputMode[], style_instruction?: string) =>
    request<{ project: ProjectState }>(`/api/projects/${id}/scenes/${sceneId}/deliverables/generate`, {
      method: 'POST',
      body: JSON.stringify({ modes, style_instruction: style_instruction || '' }),
    }),
  expandChapterProse: (
    id: string,
    sceneId: string,
    payload: {
      focus: 'environment' | 'objects' | 'psychology' | 'full';
      target_words?: number;
      as_candidate?: boolean;
    },
  ) =>
    request<{ project: ProjectState; as_candidate?: boolean }>(
      `/api/projects/${id}/scenes/${sceneId}/deliverables/expand`,
      { method: 'POST', body: JSON.stringify(payload) },
    ),
  criticsReview: (id: string, sceneId: string) =>
    request<{ project: ProjectState }>(`/api/projects/${id}/scenes/${sceneId}/critics/review`, {
      method: 'POST',
    }),
  criticsPatch: (id: string, sceneId: string, as_candidate?: boolean) =>
    request<{ project: ProjectState; as_candidate?: boolean }>(
      `/api/projects/${id}/scenes/${sceneId}/critics/patch`,
      {
        method: 'POST',
        body: JSON.stringify(as_candidate !== undefined ? { as_candidate } : {}),
      },
    ),

  // Manual edit, safe diff lock, selection rewrite & rollback
  saveManualDeliverable: (
    id: string,
    sceneId: string,
    payload: {
      novel_prose?: string;
      screenplay_text?: string;
      manual_locked?: boolean;
      summary?: string;
    },
  ) =>
    request<{ project: ProjectState }>(`/api/projects/${id}/scenes/${sceneId}/deliverables/manual`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
  rewriteSelection: (
    id: string,
    sceneId: string,
    payload: {
      selected_text: string;
      mode: 'environment' | 'objects' | 'psychology' | 'anti_slop' | 'custom';
      instruction?: string;
    },
  ) =>
    request<{ project: ProjectState; rewritten_span: string }>(
      `/api/projects/${id}/scenes/${sceneId}/deliverables/rewrite-selection`,
      { method: 'POST', body: JSON.stringify(payload) },
    ),
  resolveCandidate: (id: string, sceneId: string, action: 'accept' | 'reject') =>
    request<{ project: ProjectState }>(
      `/api/projects/${id}/scenes/${sceneId}/deliverables/candidate/resolve`,
      { method: 'POST', body: JSON.stringify({ action }) },
    ),
  rollbackRevision: (id: string, sceneId: string, revisionId: string) =>
    request<{ project: ProjectState }>(
      `/api/projects/${id}/scenes/${sceneId}/deliverables/rollback/${revisionId}`,
      { method: 'POST' },
    ),

  // Continuity Ledger
  getContinuity: (id: string, current_chapter_order?: number) =>
    request<{
      character_states: CharacterChapterState[];
      foreshadowing: ForeshadowingItem[];
      foreshadowing_alerts: ForeshadowingAlert[];
    }>(
      `/api/projects/${id}/continuity${current_chapter_order ? `?current_chapter_order=${current_chapter_order}` : ''}`,
    ),
  saveContinuityStates: (id: string, character_states: CharacterChapterState[]) =>
    request<{ project: ProjectState; foreshadowing_alerts: ForeshadowingAlert[] }>(
      `/api/projects/${id}/continuity/states`,
      { method: 'PUT', body: JSON.stringify({ character_states }) },
    ),
  saveContinuityForeshadowing: (id: string, foreshadowing: ForeshadowingItem[]) =>
    request<{ project: ProjectState; foreshadowing_alerts: ForeshadowingAlert[] }>(
      `/api/projects/${id}/continuity/foreshadowing`,
      { method: 'PUT', body: JSON.stringify({ foreshadowing }) },
    ),
  extractContinuity: (id: string, sceneId: string) =>
    request<{
      project: ProjectState;
      extracted_states: CharacterChapterState[];
      foreshadowing_updates: Array<{ id: string; title: string; status: string; payoff_note: string }>;
      foreshadowing_alerts: ForeshadowingAlert[];
    }>(`/api/projects/${id}/scenes/${sceneId}/continuity/extract`, { method: 'POST' }),

  // Anti-Slop & Sample Style Imitation
  analyzeStyleSample: (
    id: string,
    payload: { sample_text: string; sample_title?: string; apply_to_profile?: boolean },
  ) =>
    request<{ project: ProjectState; analysis: StyleSampleAnalysis }>(
      `/api/projects/${id}/style/analyze-sample`,
      { method: 'POST', body: JSON.stringify(payload) },
    ),
  scanAntiSlop: (id: string, sceneId: string) =>
    request<AntiSlopReport>(`/api/projects/${id}/scenes/${sceneId}/anti-slop/scan`, { method: 'POST' }),
  cleanAntiSlop: (id: string, sceneId: string, as_candidate = true) =>
    request<{ project: ProjectState; before_report: AntiSlopReport; after_report: AntiSlopReport }>(
      `/api/projects/${id}/scenes/${sceneId}/anti-slop/clean`,
      { method: 'POST', body: JSON.stringify({ as_candidate }) },
    ),

  // Entity Variable Glossary & Global Refactor
  listEntities: (id: string) =>
    request<{ entities: EntityTerm[]; project: ProjectState }>(`/api/projects/${id}/entities`),
  createEntity: (
    id: string,
    payload: {
      category: EntityCategory;
      canonical_name: string;
      aliases?: string[];
      en_name?: string;
      visual_anchor_en?: string;
      voice_profile_id?: string;
      description?: string;
    },
  ) =>
    request<{ entity: EntityTerm; project: ProjectState }>(`/api/projects/${id}/entities`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  updateEntity: (
    id: string,
    entityId: string,
    payload: Partial<Pick<EntityTerm, 'category' | 'canonical_name' | 'aliases' | 'en_name' | 'visual_anchor_en' | 'voice_profile_id' | 'description' | 'locked'>>,
  ) =>
    request<{ entity: EntityTerm; project: ProjectState }>(
      `/api/projects/${id}/entities/${entityId}`,
      { method: 'PUT', body: JSON.stringify(payload) },
    ),
  deleteEntity: (id: string, entityId: string) =>
    request<{ deleted: boolean; project: ProjectState }>(
      `/api/projects/${id}/entities/${entityId}`,
      { method: 'DELETE' },
    ),
  previewEntityRefactor: (
    id: string,
    entityId: string,
    payload: { new_name: string; new_en_name?: string; alias_map?: Record<string, string>; scopes?: string[] },
  ) =>
    request<EntityRefactorPreview>(
      `/api/projects/${id}/entities/${entityId}/refactor/preview`,
      { method: 'POST', body: JSON.stringify(payload) },
    ),
  applyEntityRefactor: (
    id: string,
    entityId: string,
    payload: { new_name: string; new_en_name?: string; alias_map?: Record<string, string>; scopes?: string[] },
  ) =>
    request<{
      report: { total_occurrences: number; affected_fields: number; snapshots_created: number };
      project: ProjectState;
    }>(`/api/projects/${id}/entities/${entityId}/refactor/apply`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  exportUrl: (
    id: string,
    format: 'markdown' | 'json' | 'storyboard_csv' | 'av_handoff',
    sceneId?: string,
  ) =>
    `/api/projects/${id}/export?format=${format}${sceneId ? `&scene_id=${encodeURIComponent(sceneId)}` : ''}`,
};
