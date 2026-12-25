"""End-to-end tests for NovelMaster backend (settings, epistemic fog, steps 1-7, exports)."""

from __future__ import annotations

import json

import pytest
from httpx import ASGITransport, AsyncClient

from app.agents.theater import build_character_epistemic_brief
from app.database import init_db
from app.llm.providers import extract_json, is_reasoning_model
from app.main import app
from app.models.schemas import (
    CharacterProfile,
    EpistemicFact,
    ProjectState,
    TheaterTurn,
)


@pytest.fixture(autouse=True)
def _clean_db(tmp_path, monkeypatch):
    db_file = tmp_path / "test_novelmaster.db"
    monkeypatch.setattr("app.database.DB_PATH", db_file)
    monkeypatch.setattr("app.config.DB_PATH", db_file)
    init_db(db_file)


def test_extract_json_strips_think_and_repairs_trailing_comma():
    raw = """<think>let me plan the json structure carefully</think>
```json
{
  "title": "封河验银录",
  "tags": ["考据", "双线",],
}
```"""
    parsed = extract_json(raw)
    assert parsed == {"title": "封河验银录", "tags": ["考据", "双线"]}
    assert is_reasoning_model("deepseek-reasoner") is True
    assert is_reasoning_model("qwen-plus") is False


def test_epistemic_fog_of_war_strict_isolation():
    proj = ProjectState(
        id="proj_fog",
        characters=[
            CharacterProfile(id="c1", name="沈砚"),
            CharacterProfile(id="c2", name="裴照"),
        ],
        epistemic_facts=[
            EpistemicFact(
                id="f_secret",
                label="门外有暗哨监听",
                objective_truth="TOP_SECRET_AMBUSH_OUTSIDE",
                character_states={"c1": "unknown", "c2": "known"},
            ),
            EpistemicFact(
                id="f_false",
                label="袖口朱砂来源",
                objective_truth="ACTUAL_INNOCENT_INTERCEPTION",
                character_states={"c1": "believed_false", "c2": "known"},
                false_beliefs={"c1": "FALSE_BELIEF_HE_BETRAYED_ME"},
            ),
        ],
    )
    history = [
        TheaterTurn(
            turn_index=1,
            speaker_id="c2",
            speaker_name="裴照",
            kind="character",
            internal_subtext="SECRET_SUBTEXT_OF_C2",
            external_action="轻按杯盖",
            dialogue="茶凉了。",
        ),
        TheaterTurn(
            turn_index=2,
            speaker_id="director",
            speaker_name="私密线索",
            kind="director_whisper",
            target_character_id="c2",
            external_action="WHISPER_ONLY_FOR_C2",
        ),
    ]

    brief_c1 = build_character_epistemic_brief(proj, "c1", history)
    blob_c1 = json.dumps(brief_c1, ensure_ascii=False)
    assert "TOP_SECRET_AMBUSH_OUTSIDE" not in blob_c1
    assert "门外有暗哨监听" not in blob_c1
    assert "ACTUAL_INNOCENT_INTERCEPTION" not in blob_c1
    assert "FALSE_BELIEF_HE_BETRAYED_ME" in blob_c1
    assert "SECRET_SUBTEXT_OF_C2" not in blob_c1
    assert "WHISPER_ONLY_FOR_C2" not in blob_c1

    brief_c2 = build_character_epistemic_brief(proj, "c2", history)
    blob_c2 = json.dumps(brief_c2, ensure_ascii=False)
    assert "TOP_SECRET_AMBUSH_OUTSIDE" in blob_c2
    assert "ACTUAL_INNOCENT_INTERCEPTION" in blob_c2
    assert "SECRET_SUBTEXT_OF_C2" in blob_c2
    assert "WHISPER_ONLY_FOR_C2" in blob_c2


