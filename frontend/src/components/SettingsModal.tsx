import { useState, useEffect, useRef, useCallback } from 'react';
import { X, CheckCircle2, AlertCircle, Loader2, RefreshCw } from 'lucide-react';
import { api } from '../lib/api';
import type { AgentRoleMeta, ClientSettings, ProviderPreset, RoutingPreset } from '../types/studio';

const CUSTOM_MODEL_SENTINEL = '__custom__';

interface SettingsModalProps {
  open: boolean;
  onClose: () => void;
  settings: ClientSettings;
  providers: ProviderPreset[];
  routingPresets: RoutingPreset[];
  agentRoles: AgentRoleMeta[];
  onSaved: (next: ClientSettings) => void;
  onSettingsRefreshed?: (next: ClientSettings) => void;
}

export function SettingsModal({
  open,
  onClose,
  settings,
  providers,
  routingPresets,
  agentRoles,
  onSaved,
  onSettingsRefreshed,
}: SettingsModalProps) {
  const [activeProvider, setActiveProvider] = useState(settings.active_provider);
  const [usePerRole, setUsePerRole] = useState(settings.use_per_role_routing);
  const [routingPreset, setRoutingPreset] = useState(settings.routing_preset);
  const [roleRouting, setRoleRouting] = useState(settings.role_routing);
  const [keyInputs, setKeyInputs] = useState<Record<string, string>>({});
  const [baseUrls, setBaseUrls] = useState<Record<string, string>>({});
  const [models, setModels] = useState<Record<string, string>>({});
  const [fetchedByProvider, setFetchedByProvider] = useState<Record<string, string[]>>({});
  const [customModelMode, setCustomModelMode] = useState<Record<string, boolean>>({});
  const [customRoleModelMode, setCustomRoleModelMode] = useState<Record<string, boolean>>({});
  const [fetchingModels, setFetchingModels] = useState(false);
  const [fetchStatus, setFetchStatus] = useState<{ ok: boolean; message: string } | null>(null);
  const [enableWeb, setEnableWeb] = useState(settings.web_search.enable_web_search);
  const [tavilyKey, setTavilyKey] = useState('');
  const [bochaKey, setBochaKey] = useState('');
  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState<{ ok: boolean; message: string } | null>(null);
  const [saving, setSaving] = useState(false);
  const autoFetchedRef = useRef<Set<string>>(new Set());
  const wasOpenRef = useRef(false);

  useEffect(() => {
    if (!open) {
      wasOpenRef.current = false;
      autoFetchedRef.current.clear();
      return;
    }
    if (wasOpenRef.current) return;
    wasOpenRef.current = true;
    setActiveProvider(settings.active_provider);
    setUsePerRole(settings.use_per_role_routing);
    setRoutingPreset(settings.routing_preset);
    setRoleRouting(settings.role_routing);
    setEnableWeb(settings.web_search.enable_web_search);
    const nextUrls: Record<string, string> = {};
    const nextModels: Record<string, string> = {};
    const nextFetched: Record<string, string[]> = {};
    for (const p of providers) {
      nextUrls[p.id] = settings.providers[p.id]?.base_url || p.base_url;
      nextModels[p.id] = settings.providers[p.id]?.default_model || p.default_model;
      nextFetched[p.id] = settings.providers[p.id]?.fetched_models || [];
    }
    setBaseUrls(nextUrls);
    setModels(nextModels);
    setFetchedByProvider(nextFetched);
    setCustomModelMode({});
    setCustomRoleModelMode({});
    setKeyInputs({});
    setTavilyKey('');
    setBochaKey('');
    setTestResult(null);
    setFetchStatus(null);
  }, [open, settings, providers]);

  const handleFetchModels = useCallback(
    async (pid: string, overrideKey?: string, overrideBase?: string) => {
      setFetchingModels(true);
      setFetchStatus(null);
      try {
        const res = await api.fetchProviderModels({
          provider_id: pid,
          api_key: overrideKey ?? (keyInputs[pid] || undefined),
          base_url: overrideBase ?? baseUrls[pid],
        });
        setFetchStatus({ ok: res.ok, message: res.message });
        if (res.ok && res.models.length > 0) {
          setFetchedByProvider((prev) => ({ ...prev, [pid]: res.models }));
          setModels((prev) => ({ ...prev, [pid]: prev[pid] || res.models[0] }));
          if (res.settings && onSettingsRefreshed) {
            onSettingsRefreshed(res.settings);
          }
        }
      } catch (e) {
        setFetchStatus({ ok: false, message: (e as Error).message });
      } finally {
        setFetchingModels(false);
      }
    },
    [keyInputs, baseUrls, onSettingsRefreshed],
  );

  // Auto-fetch once per session when opening a saved provider that has no fetched_models cached yet
  useEffect(() => {
    if (!open || activeProvider === 'demo') return;
    const saved = settings.providers[activeProvider];
    const cached = fetchedByProvider[activeProvider] || saved?.fetched_models || [];
    if (saved?.has_api_key && cached.length === 0 && !autoFetchedRef.current.has(activeProvider)) {
      autoFetchedRef.current.add(activeProvider);
      void handleFetchModels(activeProvider, undefined, saved.base_url);
    }
  }, [open, activeProvider, settings.providers, fetchedByProvider, handleFetchModels]);

  if (!open) return null;

  const selectedMeta = providers.find((p) => p.id === activeProvider) || providers[0];
  const storedCfg = settings.providers[activeProvider];
  const fetchedList = fetchedByProvider[activeProvider] || [];
  const presetExtras = (selectedMeta?.models || []).filter((m) => !fetchedList.includes(m));
  const currentModelValue = models[activeProvider] || '';
  const isCustomActive = Boolean(customModelMode[activeProvider]);
  const modelInLists =
    fetchedList.includes(currentModelValue) || presetExtras.includes(currentModelValue);

  const handleApplyPreset = (presetId: string) => {
    setRoutingPreset(presetId);
    const preset = routingPresets.find((r) => r.id === presetId);
    if (preset) {
      setRoleRouting({ ...preset.roles });
      setUsePerRole(true);
    }
  };

  const handleTest = async () => {
    setTesting(true);
    setTestResult(null);
    try {
      const res = await api.testProvider({
        provider_id: activeProvider,
        api_key: keyInputs[activeProvider] || undefined,
        base_url: baseUrls[activeProvider],
        model: models[activeProvider],
      });
      setTestResult(res);
    } catch (e) {
      setTestResult({ ok: false, message: (e as Error).message });
    } finally {
      setTesting(false);
    }
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      const providersPayload: Record<string, Record<string, unknown>> = {};
      for (const p of providers) {
        providersPayload[p.id] = {
          base_url: baseUrls[p.id],
          default_model: models[p.id],
          enabled: p.id === activeProvider || Boolean(settings.providers[p.id]?.has_api_key || keyInputs[p.id]),
        };
        if (keyInputs[p.id]?.trim()) {
          providersPayload[p.id].api_key = keyInputs[p.id].trim();
        }
      }
      const webPayload: Record<string, unknown> = { enable_web_search: enableWeb };
      if (tavilyKey.trim()) webPayload.tavily_key = tavilyKey.trim();
      if (bochaKey.trim()) webPayload.bocha_key = bochaKey.trim();

      const updated = await api.updateSettings({
        active_provider: activeProvider,
        routing_preset: routingPreset,
        use_per_role_routing: usePerRole,
        role_routing: roleRouting,
        providers: providersPayload,
        web_search: webPayload,
        auto_fetch_models: true,
      });
      onSaved(updated);
      onClose();
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/45 flex items-center justify-center p-4">
      <div className="bg-[var(--bg-surface)] border border-[var(--border-hairline)] rounded-lg w-full max-w-3xl max-h-[88vh] flex flex-col overflow-hidden">
        <div className="px-5 py-4 border-b border-[var(--border-hairline)] flex items-center justify-between">
          <div>
            <h2 className="text-base font-semibold text-[var(--ink-primary)]">模型与考据检索设置</h2>
            <p className="text-xs text-[var(--ink-muted)] mt-0.5">
              支持通义千问、DeepSeek、OpenAI、Kimi、智谱 GLM、硅基流动、Gemini、Claude 与本地 Ollama。
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded hover:bg-[var(--bg-subtle)] text-[var(--ink-muted)] cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="p-5 overflow-y-auto space-y-6 flex-1">
          <section>
            <h3 className="text-sm font-semibold mb-2.5">主模型提供商</h3>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
              {providers.map((p) => {
                const active = p.id === activeProvider;
                const hasKey = settings.providers[p.id]?.has_api_key;
                return (
                  <button
                    key={p.id}
                    type="button"
                    onClick={() => {
                      setActiveProvider(p.id);
                      setTestResult(null);
                      setFetchStatus(null);
                    }}
                    className={`text-left px-3 py-2 rounded border text-xs cursor-pointer transition-colors ${
                      active
                        ? 'selected-stamp border-[var(--accent-primary)] font-medium text-[var(--ink-primary)]'
                        : 'border-[var(--border-hairline)] hover:bg-[var(--bg-canvas)] text-[var(--ink-primary)]'
                    }`}
                  >
                    <div className="flex items-center justify-between gap-1">
                      <span className="truncate">{p.name.split(' (')[0]}</span>
                      {hasKey && (
                        <span className="w-1.5 h-1.5 rounded-full bg-[var(--accent-verified)] shrink-0" title="已保存 Key" />
                      )}
                    </div>
                  </button>
                );
              })}
            </div>

            {selectedMeta && (
              <div className="mt-3 p-4 rounded border border-[var(--border-hairline)] bg-[var(--bg-canvas)] space-y-3">
                <p className="text-xs text-[var(--ink-muted)]">{selectedMeta.note}</p>

                {selectedMeta.id !== 'demo' && (
                  <div className="grid sm:grid-cols-2 gap-3">
                    <label className="block text-xs">
                      <span className="text-[var(--ink-muted)] block mb-1">
                        API Key
                        {storedCfg?.has_api_key && (
                          <span className="ml-2 text-[var(--accent-verified)]">已配置（{storedCfg.api_key_masked}）</span>
                        )}
                      </span>
                      <input
                        type="password"
                        value={keyInputs[activeProvider] || ''}
                        onChange={(e) => setKeyInputs({ ...keyInputs, [activeProvider]: e.target.value })}
                        placeholder={storedCfg?.has_api_key ? '留空保持当前 Key' : '粘贴 API Key'}
                        className="w-full px-2.5 py-1.5 rounded border border-[var(--border-hairline)] bg-[var(--bg-surface)] text-xs font-prompt"
                      />
                    </label>
                    <div className="block text-xs">
                      <div className="flex items-center justify-between mb-1 gap-2">
                        <span className="text-[var(--ink-muted)]">
                          默认模型
                          {fetchedList.length > 0 && (
                            <span className="ml-1.5 text-[var(--accent-verified)]">({fetchedList.length} 可选)</span>
                          )}
                        </span>
                        <button
                          type="button"
                          disabled={fetchingModels}
                          onClick={() => handleFetchModels(activeProvider)}
                          className="inline-flex items-center gap-1 text-[11px] text-[var(--accent-primary)] hover:underline cursor-pointer disabled:opacity-60"
                        >
                          <RefreshCw className={`w-3 h-3 ${fetchingModels ? 'animate-spin' : ''}`} />
                          {fetchingModels ? '拉取中...' : '拉取模型列表'}
                        </button>
                      </div>
                      {isCustomActive ? (
                        <div className="flex gap-1.5">
                          <input
                            type="text"
                            value={currentModelValue}
                            onChange={(e) => setModels({ ...models, [activeProvider]: e.target.value })}
                            placeholder="输入自定义模型 ID"
                            className="flex-1 min-w-0 px-2.5 py-1.5 rounded border border-[var(--border-hairline)] bg-[var(--bg-surface)] text-xs font-prompt"
                          />
                          <button
                            type="button"
                            onClick={() => setCustomModelMode((prev) => ({ ...prev, [activeProvider]: false }))}
                            className="px-2 py-1 rounded border border-[var(--border-hairline)] bg-[var(--bg-surface)] text-[11px] text-[var(--ink-muted)] hover:bg-[var(--bg-subtle)] cursor-pointer shrink-0"
                          >
                            返回列表
                          </button>
                        </div>
                      ) : (
                        <select
                          aria-label="默认模型"
                          value={currentModelValue}
                          onChange={(e) => {
                            if (e.target.value === CUSTOM_MODEL_SENTINEL) {
                              setCustomModelMode((prev) => ({ ...prev, [activeProvider]: true }));
                            } else {
                              setModels({ ...models, [activeProvider]: e.target.value });
                            }
                          }}
                          className="w-full px-2.5 py-1.5 rounded border border-[var(--border-hairline)] bg-[var(--bg-surface)] text-xs font-prompt cursor-pointer"
                        >
                          {!modelInLists && currentModelValue && (
                            <option value={currentModelValue}>{currentModelValue}（当前）</option>
                          )}
                          {fetchedList.length > 0 && (
                            <optgroup label={`已拉取的可用模型 (${fetchedList.length})`}>
                              {fetchedList.map((m) => (
                                <option key={`f-${m}`} value={m}>
                                  {m}
                                </option>
                              ))}
                            </optgroup>
                          )}
                          {presetExtras.length > 0 && (
                            <optgroup label="内置推荐模型">
                              {presetExtras.map((m) => (
                                <option key={`p-${m}`} value={m}>
                                  {m}
                                </option>
                              ))}
                            </optgroup>
                          )}
                          <option value={CUSTOM_MODEL_SENTINEL}>手动输入自定义模型 ID...</option>
                        </select>
                      )}
                      {fetchStatus && (
                        <div
                          className={`mt-1 text-[11px] ${
                            fetchStatus.ok ? 'text-[var(--accent-verified)]' : 'text-[var(--accent-signal)]'
                          }`}
                        >
                          {fetchStatus.message}
                        </div>
                      )}
                    </div>
                    <label className="block text-xs sm:col-span-2">
                      <span className="text-[var(--ink-muted)] block mb-1">接口地址 Base URL</span>
                      <input
                        type="text"
                        value={baseUrls[activeProvider] || ''}
                        onChange={(e) => setBaseUrls({ ...baseUrls, [activeProvider]: e.target.value })}
                        className="w-full px-2.5 py-1.5 rounded border border-[var(--border-hairline)] bg-[var(--bg-surface)] text-xs font-prompt"
                      />
                    </label>
                  </div>
                )}

                <div className="flex items-center gap-3 flex-wrap">
                  <button
                    type="button"
                    disabled={testing}
                    onClick={handleTest}
                    className="inline-flex items-center gap-1.5 text-xs px-3 py-1.5 rounded border border-[var(--accent-primary)] text-[var(--accent-primary)] hover:bg-[var(--accent-primary-soft)] cursor-pointer disabled:opacity-60"
                  >
                    {testing && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
                    测试连接
                  </button>
                  {testResult && (
                    <span
                      className={`inline-flex items-center gap-1 text-xs ${
                        testResult.ok ? 'text-[var(--accent-verified)]' : 'text-[var(--accent-signal)]'
                      }`}
                    >
                      {testResult.ok ? <CheckCircle2 className="w-3.5 h-3.5" /> : <AlertCircle className="w-3.5 h-3.5" />}
                      {testResult.message}
                    </span>
                  )}
                </div>
              </div>
            )}
          </section>

          <section className="border-t border-[var(--border-hairline)] pt-5">
            <div className="flex items-center justify-between gap-2 mb-2.5">
              <div>
                <h3 className="text-sm font-semibold">按 Agent 角色混配模型（可选）</h3>
                <p className="text-xs text-[var(--ink-muted)] mt-0.5">
                  未启用时所有角色统一使用上方主模型；若某角色未填 Key 会自动回退内置示例引擎。
                </p>
              </div>
              <label className="inline-flex items-center gap-2 text-xs cursor-pointer">
                <input
                  type="checkbox"
                  checked={usePerRole}
                  onChange={(e) => setUsePerRole(e.target.checked)}
                />
                启用分角色路由
              </label>
            </div>

            <div className="flex flex-wrap gap-2 mb-3">
              {routingPresets.map((rp) => (
                <button
                  key={rp.id}
                  type="button"
                  onClick={() => handleApplyPreset(rp.id)}
                  className={`text-xs px-3 py-1.5 rounded border cursor-pointer ${
                    usePerRole && routingPreset === rp.id
                      ? 'selected-stamp border-[var(--accent-primary)] font-medium'
                      : 'border-[var(--border-hairline)] hover:bg-[var(--bg-canvas)]'
                  }`}
                >
                  {rp.name}：{rp.desc}
                </button>
              ))}
            </div>

            {usePerRole && (
              <div className="grid sm:grid-cols-2 gap-2.5">
                {agentRoles.map((r) => {
                  const slot = roleRouting[r.id] || { provider: 'demo', model: 'demo-literary-v1' };
                  const slotMeta = providers.find((p) => p.id === slot.provider);
                  const slotFetched = fetchedByProvider[slot.provider] || [];
                  const slotPresets = (slotMeta?.models || []).filter((m) => !slotFetched.includes(m));
                  const slotOptions = [...slotFetched, ...slotPresets];
                  const isRoleCustom = Boolean(customRoleModelMode[r.id]);
                  const slotModelKnown = slotOptions.includes(slot.model);

                  return (
                    <div key={r.id} className="border border-[var(--border-hairline)] rounded p-2.5 bg-[var(--bg-canvas)]">
                      <div className="text-xs font-medium">{r.label}</div>
                      <div className="text-[11px] text-[var(--ink-muted)] mb-1.5">{r.desc}</div>
                      <div className="flex gap-1.5">
                        <select
                          value={slot.provider}
                          onChange={(e) => {
                            const pid = e.target.value;
                            const meta = providers.find((p) => p.id === pid);
                            const nextFetched = fetchedByProvider[pid] || [];
                            setCustomRoleModelMode((prev) => ({ ...prev, [r.id]: false }));
                            setRoleRouting({
                              ...roleRouting,
                              [r.id]: {
                                provider: pid,
                                model: nextFetched[0] || meta?.default_model || '',
                              },
                            });
                          }}
                          className="text-xs border border-[var(--border-hairline)] rounded px-1.5 py-1 bg-[var(--bg-surface)] w-28"
                        >
                          {providers.map((p) => (
                            <option key={p.id} value={p.id}>
                              {p.id}
                            </option>
                          ))}
                        </select>
                        {isRoleCustom || slotOptions.length === 0 ? (
                          <div className="flex gap-1 flex-1 min-w-0">
                            <input
                              value={slot.model}
                              onChange={(e) =>
                                setRoleRouting({ ...roleRouting, [r.id]: { ...slot, model: e.target.value } })
                              }
                              className="text-xs font-prompt border border-[var(--border-hairline)] rounded px-2 py-1 bg-[var(--bg-surface)] flex-1 min-w-0"
                            />
                            {slotOptions.length > 0 && (
                              <button
                                type="button"
                                onClick={() => setCustomRoleModelMode((prev) => ({ ...prev, [r.id]: false }))}
                                className="text-[10px] px-1.5 rounded border border-[var(--border-hairline)] bg-[var(--bg-surface)] text-[var(--ink-muted)] cursor-pointer shrink-0"
                              >
                                列表
                              </button>
                            )}
                          </div>
                        ) : (
                          <select
                            value={slot.model}
                            onChange={(e) => {
                              if (e.target.value === CUSTOM_MODEL_SENTINEL) {
                                setCustomRoleModelMode((prev) => ({ ...prev, [r.id]: true }));
                              } else {
                                setRoleRouting({ ...roleRouting, [r.id]: { ...slot, model: e.target.value } });
                              }
                            }}
                            className="text-xs font-prompt border border-[var(--border-hairline)] rounded px-2 py-1 bg-[var(--bg-surface)] flex-1 min-w-0 cursor-pointer"
                          >
                            {!slotModelKnown && slot.model && (
                              <option value={slot.model}>{slot.model}</option>
                            )}
                            {slotFetched.length > 0 && (
                              <optgroup label="已拉取模型">
                                {slotFetched.map((m) => (
                                  <option key={`rf-${m}`} value={m}>
                                    {m}
                                  </option>
                                ))}
                              </optgroup>
                            )}
                            {slotPresets.length > 0 && (
                              <optgroup label="内置推荐">
                                {slotPresets.map((m) => (
                                  <option key={`rp-${m}`} value={m}>
                                    {m}
                                  </option>
                                ))}
                              </optgroup>
                            )}
                            <option value={CUSTOM_MODEL_SENTINEL}>手动输入...</option>
                          </select>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </section>

          <section className="border-t border-[var(--border-hairline)] pt-5">
            <div className="flex items-center justify-between mb-2">
              <h3 className="text-sm font-semibold">考据联网搜索（可选）</h3>
              <label className="inline-flex items-center gap-2 text-xs cursor-pointer">
                <input type="checkbox" checked={enableWeb} onChange={(e) => setEnableWeb(e.target.checked)} />
                允许考据员实时检索网页/维基
              </label>
            </div>
            <div className="grid sm:grid-cols-2 gap-3 text-xs">
              <label>
                <span className="text-[var(--ink-muted)] block mb-1">
                  Tavily Key（可选）
                  {settings.web_search.has_tavily_key && ` · 已配 ${settings.web_search.tavily_key_masked}`}
                </span>
                <input
                  type="password"
                  value={tavilyKey}
                  onChange={(e) => setTavilyKey(e.target.value)}
                  placeholder="不填则降级使用中文维基检索"
                  className="w-full px-2.5 py-1.5 rounded border border-[var(--border-hairline)] font-prompt"
                />
              </label>
              <label>
                <span className="text-[var(--ink-muted)] block mb-1">
                  博查搜索 Key（可选）
                  {settings.web_search.has_bocha_key && ` · 已配 ${settings.web_search.bocha_key_masked}`}
                </span>
                <input
                  type="password"
                  value={bochaKey}
                  onChange={(e) => setBochaKey(e.target.value)}
                  placeholder="国内中文检索推荐"
                  className="w-full px-2.5 py-1.5 rounded border border-[var(--border-hairline)] font-prompt"
                />
              </label>
            </div>
          </section>
        </div>

        <div className="px-5 py-3.5 border-t border-[var(--border-hairline)] bg-[var(--bg-canvas)] flex items-center justify-end gap-2">
          <button
            type="button"
            onClick={onClose}
            className="text-xs px-4 py-2 rounded border border-[var(--border-hairline)] bg-[var(--bg-surface)] hover:bg-[var(--bg-subtle)] cursor-pointer"
          >
            取消
          </button>
          <button
            type="button"
            disabled={saving}
            onClick={handleSave}
            className="text-xs px-4 py-2 rounded bg-[var(--accent-primary)] hover:bg-[var(--accent-primary-hover)] text-white font-medium cursor-pointer disabled:opacity-60"
          >
            {saving ? '保存中...' : '保存配置'}
          </button>
        </div>
      </div>
    </div>
  );
}
