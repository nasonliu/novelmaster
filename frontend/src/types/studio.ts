export type OutputMode = 'novel' | 'screenplay' | 'comic_drama';

export interface LiterarySchool {
  id: string;
  name: string;
  theorists: string;
  summary: string;
  rules: string[];
}

export interface VisualStylePreset {
  id: string;
  name: string;
  aspect_ratio: string;
  style_prompt_zh: string;
  style_prompt_en: string;
  negative_prompt: string;
}

export interface NarrativeOptionItem {
  id: string;
  name: string;
  desc: string;
  theory?: string;
}

export interface BookScalePreset {
  id: 'short_story' | 'novella' | 'novel_standard' | 'serial_epic';
  name: string;
  target_total_words: number;
  planned_chapters: number;
  batch_chapters: number;
  chapter_word_target: number;
  desc: string;
}

export interface BookLengthConfig {
  scale_preset: 'short_story' | 'novella' | 'novel_standard' | 'serial_epic';
  target_total_words: number;
  planned_chapters: number;
  batch_chapters: number;
  chapter_word_target: number;
}

export interface ProseStylePreset {
  id: string;
  name: string;
  category?: string;
  reference_flavor?: string;
  desc: string;
  directive: string;
}

export interface ProseStyleProfile {
  preset_id: string;
  sentence_rhythm: number;
  sensory_density: number;
  dialogue_ratio: number;
  environment_depth: number;
  object_texture: number;
  era_atmosphere: number;
  psychology_depth: number;
  custom_notes: string;
  locked: boolean;
  calibrated_scene_id: string;
  style_anchor_excerpt: string;
  banned_phrases?: string[];
  preferred_motifs?: string[];
  anti_slop_strictness?: number;
  imitation_summary?: string;
  imitation_rules?: string[];
  imitation_sample_title?: string;
}

export type EntityCategory = 'character' | 'location' | 'prop' | 'term' | 'faction';

export interface EntityTerm {
  id: string;
  category: EntityCategory;
  canonical_name: string;
  aliases: string[];
  former_names: string[];
  en_name: string;
  visual_anchor_en: string;
  voice_profile_id: string;
  description: string;
  linked_asset_id: string;
  locked: boolean;
}

export interface EntityRefactorSample {
  path: string;
  before: string;
  after: string;
  count: number;
}

export interface EntityRefactorScopeBucket {
  scope: string;
  label: string;
  count: number;
  fields: number;
  samples: EntityRefactorSample[];
}

export interface EntityRefactorPreview {
  entity_id: string;
  old_name: string;
  new_name: string;
  old_en_name: string;
  new_en_name: string;
  total_occurrences: number;
  affected_fields: number;
  by_scope: EntityRefactorScopeBucket[];
  warnings: string[];
}

export interface CharacterChapterState {
  id: string;
  scene_id: string;
  chapter_order: number;
  character_id: string;
  character_name: string;
  location: string;
  physical_status: string;
  emotional_state: string;
  stance_changes: string;
  inventory: string[];
  note: string;
}

export interface ForeshadowingAlert {
  id: string;
  title: string;
  status: 'planted' | 'reinforced' | 'paid_off' | 'overdue';
  plant_chapter: number;
  effective_due_chapter: number;
  active_chapter: number;
  alert_level: 'paid_off' | 'overdue' | 'due_now' | 'upcoming' | 'ok';
  detail_note: string;
  payoff_note: string;
}

export interface RevisionSnapshot {
  id: string;
  created_at: string;
  source: string;
  summary: string;
  novel_prose: string;
  screenplay_text: string;
  word_count: number;
}

export interface AntiSlopHit {
  phrase: string;
  category: string;
  count: number;
  samples: string[];
}

export interface FormerNameLeak {
  entity_id: string;
  old_name: string;
  canonical_name: string;
  count: number;
  samples: string[];
}

export interface AntiSlopReport {
  scene_id?: string;
  total_hits: number;
  slop_score: number;
  hits: AntiSlopHit[];
  former_name_leaks: FormerNameLeak[];
}