@pytest.mark.asyncio
async def test_full_steps_1_to_7_lifecycle_and_exports():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Health & presets
        r = await client.get("/api/health")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"

        presets = (await client.get("/api/presets")).json()
        assert len(presets["literary_schools"]) >= 5
        assert len(presets["visual_styles"]) >= 5
        provider_ids = {p["id"] for p in presets["providers"]}
        assert {"demo", "qwen", "deepseek", "openai", "anthropic", "gemini", "custom"} <= provider_ids

        # Settings masking & demo test
        r = await client.put(
            "/api/settings",
            json={"providers": {"deepseek": {"api_key": "sk-1234567890abcdef"}}},
        )
        assert r.status_code == 200
        masked = r.json()["providers"]["deepseek"]["api_key_masked"]
        assert "1234567890" not in masked
        assert masked == "sk-1...cdef"

        test_demo = (await client.post("/api/settings/test", json={"provider_id": "demo"})).json()
        assert test_demo["ok"] is True

        # Create project
        proj = (
            await client.post(
                "/api/projects",
                json={"title": "测试企划", "seed_idea": "晚明漕运沉船听银辨伪"},
            )
        ).json()
        pid = proj["id"]

        # Step 1: brainstorm + fuse + select
        s1 = (await client.post(f"/api/projects/{pid}/step1/brainstorm", json={"seed_idea": "晚明漕运沉船听银辨伪"})).json()
        opts = s1["project"]["logline_options"]
        assert len(opts) == 4

        fused = (
            await client.post(
                f"/api/projects/{pid}/step1/fuse",
                json={"option_a_id": opts[0]["id"], "option_b_id": opts[1]["id"], "user_note": "强化悬疑"},
            )
        ).json()
        assert fused["fused"]["title"]

        # Step 2: dual-track narrative structure + reorder
        s2 = (
            await client.post(
                f"/api/projects/{pid}/step2/generate",
                json={"narrative_config": {"pov_mode": "multi_pov", "timeline_modes": ["in_medias_res", "dual_strand"], "structure_skeleton": "mckee_three_act", "episode_count": 6}},
            )
        ).json()
        fab = s2["project"]["fabula_events"]
        disc = s2["project"]["discourse_units"]
        assert len(fab) == 6
        assert disc[0]["fabula_event_id"] == "fab_5"  # in medias res hook!

        reordered_ids = [disc[1]["id"], disc[0]["id"]] + [u["id"] for u in disc[2:]]
        s2_re = (await client.put(f"/api/projects/{pid}/step2/reorder", json={"ordered_ids": reordered_ids})).json()
        assert s2_re["project"]["discourse_units"][0]["id"] == disc[1]["id"]
        assert s2_re["project"]["fabula_events"][0]["chrono_order"] == 1  # Fabula preserved

        # Step 3: world + research + local upload + transmutation lock
        up = await client.post(
            f"/api/projects/{pid}/research/upload",
            files={"file": ("ming_silver.md", "晚明官银成色检验：真银敲击清越，铅芯发闷。".encode("utf-8"), "text/markdown")},
        )
        assert up.status_code == 200
        files_list = (await client.get(f"/api/projects/{pid}/research/files")).json()
        assert len(files_list) == 1

        s3 = (await client.post(f"/api/projects/{pid}/step3/generate")).json()
        assert len(s3["project"]["research_dossiers"]) >= 2
        assert len(s3["project"]["scene_assets"]) >= 1
        assert s3["project"]["scene_assets"][0]["concept_prompt_en"]

        s3_custom = (
            await client.post(
                f"/api/projects/{pid}/step3/research/run",
                json={"topic": "晚明官银成色", "realism_dial": 4},
            )
        ).json()
        dos_id = s3_custom["project"]["research_dossiers"][0]["id"]
        lock_res = (
            await client.post(
                f"/api/projects/{pid}/step3/dossier/{dos_id}/select",
                json={"option_id": "opt_hard"},
            )
        ).json()
        assert "硬核" in lock_res["dossier"]["locked_canon_note"]

        # Step 4: characters + concept/turnaround prompts + slider tuning
        s4 = (await client.post(f"/api/projects/{pid}/step4/generate")).json()
        chars = s4["project"]["characters"]
        assert len(chars) >= 3
        assert chars[0]["turnaround_sheet_prompt_en"]
        assert chars[0]["visual_anchor_en"]

        tuned = (
            await client.post(
                f"/api/projects/{pid}/step4/character/{chars[0]['id']}/tune",
                json={"trait_sliders": {"restraint": 20, "candor": 85, "empathy": 40, "impulsiveness": 80}},
            )
        ).json()
        assert "外露" in tuned["character"]["idiolect"]

        # Step 5: plot board + diagnostics
        s5 = (await client.post(f"/api/projects/{pid}/step5/generate")).json()
        cards = s5["project"]["scene_cards"]
        assert len(cards) == 6
        assert len(s5["project"]["epistemic_facts"]) >= 2
        scene_id = cards[3]["id"]

        opt_res = (await client.post(f"/api/projects/{pid}/step5/optimize", json={})).json()
        assert "message" in opt_res

        # Step 6: theater take + SSE stream + complications + intervention + rebellion resolution
        take_res = (
            await client.post(f"/api/projects/{pid}/scenes/{scene_id}/theater/take", json={"mood_directive": "暗流汹涌"})
        ).json()
        take_id = take_res["take"]["id"]

        stream_resp = await client.post(
            f"/api/projects/{pid}/scenes/{scene_id}/theater/stream",
            json={"take_id": take_id, "mood_directive": "克制试探"},
        )
        assert stream_resp.status_code == 200
        assert "event: turn" in stream_resp.text
        assert "event: rebellion" in stream_resp.text
        assert "event: done" in stream_resp.text

        comps = (await client.post(f"/api/projects/{pid}/scenes/{scene_id}/theater/complications")).json()
        assert len(comps["cards"]) == 3

        inter = (
            await client.post(
                f"/api/projects/{pid}/scenes/{scene_id}/theater/intervene",
                json={"kind": "director_event", "content": "窗外忽然落下一声脆响"},
            )
        ).json()
        assert len(inter["added_turns"]) >= 2

        reb = (
            await client.post(
                f"/api/projects/{pid}/scenes/{scene_id}/theater/rebellion",
                json={"choice": "adapt"},
            )
        ).json()
        assert "顺应" in reb["message"]

        # Step 7: multi-format deliverables + visual anchor verification + critics + patch
        deliv_res = (
            await client.post(
                f"/api/projects/{pid}/scenes/{scene_id}/deliverables/generate",
                json={"modes": ["novel", "screenplay", "comic_drama"]},
            )
        ).json()
        deliv = deliv_res["deliverable"]
        assert deliv["novel_prose"]
        assert deliv["screenplay_text"]
        assert deliv["storyboard_grid_prompt"]["grid_prompt_en"]
        assert len(deliv["shots"]) >= 5
        # Verify deterministic anchor composition
        first_shot_en = deliv["shots"][0]["frame_image_prompt_en"]
        assert "Chinese cinematic painterly" in first_shot_en
        scene_obj = next(s for s in s5["project"]["scene_cards"] if s["id"] == scene_id)
        loc_obj = next(l for l in s3["project"]["scene_assets"] if l["id"] == scene_obj["location_asset_id"])
        assert loc_obj["visual_anchor_en"] in first_shot_en
        assert "character anchor:" in first_shot_en

        crit_res = (await client.post(f"/api/projects/{pid}/scenes/{scene_id}/critics/review")).json()
        assert len(crit_res["critics"]) == 4

        patch_res = (await client.post(f"/api/projects/{pid}/scenes/{scene_id}/critics/patch")).json()
        assert patch_res["deliverable"]["novel_prose"] != deliv["novel_prose"]

        # Exports
        md = await client.get(f"/api/projects/{pid}/export?format=markdown")
        assert md.status_code == 200
        assert "AI 漫剧分镜表" in md.text

        csv_resp = await client.get(f"/api/projects/{pid}/export?format=storyboard_csv")
        assert csv_resp.status_code == 200
        assert csv_resp.content.startswith(b"\xef\xbb\xbf")  # UTF-8 BOM

        js = await client.get(f"/api/projects/{pid}/export?format=json")
        assert js.status_code == 200
        assert js.json()["id"] == pid


