# NovelMaster 叙事工坊

从古今中外文学理论出发的多 Agent **小说 / 剧本 / AI 漫剧全案**可视化交互工作室。零 Docker 依赖，本地 SQLite 存储，自带免 Key 示例演算引擎，开箱即用。

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB.svg)](https://www.python.org/)
[![React 19](https://img.shields.io/badge/React-19-61DAFB.svg)](https://react.dev/)

## 核心特性

1. **7 步点击驱动可视化工作台**：
   - `1 灵感立项` → `2 叙事结构` → `3 考据与世界观` → `4 角色工坊` → `5 TVA 世界线图谱` → `6 盲盒剧场` → `7 交付与审稿`。
   - 每一步提供可点选的提案卡、流派预设、滑块与优化建议，尽量减少手打字，新手也能一路点选完成专业企划。
2. **5 大文学理论流派引擎**：
   - 内置麦基《故事》强冲突流、金圣叹 / 脂砚斋东方评点流、巴赫金复调与斯坦尼潜台词流、希区柯克 / 硬核推理流、罗兰·巴特真实效果与海明威冰山流。
3. **热奈特双轨叙事结构编辑器**：
   - 严格区分**故事层（Fabula 真实编年史）**与**话语层（Syuzhet 读者阅读顺序）**，支持多视点（Multi-POV）、明暗双线、双时空、开篇倒叙、碎片插叙与环形结构自由组合与重排。
4. **考据 — 时代红线 — 3 选 1 演绎闭环**：
   - 支持上传本地 `.txt` / `.md` / `.pdf` 参考资料及可选联网检索（Tavily / 博查 / 中文维基兜底），生成带时代红线与五感冰山切片的考据卷宗，经 3 选 1 适度演绎策略锁定写入共享真相库（Canon）。
5. **TVA 风格可交互世界线图谱（`WorldlineGraph`）**：
   - 暗色调神圣时间线画布，支持节点拖拽、画布平移/滚轮缩放、4 类关系连线（因果 / 伏笔 / 并行 / 分叉）连线与删改、Nexus 支线分叉 / 转正 / 修剪，以及 **`+ 续排下 4 章`** 滚动长篇规划。
6. **认识论信息雾盲盒剧场（Epistemic Fog-of-War）**：
   - 独立角色 Agent，代码层严格剔除 `未知` 事实，隔离他人内心潜台词（`误判` 仅可见错误信念）。
   - 支持 SSE 实时双轨飙戏（内心潜台词 vs 外在动作台词）、Multi-Take 对比试戏、导演并发症投喂、亲自客串与**角色反叛涌现分叉提案**。
7. **长篇体量控制 + 第 1 章文风定调闸门 + 丰沛描写引擎**：
   - **4 档成书体量预设**（1.5 万 / 6 万 / 18 万 / 60 万字）与单章目标字数档位（1500～5000 字）；
   - **12 种分类文风库**（写实与年代 / 古典与东方 / 现代与深度 / 影视与强节奏）+ **6 维描写与节奏滑块**（环境景深、器物肌理、时代氛围、心理纵深、对话占比、镜头感）；
   - **第 1 章先试写定调**：确认文风与质感满意后再逐章推进，拒绝一口气盲写整本书；
   - **解耦式分段纯文本流式撰写**：绕过 JSON 输出长度截断，单章稳定产出 3000+ 字正文；并提供一键**增厚环境 / 器物 / 时代 / 心理描写**局部扩写。
8. **专有名词「全局变量 / 实体重构」引擎（Rename Symbol）**：
   - 统一维护人物、地点、器物、术语与势力变量表（含稳定不可变 `entity_id`、别称、曾用名拦截、英文锚点名与 TTS `voice_profile_id`）；
   - 改名先做 **Dry-Run 影响预检**（重名冲突、单字误伤与手写锁提醒），确认后跨 1～7 步原子同步替换，自动保留版本快照并拦截 AI 回退旧名。
9. **按章连续性账本 + 去 AI 味红黑榜 + 样章拆书仿写 + 手写 Diff 防覆盖锁**：
   - 按章提取角色状态快照（位置、伤势、情绪、立场、随身物）与伏笔到期 / 逾期提醒；
   - 粘贴 1～3 段样章逆向提取文风 DNA 与红黑榜规则，内置套话与旧名残留实时扫描及一键净化候选稿；
   - 支持手动编辑小说 / 剧本、开启「手写保护锁」、划词局部改写、段落级 Diff 候选稿审阅（采纳 / 放弃）与版本快照回滚。
10. **一鱼三吃 + 音视频交接包（AV Handoff）+ MCP Server**：
    - 全局画风锁、人物定妆概念图与三视图 Prompt、场景/道具概念图 Prompt、4 格分镜总览与逐镜首尾帧生图 Prompt（确定性自动注入视觉锚点）及 I2V 图生视频提示词；
    - 支持导出 **Markdown 全案**、**UTF-8 BOM 分镜 CSV**、**完整 JSON** 与面向下游 TTS / 生图 / 视频 Agent 的 **`av_handoff` JSON**（按稳定 `entity_id` 对齐 `audio_tracks` 与 `video_shots`）；
    - 内置 `mcp` 2.x **专职文学编辑 MCP Server**（`stdio` 与 `streamable-http`），方便外部音视频工作流 Agent 直接调度。
11. **全链路实时流式活动条 + 11 家主流模型路由**：
   - 顶部实时活动条展示当前阶段、已耗时、模型思考 / 正文流尾巴，支持一键中止卡住的生成任务。
   - 支持通义千问（Qwen）、DeepSeek、OpenAI、Kimi、智谱 GLM、硅基流动、Gemini、Claude、OpenRouter 与本地 Ollama / 自定义兼容接口，保存 Key 后自动拉取各厂商 `/models` 实时模型列表，同时内置**免 Key 示例演算模式**。

## 技术栈与目录结构

- **后端**：Python 3.12+ / FastAPI / Pydantic v2 / SQLite / `httpx` / `openai` / `pypdf`（`uv` 管理）
- **前端**：React 19 / TypeScript / Vite / Tailwind CSS v4 / `lucide-react`（`pnpm` 管理）

```text
novelmaster/
├── start.sh                       # 一键启动前后端开发服务
├── backend/
│   ├── app/
│   │   ├── config.py              # 11 家模型厂商配置与默认路由
│   │   ├── database.py            # SQLite 持久化（settings / projects / research_files）
│   │   ├── main.py                # FastAPI 入口、活动追踪中间件与结构化异常处理
│   │   ├── models/schemas.py      # Pydantic v2 核心数据模型与容错归一化
│   │   ├── theory/presets.py      # 5 大文学流派、12 种文风、体量预设与漫剧画风锁
│   │   ├── llm/                   # 流式调用、reasoning 兼容、动态 /models 拉取与路由
│   │   ├── research/              # 本地资料摄取、检索与 3 选 1 考据演绎
│   │   ├── agents/                # brainstorm / structure / worldbuilder / characters / plotter / theater / renderer / critics
│   │   ├── routers/               # settings / projects / studio API 路由
│   │   └── services/              # 实时活动追踪、免 Key 示例演算与多格式导出
│   └── tests/test_studio.py       # 后端核心流程 pytest 测试
└── frontend/
    └── src/
        ├── App.tsx                # 7 步工作室主容器
        ├── components/            # TopStepper / CanonDrawer / SettingsModal / LiveActivityBar / WorldlineGraph / PromptCopyCard / NarrativeChart
        ├── components/steps/      # Step1–Step7 交互视图
        ├── lib/api.ts             # 后端 API 与 SSE 流式客户端
        └── types/studio.ts        # TypeScript 类型定义
```

## 快速启动

### 一键启动

```bash
chmod +x start.sh
./start.sh
```

启动后打开浏览器访问：`http://127.0.0.1:5173`（后端 API 默认监听 `http://127.0.0.1:8000`）。

### 分别启动（开发调试）

```bash
# 后端
cd backend
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

# 前端（新终端）
cd frontend
pnpm dev --host 127.0.0.1 --port 5173
```

### 运行测试与构建校验

```bash
# 后端测试
cd backend && uv run pytest -v

# 前端类型检查与生产构建
cd frontend && pnpm tsc --noEmit && pnpm build
```

## 模型与数据隐私说明

- 所有项目数据、考据资料和 API Key 仅保存在本机 `backend/data/` 目录下的 SQLite 数据库中（已被 `.gitignore` 排除，不会随代码提交）。
- 不填写任何 API Key 时，默认启用内置的**免 Key 示例演算引擎**，可完整体验 7 步交互流程。

### 启动文学编辑 MCP Server（对接外部音视频 / 编程 Agent）

```bash
# stdio 模式（Claude Code / Cursor / Codex 等客户端直接拉起）
cd backend && uv run python -m app.mcp_server

# Streamable HTTP 模式（供远程或独立音视频工作流 Agent 调用）
cd backend && uv run python -m app.mcp_server --transport streamable-http --host 127.0.0.1 --port 8081
```

MCP Server 提供 4 类只读 Resource（`projects` / `bible` / `entities` / `av-handoff`）与 13 个 Tool（含 `get_av_production_package`、`upsert_entity`、`refactor_entity_name`、`get_continuity_ledger`、`scan_chapter_anti_slop`、`generate_chapter_literary`、`save_manual_chapter_edit`、`review_and_patch_chapter`）。

## 后续路线图（Roadmap）

- [x] 按章演化的角色状态时间线快照与到期提醒伏笔账本
- [x] 「去 AI 味」红黑榜审校与名家 / 自写样章拆书仿写
- [x] 逐段 Diff 审稿修订、划词局部扩写与手写内容防覆盖锁
- [x] 专有名词变量表与跨全流程全局改名重构（Rename Symbol）
- [x] 开放为 MCP Server 与 `av_handoff` 音视频交接协议
- [ ] SQLite FTS5 本地全文检索与可选向量 RAG 长记忆召回
- [ ] 站内可选生图 / I2V 视频 / TTS 配音适配器插件

## License

本项目采用 [MIT License](LICENSE) 开源。