export interface StyleSampleAnalysis {
  preset_id?: string;
  sentence_rhythm?: number;
  sensory_density?: number;
  dialogue_ratio?: number;
  environment_depth?: number;
  object_texture?: number;
  era_atmosphere?: number;
  psychology_depth?: number;
  imitation_summary?: string;
  imitation_rules?: string[];
  preferred_motifs?: string[];
  banned_phrases?: string[];
  style_anchor_excerpt?: string;
  imitation_sample_title?: string;
}

export interface WorldlineEdge {
  id: string;
  source_id: string;
  target_id: string;
  edge_type: 'causal' | 'branch' | 'flashback' | 'foreshadow';
  label: string;
}

export interface ProviderPreset {
  id: string;
  name: string;
  protocol: string;
  base_url: string;
  models: string[];
  default_model: string;
  requires_key: boolean;
  note: string;
}

export interface RoutingPreset {
  id: string;
  name: string;
  desc: string;
  roles: Record<string, { provider: string; model: string }>;
}

export interface AgentRoleMeta {
  id: string;
  label: string;
  desc: string;
}

export interface PresetsResponse {
  literary_schools: LiterarySchool[];
  visual_styles: VisualStylePreset[];
  book_scales: BookScalePreset[];
  prose_styles: ProseStylePreset[];
  narrative_options: {
    pov_modes: NarrativeOptionItem[];
    timeline_modes: NarrativeOptionItem[];
    structure_skeletons: NarrativeOptionItem[];
  };
  starter_inspirations: { label: string; seed: string }[];
  providers: ProviderPreset[];
  routing_presets: RoutingPreset[];
  agent_roles: AgentRoleMeta[];
}

export interface ClientSettings {
  active_provider: string;
  routing_preset: string;
  use_per_role_routing: boolean;
  role_routing: Record<string, { provider: string; model: string }>;
  providers: Record<
    string,
    {
      has_api_key: boolean;
      api_key_masked: string;
      base_url: string;
      default_model: string;
      fetched_models: string[];
      enabled: boolean;
    }
  >;
  web_search: {
    enable_web_search: boolean;
    has_tavily_key: boolean;
    tavily_key_masked: string;
    has_bocha_key: boolean;
    bocha_key_masked: string;
  };
}

export interface LoglineOption {
  id: string;
  title: string;
  logline: string;
  core_conflict: string;
  moral_dilemma: string;
  protagonist_hook: string;
  visual_selling_point: string;
  genre_tags: string[];
  theory_notes: string;
}

export interface NarrativeConfig {
  pov_mode: 'single_limited' | 'multi_pov' | 'rashomon_unreliable' | 'omniscient';
  timeline_modes: string[];
  structure_skeleton: 'mckee_three_act' | 'kishotenketsu' | 'classical_episodic' | 'short_drama_hooks';
  episode_count: number;
}

export interface FabulaEvent {
  id: string;
  chrono_order: number;
  time_label: string;
  strand: string;
  title: string;
  summary: string;
  key_characters: string[];
  causal_trigger: string;
}

export interface DiscourseUnit {
  id: string;
  discourse_order: number;
  fabula_event_id: string;
  label: string;
  narrative_device: string;
  pov_character_name: string;
  duration_mode: 'summary' | 'scene' | 'pause' | 'ellipsis';
  rationale: string;
}

export interface WorldRule {
  id: string;
  domain: string;
  title: string;
  rule_statement: string;
  social_consequence: string;
  iceberg_hidden_layer: string;
}

export interface VerifiedFact {
  fact: string;
  source: string;
  confidence: 'high' | 'medium' | 'inferred';
}

export interface TransmutationOption {
  id: string;
  label: string;
  realism_level: number;
  description: string;
  adaptation_technique: string;
  canonical_result: string;
}

export interface ResearchDossier {
  id: string;
  topic: string;
  category: string;
  gap_question: string;
  verified_facts: VerifiedFact[];
  anachronism_guards: string[];
  transmutation_options: TransmutationOption[];
  selected_option_id: string | null;
  locked_canon_note: string;
  iceberg_sensory_slices: string[];
  source_mode: string;
}