@pytest.mark.asyncio
async def test_fetch_provider_models_and_persist(monkeypatch):
    class _FakeResp:
        status_code = 200
        text = ""

        def json(self):
            return {
                "data": [
                    {"id": "text-embedding-3-small"},
                    {"id": "whisper-1"},
                    {"id": "gpt-4o"},
                    {"id": "gpt-4.1"},
                    {"id": "o4-mini"},
                    {"id": "gpt-4o"},
                ]
            }

    class _FakeAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def get(self, url, headers=None):
            assert url == "https://api.openai.com/v1/models"
            assert headers and headers.get("Authorization") == "Bearer sk-openai-test-9999"
            return _FakeResp()

    monkeypatch.setattr("app.llm.providers.httpx.AsyncClient", _FakeAsyncClient)
    assert is_reasoning_model("o4-mini") is True

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Save OpenAI API key first
        r = await client.put(
            "/api/settings",
            json={"providers": {"openai": {"api_key": "sk-openai-test-9999"}}},
        )
        assert r.status_code == 200

        # Fetch models using saved key
        res = await client.post("/api/settings/models", json={"provider_id": "openai"})
        assert res.status_code == 200
        body = res.json()
        assert body["ok"] is True
        assert body["models"] == ["gpt-4.1", "gpt-4o", "o4-mini"]
        assert "whisper-1" not in body["models"]
        assert "text-embedding-3-small" not in body["models"]
        assert "sk-openai-test-9999" not in json.dumps(body)

        # Verify persisted in SQLite via GET /api/settings without leaking raw key
        got = (await client.get("/api/settings")).json()
        assert got["providers"]["openai"]["fetched_models"] == ["gpt-4.1", "gpt-4o", "o4-mini"]
        assert "sk-openai-test-9999" not in json.dumps(got)


def test_reasoning_model_detection_and_schema_normalizers():
    from app.models.schemas import DiscourseUnit, SceneCard

    assert is_reasoning_model("gpt-6.3-astra") is True
    assert is_reasoning_model("gpt-5") is True
    assert is_reasoning_model("o4-mini") is True
    assert is_reasoning_model("deepseek-reasoner") is True
    assert is_reasoning_model("gpt-4.1") is False
    assert is_reasoning_model("gpt-4o") is False
    assert is_reasoning_model("qwen-plus") is False

    du = DiscourseUnit(
        id="d1",
        discourse_order=1,
        fabula_event_id="f1",
        label="第1场",
        duration_mode="慢镜头",  # type: ignore[arg-type]
    )
    assert du.duration_mode == "pause"

    sc = SceneCard(
        id="s1",
        discourse_order=1,
        title="试探",
        value_start="正",  # type: ignore[arg-type]
        value_end="负",  # type: ignore[arg-type]
        scene_tier="s",  # type: ignore[arg-type]
        tension_score="12",  # type: ignore[arg-type]
    )
    assert sc.value_start == "+"
    assert sc.value_end == "-"
    assert sc.scene_tier == "S"
    assert sc.tension_score == 10


@pytest.mark.asyncio
async def test_call_openai_compatible_retries_empty_content(monkeypatch):
    from types import SimpleNamespace
    from app.llm.providers import call_openai_compatible

    recorded_calls = []

    class _FakeCompletions:
        async def create(self, **kwargs):
            recorded_calls.append(kwargs)
            if len(recorded_calls) == 1:
                return SimpleNamespace(
                    choices=[
                        SimpleNamespace(
                            finish_reason="length",
                            message=SimpleNamespace(content="", refusal=None),
                        )
                    ],
                    usage=SimpleNamespace(
                        completion_tokens=16384,
                        completion_tokens_details=SimpleNamespace(reasoning_tokens=16384),
                    ),
                )
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        finish_reason="stop",
                        message=SimpleNamespace(content='{"ok": true}', refusal=None),
                    )
                ],
                usage=SimpleNamespace(completion_tokens=20, completion_tokens_details=None),
            )

    class _FakeClient:
        def __init__(self, **kwargs):
            self.chat = SimpleNamespace(completions=_FakeCompletions())

    monkeypatch.setattr("app.llm.providers.AsyncOpenAI", _FakeClient)

    out = await call_openai_compatible(
        api_key="sk-test",
        base_url="https://api.openai.com/v1",
        model="gpt-6.3-astra",
        system_prompt="sys",
        user_prompt="usr",
        expect_json=True,
        max_tokens=4096,
    )
    assert out == '{"ok": true}'
    assert len(recorded_calls) == 2
    assert "temperature" not in recorded_calls[0]
    assert "response_format" not in recorded_calls[0]
    assert recorded_calls[1]["max_completion_tokens"] > recorded_calls[0]["max_completion_tokens"]