export interface SceneVisualAsset {
  id: string;
  name: string;
  era_and_location: string;
  scene_description: string;
  lighting_mood: string;
  researched_details: string[];
  concept_prompt_zh: string;
  concept_prompt_en: string;
  negative_prompt: string;
  visual_anchor_en: string;
}

export interface PropVisualAsset {
  id: string;
  name: string;
  narrative_function: string;
  prop_description: string;
  concept_prompt_zh: string;
  concept_prompt_en: string;
  negative_prompt: string;
  visual_anchor_en: string;
}

export interface TraitSliders {
  restraint: number;
  candor: number;
  empathy: number;
  impulsiveness: number;
}

export interface RelationshipEdge {
  target_name: string;
  attitude: string;
  tension_source: string;
}

export interface CharacterProfile {
  id: string;
  name: string;
  role_tier: 'round_lead' | 'round_support' | 'flat_npc';
  archetype: string;
  background: string;
  ghost_wound: string;
  core_lie: string;
  want: string;
  need: string;
  arc_type: string;
  idiolect: string;
  trait_sliders: TraitSliders;
  relationships: RelationshipEdge[];
  private_agenda: string;
  appearance_description: string;
  costume_and_props: string;
  signature_palette: string;
  concept_prompt_zh: string;
  concept_prompt_en: string;
  turnaround_sheet_prompt_zh: string;
  turnaround_sheet_prompt_en: string;
  negative_prompt: string;
  visual_anchor_en: string;
}

export interface ForeshadowingItem {
  id: string;
  title: string;
  plant_scene_id: string;
  reinforce_scene_ids: string[];
  payoff_scene_id: string;
  due_chapter?: number;
  payoff_note?: string;
  status: 'planted' | 'reinforced' | 'paid_off' | 'overdue';
  detail_note: string;
}

export type EpistemicStatus = 'unknown' | 'suspected' | 'believed_false' | 'known';

export interface EpistemicFact {
  id: string;
  label: string;
  objective_truth: string;
  character_states: Record<string, EpistemicStatus>;
  false_beliefs: Record<string, string>;
}

export interface SceneCard {
  id: string;
  discourse_order: number;
  fabula_event_id: string;
  title: string;
  strand: string;
  location_asset_id: string;
  pov_character_id: string;
  participant_ids: string[];
  scene_tier: 'S' | 'A' | 'B';
  value_axis: string;
  value_start: '+' | '-';
  value_end: '+' | '-';
  tension_score: number;
  duration_mode: 'summary' | 'scene' | 'pause' | 'ellipsis';
  given_circumstances: string;
  inciting_pressure: string;
  attached_dossier_ids: string[];
  attached_foreshadowing_ids: string[];
  objective_summary: string;
  graph_x?: number | null;
  graph_y?: number | null;
  worldline_status?: 'sacred' | 'branch' | 'pruned';
  parent_scene_id?: string;
  outdated?: boolean;
}

export interface TheaterTurn {
  turn_index: number;
  speaker_id: string;
  speaker_name: string;
  kind: 'character' | 'director_event' | 'director_whisper' | 'human_cameo';
  internal_subtext: string;
  external_action: string;
  dialogue: string;
  target_character_id?: string | null;
  value_progress_note: string;
}

export interface RebellionProposal {
  triggered: boolean;
  rebel_character_name: string;
  reason: string;
  original_plan: string;
  emergent_direction: string;
  option_adapt_summary: string;
  option_pressure_summary: string;
  resolution: 'adapt' | 'pressure' | null;
}

export interface TheaterTake {
  id: string;
  label: string;
  mood_directive: string;
  turns: TheaterTurn[];
  completed: boolean;
  value_turn_achieved: boolean;
  rebellion: RebellionProposal | null;
  created_at: string;
}

export interface StoryboardShot {
  shot_number: number;
  duration_sec: number;
  shot_size: string;
  camera_angle: string;
  camera_movement: string;
  visual_focus: string;
  storyboard_script_prompt: string;
  frame_image_prompt_zh: string;
  frame_image_prompt_en: string;
  end_frame_image_prompt_en: string;
  negative_prompt: string;
  i2v_motion_prompt_zh: string;
  i2v_motion_prompt_en: string;
  speaker_name: string;
  dialogue_line: string;
  voice_direction: string;
  narration: string;
  sfx: string;
  bgm_mood: string;
  present_character_names: string[];
}

export interface StoryboardSheetPrompt {
  panel_count: 4 | 9;
  grid_prompt_zh: string;
  grid_prompt_en: string;
  negative_prompt: string;
}

export interface CriticIssue {
  excerpt: string;
  problem: string;
  fix_suggestion: string;
}

export interface CriticScore {
  critic_name: string;
  dimension: 'structure' | 'ooc' | 'research' | 'anti_slop';
  score: number;
  verdict: string;
  issues: CriticIssue[];
}

export interface SceneDeliverable {
  scene_id: string;
  source_take_id: string;
  novel_prose: string;
  novel_word_count: number;
  screenplay_text: string;
  comic_drama_title: string;
  opening_hook_3s: string;
  cliffhanger_ending: string;
  storyboard_grid_prompt: StoryboardSheetPrompt | null;
  shots: StoryboardShot[];
  critics: CriticScore[];
  used_demo: boolean;
  manual_edited?: boolean;
  manual_locked?: boolean;
  pending_candidate_prose?: string;
  pending_candidate_label?: string;
  revisions?: RevisionSnapshot[];
}

export interface ProjectSummary {
  id: string;
  title: string;
  current_step: number;
  output_modes: OutputMode[];
  literary_school_id: string;
  logline: string;
  scene_count: number;
  character_count: number;
  created_at: string;
  updated_at: string;
}

export interface ProjectState {
  id: string;
  title: string;
  seed_idea: string;
  current_step: number;
  output_modes: OutputMode[];
  literary_school_id: string;
  realism_dial: number;
  visual_style_lock: VisualStylePreset;
  logline_options: LoglineOption[];
  selected_logline: LoglineOption | null;
  narrative_config: NarrativeConfig;
  fabula_events: FabulaEvent[];
  discourse_units: DiscourseUnit[];
  world_rules: WorldRule[];
  research_dossiers: ResearchDossier[];
  scene_assets: SceneVisualAsset[];
  prop_assets: PropVisualAsset[];
  characters: CharacterProfile[];
  foreshadowing: ForeshadowingItem[];
  epistemic_facts: EpistemicFact[];
  scene_cards: SceneCard[];
  worldline_edges: WorldlineEdge[];
  character_states?: CharacterChapterState[];
  entity_glossary?: EntityTerm[];
  takes_by_scene: Record<string, TheaterTake[]>;
  active_take_by_scene: Record<string, string>;
  deliverables_by_scene: Record<string, SceneDeliverable>;
  prose_style_profile: ProseStyleProfile;
  book_length: BookLengthConfig;
  last_engine_mode: string;
  created_at: string;
  updated_at: string;
}

export interface PacingIssue {
  id: string;
  severity: 'warning' | 'tip';
  category: string;
  title: string;
  detail: string;
  target_scene_id?: string | null;
  fix_label: string;
  fix_action: string;
}

export interface ResearchFileMeta {
  id: string;
  project_id: string;
  filename: string;
  size_bytes: number;
  char_count: number;
  preview: string;
  created_at: string;
}

export interface ComplicationCard {
  id: string;
  title: string;
  kind: 'director_event' | 'director_whisper';
  content: string;
  theory_tag: string;
}

export interface ActivityEvent {
  time: string;
  text: string;
}

export interface ActivitySnapshot {
  active: boolean;
  run_id: string;
  task_name: string;
  task_label: string;
  role_label: string;
  provider_id: string;
  model: string;
  status: 'idle' | 'running' | 'done' | 'error' | 'cancelled';
  phase: string;
  phase_label: string;
  message: string;
  elapsed_sec: number;
  reasoning_chars: number;
  output_chars: number;
  reasoning_tail: string;
  output_tail: string;
  events: ActivityEvent[];
}