@pytest.mark.asyncio
async def test_provider_error_returns_structured_502(monkeypatch):
    from app.llm.providers import ProviderError

    async def _boom(*args, **kwargs):
        raise ProviderError("模型返回空内容测试错误")

    monkeypatch.setattr("app.routers.studio.generate_narrative_structure", _boom)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        proj = (await client.post("/api/projects", json={"title": "错测"})).json()
        resp = await client.post(
            f"/api/projects/{proj['id']}/step2/generate",
            json={"narrative_config": {"pov_mode": "multi_pov", "timeline_modes": ["in_medias_res"], "structure_skeleton": "mckee_three_act", "episode_count": 6}},
        )
        assert resp.status_code == 502
        assert resp.json()["detail"] == "模型返回空内容测试错误"


@pytest.mark.asyncio
async def test_streaming_reasoning_and_content_progress_callbacks(monkeypatch):
    from types import SimpleNamespace
    from app.llm.providers import call_openai_compatible

    events: list[tuple[str, str, str, str]] = []

    class _FakeStream:
        def __init__(self, chunks):
            self._chunks = chunks

        def __aiter__(self):
            self._idx = 0
            return self

        async def __anext__(self):
            if self._idx >= len(self._chunks):
                raise StopAsyncIteration
            ch = self._chunks[self._idx]
            self._idx += 1
            return ch

    chunks = [
        SimpleNamespace(
            usage=None,
            choices=[
                SimpleNamespace(
                    finish_reason=None,
                    delta=SimpleNamespace(reasoning_content="正在拆解双线结构", content=None, refusal=None),
                )
            ],
        ),
        SimpleNamespace(
            usage=None,
            choices=[
                SimpleNamespace(
                    finish_reason="stop",
                    delta=SimpleNamespace(reasoning_content=None, content='{"ok": true}', refusal=None),
                )
            ],
        ),
    ]

    class _FakeCompletions:
        async def create(self, **kwargs):
            assert kwargs.get("stream") is True
            assert kwargs.get("reasoning_effort") == "low"
            return _FakeStream(chunks)

    class _FakeClient:
        def __init__(self, **kwargs):
            self.chat = SimpleNamespace(completions=_FakeCompletions())

    monkeypatch.setattr("app.llm.providers.AsyncOpenAI", _FakeClient)

    out = await call_openai_compatible(
        api_key="sk-test",
        base_url="https://api.openai.com/v1",
        model="gpt-6.3-astra",
        system_prompt="sys",
        user_prompt="usr",
        expect_json=True,
        max_tokens=4096,
        progress_cb=lambda p, m, r, c: events.append((p, m, r, c)),
    )
    assert out == '{"ok": true}'
    phases = [e[0] for e in events]
    assert "connecting" in phases
    assert "reasoning" in phases
    assert "generating" in phases


@pytest.mark.asyncio
async def test_activity_endpoints_and_plotter_id_reconciliation():
    from app.agents.plotter import _reconcile_plot_ids
    from app.models.schemas import (
        EpistemicFact,
        ForeshadowingItem,
        ResearchDossier,
        SceneCard,
        SceneVisualAsset,
    )

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        proj = (await client.post("/api/projects", json={"title": "活动监控测"})).json()
        pid = proj["id"]
        act = (await client.get(f"/api/projects/{pid}/activity")).json()
        assert act["active"] is False
        assert act["status"] == "idle"

        cancelled = (await client.post(f"/api/projects/{pid}/activity/cancel")).json()
        assert cancelled["active"] is False

    # Plotter name->ID reconciliation
    pstate = ProjectState(
        id="p_rec",
        characters=[CharacterProfile(id="char_1", name="沈砚"), CharacterProfile(id="char_2", name="裴照")],
        scene_assets=[SceneVisualAsset(id="loc_1", name="海河码头")],
        research_dossiers=[ResearchDossier(id="dos_1", topic="漕银检验")],
    )
    cards = [
        SceneCard(
            id="s1",
            discourse_order=1,
            title="码头试探",
            location_asset_id="海河码头",
            pov_character_id="沈砚",
            participant_ids=["沈砚", "裴照"],
            attached_dossier_ids=["漕银检验"],
        )
    ]
    fs = [ForeshadowingItem(id="", title="暗号", plant_scene_id="不存在")]
    facts = [
        EpistemicFact(
            id="",
            label="掉包",
            objective_truth="真相",
            character_states={"沈砚": "suspected", "裴照": "known"},
            false_beliefs={"沈砚": "误判"},
        )
    ]
    _reconcile_plot_ids(pstate, cards, fs, facts)
    assert cards[0].pov_character_id == "char_1"
    assert cards[0].participant_ids == ["char_1", "char_2"]
    assert cards[0].location_asset_id == "loc_1"
    assert cards[0].attached_dossier_ids == ["dos_1"]
    assert fs[0].plant_scene_id == "s1"
    assert facts[0].character_states == {"char_1": "suspected", "char_2": "known"}
    assert facts[0].false_beliefs == {"char_1": "误判"}


@pytest.mark.asyncio
async def test_worldline_tva_graph_and_prose_style_gate():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        presets = (await client.get("/api/presets")).json()
        assert len(presets["prose_styles"]) >= 5

        proj = (await client.post("/api/projects", json={"title": "世界线测试", "seed_idea": "晚明漕运"})).json()
        pid = proj["id"]
        await client.post(f"/api/projects/{pid}/step1/brainstorm", json={"seed_idea": "晚明漕运"})
        await client.post(f"/api/projects/{pid}/step2/generate", json={"narrative_config": {"pov_mode": "multi_pov", "timeline_modes": ["dual_strand"], "structure_skeleton": "mckee_three_act", "episode_count": 6}})
        await client.post(f"/api/projects/{pid}/step3/generate")
        await client.post(f"/api/projects/{pid}/step4/generate")
        s5 = (await client.post(f"/api/projects/{pid}/step5/generate")).json()
        cards = s5["project"]["scene_cards"]
        edges = s5["project"]["worldline_edges"]
        assert len(cards) == 6
        assert len(edges) >= 5
        assert cards[0]["graph_x"] is not None

        # Add node
        added = (await client.post(f"/api/projects/{pid}/worldline/node", json={"title": "夜探船舱", "strand": "B线", "after_scene_id": cards[0]["id"]})).json()
        assert added["scene"]["title"] == "夜探船舱"

        # Fork Nexus branch
        forked = (await client.post(f"/api/projects/{pid}/worldline/fork", json={"source_scene_id": cards[0]["id"], "branch_idea": "主角直接摊牌"})).json()
        br_id = forked["scene"]["id"]
        assert forked["scene"]["worldline_status"] == "branch"

        # Generate Chapter 1 novel only (no full-book dump)
        ch1_id = cards[0]["id"]
        d1 = (await client.post(f"/api/projects/{pid}/scenes/{ch1_id}/deliverables/generate", json={"modes": ["novel"], "style_instruction": "短句克制"})).json()
        assert d1["deliverable"]["novel_prose"]
        assert len(d1["project"]["deliverables_by_scene"]) == 1

        # Save graph with edited Chapter 1 title -> marks Chapter 1 outdated!
        cur = (await client.get(f"/api/projects/{pid}")).json()
        cur_cards = cur["scene_cards"]
        for sc in cur_cards:
            if sc["id"] == ch1_id:
                sc["title"] = "改写后的第一章"
        saved_g = (await client.put(f"/api/projects/{pid}/worldline/graph", json={"scene_cards": cur_cards, "worldline_edges": cur["worldline_edges"], "sync_order_by_x": True})).json()
        ch1_after = next(c for c in saved_g["project"]["scene_cards"] if c["id"] == ch1_id)
        assert ch1_after["outdated"] is True

        # Adopt Nexus branch into sacred timeline
        adopted = (await client.post(f"/api/projects/{pid}/worldline/adopt/{br_id}")).json()
        br_after = next(c for c in adopted["project"]["scene_cards"] if c["id"] == br_id)
        assert br_after["worldline_status"] == "sacred"

        # Lock & unlock prose style DNA
        locked = (await client.post(f"/api/projects/{pid}/style/lock", json={"scene_id": ch1_id})).json()
        assert locked["project"]["prose_style_profile"]["locked"] is True
        assert locked["project"]["prose_style_profile"]["style_anchor_excerpt"]
        unlocked = (await client.post(f"/api/projects/{pid}/style/unlock")).json()
        assert unlocked["project"]["prose_style_profile"]["locked"] is False


@pytest.mark.asyncio
async def test_book_scales_12_styles_multipart_novel_expand_and_worldline_expand():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        presets = (await client.get("/api/presets")).json()
        assert len(presets["book_scales"]) == 4
        assert len(presets["prose_styles"]) == 12
        assert len({p["category"] for p in presets["prose_styles"]}) == 4

        proj = (await client.post("/api/projects", json={"title": "长篇测试", "seed_idea": "晚明漕运"})).json()
        pid = proj["id"]
        assert proj["book_length"]["chapter_word_target"] == 3000
        assert proj["book_length"]["planned_chapters"] == 60

        await client.post(f"/api/projects/{pid}/step1/brainstorm", json={"seed_idea": "晚明漕运"})
        await client.post(f"/api/projects/{pid}/step2/generate", json={"narrative_config": {"pov_mode": "multi_pov", "timeline_modes": ["dual_strand"], "structure_skeleton": "mckee_three_act", "episode_count": 6}})
        await client.post(f"/api/projects/{pid}/step3/generate")
        await client.post(f"/api/projects/{pid}/step4/generate")
        s5 = (await client.post(f"/api/projects/{pid}/step5/generate")).json()
        ch1_id = s5["project"]["scene_cards"][0]["id"]

        # Multi-part pure-text novel generation (3000 target -> 2 parts joined!)
        d1 = (await client.post(f"/api/projects/{pid}/scenes/{ch1_id}/deliverables/generate", json={"modes": ["novel"]})).json()
        prose_v1 = d1["deliverable"]["novel_prose"]
        assert "第 1 段铺陈" in prose_v1
        assert "脆弱信任彻底绷断" in prose_v1

        # 1-click descriptive expansion
        exp = (await client.post(f"/api/projects/{pid}/scenes/{ch1_id}/deliverables/expand", json={"focus": "environment", "target_words": 3500})).json()
        assert len(exp["deliverable"]["novel_prose"]) > len(prose_v1)

        # Rolling worldline expansion (+4 chapters)
        wexp = (await client.post(f"/api/projects/{pid}/worldline/expand", json={"add_count": 4})).json()
        assert wexp["added_count"] == 4
        assert len(wexp["project"]["scene_cards"]) == 10
