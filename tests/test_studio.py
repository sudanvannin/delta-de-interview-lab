"""Tests for the delta content, runners, and HTTP API."""
from __future__ import annotations

import os
from datetime import date
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# studio.paths reads this value while the studio modules are imported.
_TEST_DIR = Path(tempfile.mkdtemp(prefix="onsite-tests-"))
os.environ["ONSITE_STORE_DB"] = str(_TEST_DIR / "onsite.db")

from studio import codex_status, content, engines, insights, plan_items, planner, reviewers, server, spaced, store  # noqa: E402
from studio.runners import py_runner, sql_runner  # noqa: E402
from studio.runners.common import compare  # noqa: E402
from studio.validate_content import check_exercise  # noqa: E402


CATALOG = content.load()
ENGINE_EXERCISE_IDS = tuple(sorted(
    ex_id for ex_id, ex in CATALOG.exercises.items() if ex["engine"] in {"sql", "python"}
))


def test_catalog_integrity() -> None:
    catalog = content.load()

    assert catalog.errors == []
    assert all(catalog.by_track(track["id"]) for track in content.TRACKS)

    for deck in catalog.theory:
        for question in deck.get("questions") or []:
            assert len(question["options"]) == 4
            assert isinstance(question["answer"], int)
            assert 0 <= question["answer"] < len(question["options"])

    exercise_ids = set(catalog.exercises)
    for mock in catalog.mocks:
        assert all(item in exercise_ids for item in mock.get("items") or [])


@pytest.mark.parametrize("exercise_id", ENGINE_EXERCISE_IDS)
def test_reference_passes_and_starter_fails(exercise_id: str) -> None:
    exercise = CATALOG.exercises[exercise_id]

    assert check_exercise(exercise, spark=False, verbose=False) == []


def test_sql_syntax_error_is_helpful() -> None:
    result = sql_runner.run("SELEC 1")

    assert result["ok"] is False
    assert "Erro de sintaxe" in result["error"]
    assert "SELEC" in result["error"]


def test_sql_run_returns_the_last_select() -> None:
    result = sql_runner.run(
        """
        CREATE TEMP TABLE numbers (n INTEGER);
        INSERT INTO numbers VALUES (2), (1);
        SELECT n FROM numbers ORDER BY n;
        """
    )

    assert result["ok"] is True
    assert result["result"]["columns"] == ["n"]
    assert result["result"]["rows"] == [[1], [2]]


def test_sql_state_check_detects_non_idempotent_insert() -> None:
    setup = "CREATE TABLE target (id INTEGER, value INTEGER);"
    solution = "DELETE FROM target; INSERT INTO target VALUES (1, 1);"
    non_idempotent = "INSERT INTO target VALUES (1, 1);"
    config = {
        "mode": "state",
        "runs": 2,
        "queries": ["SELECT id, value FROM target ORDER BY id"],
    }

    result = sql_runner.check(
        non_idempotent,
        solution,
        setup=setup,
        cfg=config,
        cache_key="test-non-idempotent-insert",
    )

    assert result["passed"] is False
    assert "linha" in result["reason"]
    assert "idempotencia" in result["reason"]


def test_compare_tolerates_small_float_and_column_name_differences() -> None:
    result = compare(
        ["actual_name"],
        [(12.004,)],
        ["expected_name"],
        [(12.0,)],
        ordered=True,
    )

    assert result["passed"] is True
    assert result["warnings"]


def test_compare_rejects_different_row_counts() -> None:
    result = compare(
        ["value"],
        [(1,), (2,)],
        ["value"],
        [(1,)],
        ordered=True,
    )

    assert result["passed"] is False
    assert "linha" in result["reason"]


def test_python_infinite_loop_times_out() -> None:
    result = py_runner.run("while True:\n    pass", timeout=2)

    assert result["ok"] is False
    assert "Tempo esgotado" in result["error"]


def test_python_failure_message_includes_expected_value() -> None:
    result = py_runner.check(
        "def answer():\n    return 1\n",
        [{"name": "wrong answer", "code": "eq(answer(), 2)"}],
    )

    assert result["passed"] is False
    assert "esperado" in result["tests"][0]["message"]


class SparkStub:
    def __init__(self) -> None:
        self.started = 0
        self.stopped = 0

    def start(self) -> None:
        self.started += 1

    def stop(self) -> None:
        self.stopped += 1

    def status(self) -> dict:
        return {"running": False}

    def request(self, *_args, **_kwargs) -> dict:
        return {"ok": False, "passed": False, "error": "stub", "reason": "stub"}



@pytest.fixture
def scratch() -> Path:
    """Pasta nova dentro da pasta temporaria dos testes (o tmp_path do pytest nao e gravavel em toda maquina)."""
    return Path(tempfile.mkdtemp(dir=_TEST_DIR))

@pytest.fixture
def api_client(monkeypatch: pytest.MonkeyPatch):
    spark_stub = SparkStub()
    monkeypatch.setattr(engines.get("spark"), "manager", spark_stub)
    with TestClient(server.app) as client:
        yield client


def test_api_bootstrap_exposes_tracks_exercises_and_schema(api_client: TestClient) -> None:
    response = api_client.get("/api/bootstrap")

    assert response.status_code == 200
    payload = response.json()
    assert {track["id"] for track in payload["tracks"]} == set(content.TRACK_IDS)
    assert payload["exercises"]
    assert "orders" in payload["schema"]
    assert payload["schema"]["orders"]["columns"]
    assert payload["content_errors"] == []


def test_api_gets_a_sql_exercise(api_client: TestClient) -> None:
    response = api_client.get("/api/exercise/sql.monthly-revenue")

    assert response.status_code == 200
    payload = response.json()
    assert payload["id"] == "sql.monthly-revenue"
    assert payload["engine"] == "sql"
    assert payload["prompt_html"]
    assert {table["name"] for table in payload["tables"]} == {"orders", "order_items"}


def test_api_runs_sql(api_client: TestClient) -> None:
    response = api_client.post(
        "/api/run",
        json={"id": "sql.monthly-revenue", "code": "SELECT 1 AS value"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["ok"] is True
    assert payload["result"]["rows"] == [[1]]


def test_engine_registry_covers_every_exercise() -> None:
    assert engines.names() == {"sql", "python", "spark", "text"}
    for exercise in CATALOG.exercises.values():
        engine = engines.get(exercise["engine"])
        assert engine.name == exercise["engine"]
        assert engine.validate(exercise) == []
    with pytest.raises(engines.EngineError):
        engines.get("cobol")


def test_api_text_exercise_cannot_run_or_check(api_client: TestClient) -> None:
    text_id = next(eid for eid, ex in CATALOG.exercises.items() if ex["engine"] == "text")

    for route in ("/api/run", "/api/check"):
        response = api_client.post(route, json={"id": text_id, "code": "anything"})
        assert response.status_code == 400
        assert response.json()["detail"]


def test_api_check_updates_today_and_progress(api_client: TestClient) -> None:
    exercise = CATALOG.exercises["sql.monthly-revenue"]
    planned = api_client.get("/api/today")
    assert planned.status_code == 200

    checked = api_client.post(
        "/api/check",
        json={"id": exercise["id"], "code": exercise["solution"]},
    )
    assert checked.status_code == 200
    assert checked.json()["passed"] is True

    today = api_client.get("/api/today")
    assert today.status_code == 200
    matching_items = [item for item in today.json()["items"] if item["ref"] == exercise["id"]]
    if matching_items:
        assert all(item["done"] for item in matching_items)

    progress = api_client.get("/api/progress")
    assert progress.status_code == 200
    sql_progress = next(track for track in progress.json()["tracks"] if track["id"] == "sql")
    assert sql_progress["done"] >= 1
    assert any(item["exercise_id"] == exercise["id"] for item in progress.json()["recent"])


def test_api_quiz_flow(api_client: TestClient) -> None:
    mixed = api_client.get("/api/quiz/mix?n=3")

    assert mixed.status_code == 200
    questions = mixed.json()["questions"]
    assert len(questions) == 3
    question = questions[0]
    answered = api_client.post(
        "/api/quiz/answer",
        json={"qid": question["id"], "choice": question["answer"]},
    )

    assert answered.status_code == 200
    assert answered.json()["correct"] is True


def test_api_writeup_and_datacamp(api_client: TestClient) -> None:
    design_id = "design.ad-click-aggregation"
    content_text = (
        "Sources include impression and click events. I would partition by event date, deduplicate by "
        "event id, and publish hourly aggregates with a replayable watermark. The serving table keeps "
        "advertiser, ad, impressions, clicks, and CTR with a data-quality alert for missing partitions."
    )
    saved = api_client.put(
        f"/api/writeup/{design_id}",
        json={"content": content_text, "rubric": [1, 2], "self_score": 4, "done": True},
    )

    assert saved.status_code == 200
    assert saved.json()["content"] == content_text
    assert saved.json()["done"] == 1

    fetched = api_client.get(f"/api/writeup/{design_id}")
    assert fetched.status_code == 200
    assert fetched.json()["rubric"] == [1, 2]
    assert fetched.json()["self_score"] == 4

    course_id = "dc-assoc-de-sql"
    updated = api_client.put(f"/api/datacamp/{course_id}", json={"status": "doing"})
    assert updated.status_code == 200
    assert updated.json() == {"ok": True}
    datacamp = api_client.get("/api/datacamp")
    assert datacamp.status_code == 200
    assert datacamp.json()["status"][course_id] == "doing"


def test_api_mock_start_and_finish(api_client: TestClient) -> None:
    started = api_client.post("/api/mocks/meta-screen/start")

    assert started.status_code == 200
    run = started.json()["run"]
    assert run["mock_id"] == "meta-screen"
    run_id = run["id"]

    finished = api_client.post(f"/api/mocks/run/{run_id}/finish")

    assert finished.status_code == 200
    payload = finished.json()
    assert payload["id"] == run_id
    assert payload["finished_at"]
    assert payload["result"]["total"] == 6


def test_api_table_sparklab_and_index(api_client: TestClient) -> None:
    table = api_client.get("/api/table/orders?limit=5")
    assert table.status_code == 200
    assert len(table.json()["rows"]) == 5
    assert table.json()["row_count"] >= 5

    sparklab = api_client.get("/api/sparklab")
    assert sparklab.status_code == 200
    assert sparklab.json()["modules"]

    index = api_client.get("/")
    assert index.status_code == 200
    assert "text/html" in index.headers["content-type"]
    assert "<html" in index.text.lower()


def test_study_content_is_complete_and_linked() -> None:
    catalog = content.load()
    assert not catalog.errors
    tracks = {g["track"] for g in catalog.guides.values()}
    assert tracks == set(content.GUIDE_TRACKS)
    assert len(catalog.library) >= 50
    assert all(it["url"].startswith("https://") for it in catalog.library.values())
    for g in catalog.guides.values():
        assert all(e in catalog.exercises for e in g["exercises"])
    # todo exercicio de SQL tem pelo menos um guia ligado
    for ex in catalog.by_track("sql"):
        assert catalog.guides_for_exercise(ex["id"]), ex["id"]


def test_api_study_flow(api_client: TestClient) -> None:
    index = api_client.get("/api/guides")
    assert index.status_code == 200
    data = index.json()
    assert data["total"] >= 40 and data["library"] >= 50
    gid = data["tracks"][0]["guides"][0]["id"]

    guide = api_client.get(f"/api/guide/{gid}").json()
    assert guide["body_html"] and guide["title"]
    assert guide["read"] is False
    assert api_client.post(f"/api/guide/{gid}/read").status_code == 200
    assert api_client.get(f"/api/guide/{gid}").json()["read"] is True
    assert api_client.get("/api/guide/nao-existe").status_code == 404

    lib = api_client.get("/api/library?track=sql").json()
    assert lib["items"] and all("sql" in it["tracks"] for it in lib["items"])

    ex = api_client.get("/api/exercise/sql.dau-rolling").json()
    assert ex["study"]["guides"], "o exercicio deveria apontar guias"

    today = api_client.get("/api/today").json()
    assert any(it["kind"] == "guide" for it in today["items"])


def test_plan_item_kinds_cover_every_generated_item() -> None:
    lab_next = {"module": "m01", "title": "Fundamentos", "notebook": "http://localhost:8888/lab/tree/m01.ipynb"}
    for week in range(5):
        day = date.fromordinal(planner.start_date().toordinal() + 7 * week)
        for item in planner.build(CATALOG, day, {}, lab_next):
            assert plan_items.kind_of(item).kind == item["kind"]
    assert plan_items.kind_of({"kind": "legacy"}).kind == "unknown"


def test_guide_sources_follow_priority() -> None:
    phase = planner.PHASES[0]
    failed = next(eid for eid in CATALOG.exercises if CATALOG.guides_for_exercise(eid))
    item = planner.pick_guide(CATALOG, phase, {}, [failed], [])
    assert item["ref"] == CATALOG.guides_for_exercise(failed)[0]["id"]
    assert item["reason"].startswith("Explica")

    deck = next(d for g in CATALOG.guides.values() for d in g["decks"])
    assert planner.pick_guide(CATALOG, phase, {}, [], [deck])["reason"].startswith("Revis")
    assert planner.pick_guide(CATALOG, phase, {}, [], [])["reason"] == "Base da semana"
    assert planner.pick_guide(CATALOG, phase, dict.fromkeys(CATALOG.guides, {}), [], []) is None


@pytest.mark.parametrize("lang", ["en", "pt"])
def test_every_content_page_renders(api_client: TestClient, lang: str) -> None:
    for gid in CATALOG.guides:
        assert api_client.get(f"/api/guide/{gid}?lang={lang}").status_code == 200, gid
    for eid in CATALOG.exercises:
        assert api_client.get(f"/api/exercise/{eid}?lang={lang}").status_code == 200, eid
    for deck in CATALOG.theory:
        response = api_client.get(f"/api/quiz/{deck['id']}?n=100&lang={lang}")
        assert response.status_code == 200 and response.json()["questions"], deck["id"]


def test_yaml_list_item_with_colon_is_rejected() -> None:
    import yaml

    guide = yaml.safe_load("takeaways:\n  - Planeje backfill: lotes e custo\n")
    assert content._text_list_errors(guide["takeaways"], "takeaways")
    assert content._text_list_errors(["texto normal"], "takeaways") == []


def test_store_migrates_legacy_db_and_backs_up(scratch: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import sqlite3

    legacy = scratch / "legacy.db"
    with sqlite3.connect(legacy) as con:  # banco da versao antiga: tabelas sem user_version
        con.executescript(store.SCHEMA)
        con.execute("INSERT INTO attempts (exercise_id, track, passed, ms, reason, ts) "
                    "VALUES ('sql.x', 'sql', 1, 5, '', '2026-01-01T10:00:00')")
    monkeypatch.setattr(store, "STORE_DB", legacy)

    assert store.schema_version() == store.SCHEMA_VERSION
    assert store.status()["sql.x"]["passed"] is True
    created = store.backup(keep=2)
    assert created and created.exists()
    assert store.backup(keep=2) is None  # uma copia por dia


def test_store_export_import_roundtrip(scratch: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(store, "STORE_DB", scratch / "progress.db")
    store.record_attempt("sql.a", "sql", False, 10, "diferenca")
    store.record_attempt("sql.a", "sql", True, 12)
    store.save_draft("sql.a", "SELECT 1")
    dump = store.export_data()
    assert dump["app"] == "delta" and len(dump["tables"]["attempts"]) == 2

    store.record_attempt("sql.b", "sql", True, 1)
    counts = store.import_data(dump)
    assert counts["attempts"] == 2
    assert set(store.status()) == {"sql.a"}
    assert store.get_draft("sql.a") == "SELECT 1"
    assert list(store.backup_dir().glob("antes-da-importacao-*.db"))
    with pytest.raises(ValueError):
        store.import_data({"tables": {}})


def test_api_storage_and_export(api_client: TestClient) -> None:
    info = api_client.get("/api/storage").json()
    assert info["schema_version"] == store.SCHEMA_VERSION
    response = api_client.get("/api/export")
    assert response.status_code == 200
    assert "attachment" in response.headers["content-disposition"]
    assert "attempts" in response.json()["tables"]
    assert api_client.post("/api/import", json={"app": "outro"}).status_code == 400



def _history(pass_days: list[str], last_passed: bool = True, attempts: int = 1, passes: int = 1) -> dict:
    return {"pass_days": pass_days, "last_passed": last_passed, "attempts": attempts, "passes": passes,
            "last_ts": None}


def test_spaced_repetition_schedule() -> None:
    today = date(2026, 10, 10)
    history = {
        "a": _history(["2026-10-07"]),                          # 1 aprovacao, +3 dias: vence hoje
        "b": _history(["2026-10-09"]),                          # +3 dias: ainda nao
        "c": _history(["2026-09-01", "2026-09-05"]),            # 2 aprovacoes, +7 dias: atrasado
        "d": _history(["2026-10-08"], last_passed=False),       # recaida: volta no dia seguinte, com prioridade
        "e": _history(["2026-10-10"]),                          # aprovado hoje: nada a revisar
        "f": _history([], last_passed=False, passes=0),         # nunca aprovado: nao e revisao
    }
    due = spaced.schedule(history, today)
    assert [d.exercise_id for d in due] == ["d", "c", "a"]
    assert due[0].relapse and due[1].stage == 2
    assert [d.exercise_id for d in spaced.schedule(history, today, eligible={"a"})] == ["a"]
    assert spaced.interval(1) == 3 and spaced.interval(9) == spaced.INTERVALS[-1]


def test_plan_starts_with_due_reviews() -> None:
    sql_ids = [e["id"] for e in CATALOG.by_track("sql")][:3]
    text_id = next(eid for eid, ex in CATALOG.exercises.items() if ex["engine"] == "text")
    history = {eid: _history(["2020-01-01"]) for eid in [*sql_ids, text_id]}
    items = planner.build(CATALOG, date.today(), {}, None, history)
    reviews = [it for it in items if it["kind"] == "review"]
    assert len(reviews) == planner.REVIEWS_PER_DAY
    assert items[: len(reviews)] == reviews
    assert all(it["ref"] in sql_ids for it in reviews)  # texto nao entra em revisao de codigo

    act = plan_items.DayActivity(day="x", status={}, checks=set(), quiz_answers={}, lab_active=False,
                                 mocks_finished=set(), guides_read=set(), datacamp={},
                                 passed_today={reviews[0]["ref"]})
    plan_items.enrich(reviews, act, CATALOG, "en")
    assert [it["done"] for it in reviews] == [True, False]


def test_weak_topics_rank_by_accuracy() -> None:
    from types import SimpleNamespace

    cat = SimpleNamespace(
        exercises={"w": {"tags": ["Window functions"]}, "j": {"tags": ["joins", "window functions"]},
                   "g": {"tags": ["group by"]}},
        guides={"sql.wf": {"id": "sql.wf", "title": "Janelas", "tags": ["window functions"]}},
    )
    history = {"w": _history([], last_passed=False, attempts=3, passes=0),
               "j": _history(["2026-01-01"], attempts=2, passes=1),
               "g": _history(["2026-01-01"], attempts=2, passes=2)}  # 100%: nao e ponto fraco
    topics = insights.weak_topics(cat, history)
    assert [t["tag"] for t in topics] == ["window functions", "joins"]
    assert topics[0]["accuracy"] == 0.2 and topics[0]["exercises"] == ["w", "j"]
    assert topics[0]["guide"] == {"id": "sql.wf", "title": "Janelas"}

    real_tag = next(t.lower() for g in CATALOG.guides.values() for t in g["tags"])
    pick = planner.pick_guide(CATALOG, {"study": []}, {}, [], [], [real_tag])
    assert pick["reason"] == f"Ponto fraco: {real_tag}"


def test_api_progress_has_weak_topics_and_reviews(api_client: TestClient) -> None:
    data = api_client.get("/api/progress").json()
    assert isinstance(data["weak_topics"], list)
    assert isinstance(data["reviews_due"], int)



def _fake_review(rubric_size: int) -> dict:
    return {"verdict": "lean_hire", "score": 7, "summary": "Boa base, faltou falhas.",
            "rubric": [{"item": f"item {i}", "met": "partial", "comment": "ok"} for i in range(rubric_size)],
            "strengths": ["clareza"], "missing": ["backfill"], "follow_ups": ["E se o Kafka cair?"],
            "next_steps": ["quantifique o volume"]}


def test_review_prompt_and_validation() -> None:
    ex = next(e for e in CATALOG.exercises.values() if e["track"] == "design")
    prompt = reviewers.build_prompt(ex, "minha resposta unica")
    assert "minha resposta unica" in prompt and ex["rubric"][0] in prompt
    review = reviewers.validate_review(_fake_review(len(ex["rubric"])), len(ex["rubric"]))
    assert review["score"] == 5  # normalizado para 1..5
    with pytest.raises(reviewers.ReviewError):
        reviewers.validate_review(_fake_review(1), len(ex["rubric"]) + 1)
    with pytest.raises(reviewers.ReviewError):
        reviewers.UnavailableReviewer("sem codex").review(ex, "x")


def test_api_writeup_review_flow(api_client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    import time

    from studio.api import exercises as exercises_api

    class FakeReviewer(reviewers.WriteupReviewer):
        name = "fake"

        def available(self):
            return True, "fake"

        def review(self, ex, answer):
            return reviewers.validate_review(_fake_review(len(ex["rubric"])), len(ex["rubric"]))

    monkeypatch.setattr(exercises_api, "_reviewer", FakeReviewer)
    eid = next(eid for eid, ex in CATALOG.exercises.items() if ex["track"] == "design")
    answer = "Arquitetura com Kafka, Spark e Delta. " * 10
    api_client.put(f"/api/writeup/{eid}", json={"content": answer})

    assert api_client.post(f"/api/writeup/{eid}/review", json={"content": "curto"}).status_code == 400
    code_id = next(i for i, e in CATALOG.exercises.items() if e["engine"] == "sql")
    assert api_client.post(f"/api/writeup/{code_id}/review", json={"content": answer}).status_code == 400

    assert api_client.post(f"/api/writeup/{eid}/review", json={}).json()["status"] == "running"
    for _ in range(100):
        state = api_client.get(f"/api/writeup/{eid}/review").json()
        if state["status"] != "running":
            break
        time.sleep(0.05)
    assert state["status"] == "done", state
    assert state["last"]["review"]["verdict"] == "lean_hire" and state["stale"] is False

    api_client.put(f"/api/writeup/{eid}", json={"content": answer + " Nova secao sobre backfill."})
    assert api_client.get(f"/api/writeup/{eid}/review").json()["stale"] is True


def test_backup_is_taken_before_migrating(scratch: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import sqlite3

    legacy = scratch / "legacy.db"
    with sqlite3.connect(legacy) as con:
        con.executescript(store.SCHEMA)
    monkeypatch.setattr(store, "STORE_DB", legacy)
    copy = store.backup()
    with sqlite3.connect(copy) as con:
        assert con.execute("PRAGMA user_version").fetchone()[0] == 0  # copia fiel do banco antigo
    assert store.schema_version() == store.SCHEMA_VERSION



def _fake_codex_home(root: Path) -> Path:
    import json

    home = root / "codex"
    (home / "sessions" / "2026" / "09" / "27").mkdir(parents=True)
    (home / "models_cache.json").write_text(json.dumps({"models": [
        {"slug": "gpt-6-astra", "display_name": "GPT-6-Astra", "visibility": "list", "description": "top",
         "default_reasoning_level": "low",
         "supported_reasoning_levels": [{"effort": "low"}, {"effort": "medium"}, {"effort": "high"}]},
        {"slug": "hidden-model", "display_name": "Hidden", "visibility": "hide", "supported_reasoning_levels": []},
    ]}), encoding="utf-8")
    (home / "version.json").write_text(json.dumps({"latest_version": "9.9.9"}), encoding="utf-8")
    events = [
        {"timestamp": "2026-09-27T10:00:00Z", "type": "event_msg", "payload": {"type": "agent_message"}},
        {"timestamp": "2026-09-27T10:05:00Z", "type": "event_msg", "payload": {"type": "token_count", "rate_limits": {
            "primary": {"used_percent": 85.0, "window_minutes": 300, "resets_at": 4102444800},
            "secondary": {"used_percent": 10.0, "window_minutes": 10080, "resets_at": 1000},
            "credits": {"has_credits": False, "balance": "0"}, "plan_type": "plus"}}},
    ]
    rollout = home / "sessions" / "2026" / "09" / "27" / "rollout-x.jsonl"
    rollout.write_text("\n".join(json.dumps(e) for e in events) + "\n", encoding="utf-8")
    (home / "auth.json").write_text("{\"secret\": \"never read\"}", encoding="utf-8")
    return home


def test_codex_status_reads_local_files(scratch: Path) -> None:
    home = _fake_codex_home(scratch)
    info = codex_status.status(executable="", home=home, use_cache=False)
    assert info["cli"]["installed"] is False
    assert [m["slug"] for m in info["models"]] == ["gpt-6-astra"]
    assert info["models"][0]["efforts"] == ["low", "medium", "high"]
    limits = info["limits"]
    assert limits["plan_type"] == "plus" and limits["captured_at"] == "2026-09-27T10:05:00Z"
    assert limits["primary"]["used_percent"] == 85.0 and limits["primary"]["reset_passed"] is False
    assert limits["secondary"]["reset_passed"] is True  # janela semanal ja reiniciou
    assert info["availability"]["level"] == "low"
    assert codex_status.availability(None)["level"] == "unknown"


def test_api_codex_tab_and_reviewer_settings(api_client: TestClient, scratch: Path,
                                            monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CODEX_HOME", str(_fake_codex_home(scratch)))
    monkeypatch.setattr(codex_status, "_cache", {})
    data = api_client.get("/api/codex?refresh=true").json()
    assert data["limits"]["plan_type"] == "plus"
    assert data["reviewer"]["model"] == reviewers.DEFAULT_MODEL
    assert isinstance(data["usage"]["reviews"], int)

    assert api_client.put("/api/codex/settings", json={"model": "nao-existe", "effort": "low"}).status_code == 400
    assert api_client.put("/api/codex/settings", json={"model": "gpt-6-astra", "effort": "ultra"}).status_code == 400
    saved = api_client.put("/api/codex/settings", json={"model": "gpt-6-astra", "effort": "high"}).json()
    assert saved == {"model": "gpt-6-astra", "effort": "high"}
    assert store.get_setting("ai_codex_effort") == "high"
    store.set_setting("ai_codex_effort", reviewers.DEFAULT_EFFORT)


def test_weblinks_title_parsing_without_network() -> None:
    from studio import weblinks

    assert weblinks.page_title("<html><head><title> Apache Iceberg &amp; Spec </title></head>") == "Apache Iceberg & Spec"
    item = {"title": "Apache Iceberg table spec", "url": "https://iceberg.apache.org/spec/"}
    assert weblinks.title_matches(item, "Spec - Apache Iceberg")
    assert not weblinks.title_matches(item, "Domain for sale")
    assert weblinks.title_matches(item, "")  # PDF ou pagina sem titulo nao reprova
    assert not weblinks.title_matches({"title": "Structured interviewing", "url": "https://x.dev/structured"}, "404",
                                      "https://x.dev/structured")  # a URL do item nao conta como prova
    assert weblinks.SOFT_404.search("404") and weblinks.SOFT_404.search("Page not found")
    assert "--links" in __import__("studio.validate_content", fromlist=["MODES"]).MODES



# ------------------------------------------------------------------ apoio de IA (Claude ou Codex)
class FakeAIProvider:
    """Provedor falso: responde na hora, com o prompt recebido, sem chamar CLI nenhum."""

    name, label, default_model, default_effort = "fake", "Fake", "fake-1", "medium"

    def __init__(self) -> None:
        self.prompts: list[tuple[str, str, dict | None]] = []

    def available(self):
        return True, "Fake"

    def models(self):
        return [{"slug": "fake-1", "name": "Fake 1", "description": "", "efforts": ["low", "medium"],
                 "default_effort": "medium"}]

    def complete(self, prompt, *, system="", schema=None, model=None, effort=None, timeout=0):
        from studio.ai.providers import AIResult

        self.prompts.append((prompt, system, schema))
        data = _fake_review(len(reviewers_rubric_hint)) if schema else None
        return AIResult(text="resposta **falsa**", data=data, provider=self.name, model=model or "fake-1", ms=5)


reviewers_rubric_hint: list = []


@pytest.fixture
def fake_ai(monkeypatch: pytest.MonkeyPatch) -> FakeAIProvider:
    from studio.ai import providers as ai_providers

    fake = FakeAIProvider()
    monkeypatch.setitem(ai_providers.PROVIDERS, "fake", fake)
    store.set_setting("ai_provider", "fake")
    yield fake
    store.set_setting("ai_provider", "claude")


def _wait_job(client: TestClient, job_id: str) -> dict:
    import time

    for _ in range(200):
        job = client.get(f"/api/ai/jobs/{job_id}").json()
        if job["status"] in ("done", "error"):
            return job
        time.sleep(0.02)
    raise AssertionError("job de IA nao terminou")


def test_ai_provider_commands_are_tool_free_and_sandboxed(scratch: Path) -> None:
    import subprocess

    from studio.ai import providers as ai_providers

    schema = {"type": "object", "properties": {"ok": {"type": "boolean"}}, "required": ["ok"]}
    claude = ai_providers.ClaudeProvider()._command("claude.exe", scratch, "sonnet", "low", "papel", schema,
                                                    scratch / "o.json")
    assert claude[claude.index("--tools") + 1] == "" and "--no-session-persistence" in claude
    assert claude[claude.index("--system-prompt") + 1] == "papel" and "--json-schema" in claude
    codex = ai_providers.CodexProvider()._command("codex", scratch, "gpt-6-astra", "low", "", schema,
                                                  scratch / "o.json")
    assert codex[codex.index("-s") + 1] == "read-only" and "--ephemeral" in codex
    assert (scratch / "schema.json").exists() and codex[-1] == "-"

    ok = subprocess.CompletedProcess([], 0, stdout='{"is_error": false, "result": "oi", "structured_output": {"ok": true}, "total_cost_usd": 0.01}', stderr="")
    text, data, extra = ai_providers.ClaudeProvider()._parse(ok, scratch / "none")
    assert text == "oi" and data == {"ok": True} and extra["cost_usd"] == 0.01
    with pytest.raises(ai_providers.AIError):
        ai_providers.ClaudeProvider()._parse(subprocess.CompletedProcess([], 1, stdout="", stderr="boom"), scratch)
    assert ai_providers.get("nao-existe").available()[0] is False


def test_every_ai_task_builds_a_prompt_from_server_context() -> None:
    from studio.ai import tasks as ai_tasks
    from studio.runners import sql_runner as runner

    sql_id = next(i for i, e in CATALOG.exercises.items() if e["engine"] == "sql")
    guide_id = next(iter(CATALOG.guides))
    question_id = next(iter(CATALOG.questions))
    payloads = {
        "exercise.hint": {"exercise_id": sql_id, "code": "SELECT 1"},
        "exercise.explain_error": {"exercise_id": sql_id, "code": "SELECT 1",
                                   "result": {"passed": False, "reason": "diferenca na linha 1"}},
        "exercise.review_code": {"exercise_id": sql_id, "code": "SELECT 1"},
        "quiz.explain": {"question_id": question_id, "choice": 0},
        "guide.ask": {"guide_id": guide_id, "question": "Quando usar isso?"},
        "sparklab.ask": {"module_id": "m00", "question": "O que e lazy evaluation?"},
        "coach.plan": {},
        "datacamp.advice": {},
        "playground.explain": {"engine": "sql", "code": "SELECT 1", "result": {"ok": True, "text": "1"}},
        "data.questions": {"table": "orders"},
        "chat": {"page": "Hoje", "question": "Por onde comeco?"},
        "aws.tutor": {"question": "Kinesis ou MSK?", "module_id": "streaming"},
    }
    tables = runner.schema()
    assert set(payloads) | {"mock.debrief"} == set(ai_tasks.TASKS)
    for name, payload in payloads.items():
        prompt = ai_tasks.get(name).build(ai_tasks.TaskContext(CATALOG, tables, payload))
        assert len(prompt) > 100, name
    assert "SELECT 1" in ai_tasks.get("exercise.hint").build(ai_tasks.TaskContext(CATALOG, tables, payloads["exercise.hint"]))
    with pytest.raises(ai_tasks.AIError):
        ai_tasks.get("guide.ask").build(ai_tasks.TaskContext(CATALOG, tables, {"guide_id": guide_id}))
    with pytest.raises(ai_tasks.AIError):
        ai_tasks.get("nao-existe")


def test_exercise_review_shows_reference_only_after_passing(monkeypatch: pytest.MonkeyPatch) -> None:
    from studio.ai import tasks as ai_tasks

    ex = next(e for e in CATALOG.exercises.values() if e["engine"] == "sql")
    ctx = ai_tasks.TaskContext(CATALOG, {}, {"exercise_id": ex["id"], "code": "SELECT 1"})
    monkeypatch.setattr(store, "status", lambda: {})
    assert "Solucao de referencia" not in ai_tasks.get("exercise.review_code").build(ctx)
    monkeypatch.setattr(store, "status", lambda: {ex["id"]: {"passed": True}})
    assert "Solucao de referencia" in ai_tasks.get("exercise.review_code").build(ctx)


def test_api_ai_flow_with_fake_provider(api_client: TestClient, fake_ai: FakeAIProvider) -> None:
    info = api_client.get("/api/ai").json()
    assert info["provider"] == "fake"
    assert {"exercise.hint", "chat", "coach.plan"} <= {t["name"] for t in info["tasks"]}

    sql_id = next(i for i, e in CATALOG.exercises.items() if e["engine"] == "sql")
    job = api_client.post("/api/ai/ask", json={"task": "exercise.hint", "exercise_id": sql_id, "code": "SELECT 42"}).json()
    done = _wait_job(api_client, job["id"])
    assert done["status"] == "done" and done["response"] == "resposta **falsa**"
    prompt, system, _ = fake_ai.prompts[-1]
    assert "SELECT 42" in prompt and "tutor do delta" in system
    history = api_client.get(f"/api/ai/history?context_key=exercise_id:{sql_id}").json()["items"]
    assert history and history[0]["status"] == "done"

    assert api_client.post("/api/ai/ask", json={"task": "guide.ask", "guide_id": "x"}).status_code == 400
    assert api_client.post("/api/ai/ask", json={"task": "chat", "question": "oi", "provider": "nao-existe"}).status_code == 400
    assert api_client.get("/api/ai/jobs/nao-existe").status_code == 404


def test_ai_settings_validation(api_client: TestClient, fake_ai: FakeAIProvider) -> None:
    assert api_client.put("/api/ai/settings", json={"provider": "gpt"}).status_code == 400
    assert api_client.put("/api/ai/settings", json={"fake": {"model": "fake-1", "effort": "max"}}).status_code == 400
    saved = api_client.put("/api/ai/settings", json={"fake": {"model": "fake-1", "effort": "low"}}).json()
    assert saved["fake"] == {"model": "fake-1", "effort": "low"}


def test_writeup_reviewer_uses_the_default_ai_provider(fake_ai: FakeAIProvider) -> None:
    ex = next(e for e in CATALOG.exercises.values() if e["track"] == "design")
    reviewers_rubric_hint[:] = ex["rubric"]
    reviewer = reviewers.default_reviewer()
    assert isinstance(reviewer, reviewers.ProviderReviewer) and reviewer.available()[0]
    review = reviewer.review(ex, "resposta longa " * 20)
    assert review["verdict"] == "lean_hire" and fake_ai.prompts[-1][2] == reviewers.REVIEW_SCHEMA


def test_writeup_reviewer_falls_back_to_plain_json() -> None:
    import json as _json

    from studio.ai.providers import AIError, AIResult

    ex = next(e for e in CATALOG.exercises.values() if e["track"] == "design")

    class FlakySchemaProvider:
        label = "Flaky"

        def available(self):
            return True, "Flaky"

        def complete(self, prompt, *, system="", schema=None, **kwargs):
            if schema:
                raise AIError("Claude: error_max_structured_output_retries")
            assert "APENAS com um objeto JSON" in prompt and "entrevistador" in system
            body = _json.dumps(_fake_review(len(ex["rubric"])))
            return AIResult(text=f"```json\n{body}\n```")

    review = reviewers.ProviderReviewer(FlakySchemaProvider(), "m", "low").review(ex, "resposta " * 50)
    assert review["verdict"] == "lean_hire" and len(review["rubric"]) == len(ex["rubric"])



def test_aws_roadmap_links_real_content(api_client: TestClient) -> None:
    roadmap = CATALOG.aws
    assert roadmap["modules"] and {d["id"] for d in roadmap["exam"]["domains"]} == {"d1", "d2", "d3", "d4"}
    assert sum(d["weight"] for d in roadmap["exam"]["domains"]) == 100
    assert content.validate_aws_roadmap(roadmap, CATALOG) == []
    for m in roadmap["modules"]:
        assert m["guides"] and m["exercises"], m["id"]
    data = api_client.get("/api/aws").json()
    assert len(data["modules"]) == len(roadmap["modules"]) and data["total"] > 0
    assert data["quiz"]["count"] >= 20 and data["library"] and data["exam"]["source"]["url"].startswith("https://")
    assert all(m["guides"] and m["exercises"] for m in data["modules"])


# ------------------------------------------------------------------ versao mobile
def test_lan_policy_requires_pairing_and_blocks_code_and_settings() -> None:
    from studio import mobile

    tok = mobile.token()
    assert mobile.token() == tok  # criado uma vez e guardado
    for path in ("/m", "/m/", "/static/mobile/mobile.js", "/favicon.ico"):
        assert mobile.lan_policy("GET", path, None) is None, path
    assert mobile.lan_policy("GET", "/api/mobile/home", None)[0] == 401
    assert mobile.lan_policy("GET", "/api/mobile/home", tok[:-1] + "x")[0] == 401
    assert mobile.lan_policy("GET", "/api/mobile/home", tok) is None
    assert mobile.lan_policy("POST", "/api/quiz/answer", tok) is None
    blocked = (("POST", "/api/run"), ("POST", "/api/check"), ("POST", "/api/import"), ("POST", "/api/reload"),
               ("POST", "/api/spark/start"), ("PUT", "/api/settings"), ("PUT", "/api/ai/settings"),
               ("PUT", "/api/codex/settings"), ("PUT", "/api/exercise/sql.x/draft"), ("DELETE", "/api/exercise/sql.x/draft"),
               ("GET", "/api/mobile/status"), ("POST", "/api/mobile/enable"), ("POST", "/api/mobile/rotate"))
    for method, path in blocked:
        assert mobile.lan_policy(method, path, tok)[0] == 403, path

    assert mobile.is_lan({"server": ("192.168.0.2", mobile.LAN_PORT)}) and not mobile.is_lan({"server": ("127.0.0.1", 8000)})
    new = mobile.rotate_token()
    assert new != tok and mobile.lan_policy("GET", "/api/mobile/ping", tok)[0] == 401
    assert mobile.lan_policy("GET", "/api/mobile/ping", new) is None


def test_lan_port_serves_the_phone_but_never_runs_code(api_client: TestClient) -> None:
    from studio import mobile

    lan = TestClient(server.app, base_url=f"http://testserver:{mobile.LAN_PORT}")  # mesma app, porta do celular
    page = lan.get("/m")
    assert page.status_code == 200 and "/static/mobile/mobile.js" in page.text
    assert lan.get("/static/mobile/manifest.webmanifest").status_code == 200
    assert lan.get("/api/mobile/home").status_code == 401
    assert lan.get("/api/export").status_code == 401

    headers = {"X-Delta-Token": mobile.token()}
    assert lan.get("/api/mobile/ping", headers=headers).json() == {"ok": True}
    assert lan.get("/api/mobile/home?lang=pt", headers=headers).status_code == 200
    run = lan.post("/api/run", json={"id": "sql.monthly-revenue", "code": "SELECT 1"}, headers=headers)
    assert run.status_code == 403 and "PC" in run.json()["detail"]
    assert lan.get("/api/mobile/status", headers=headers).status_code == 403
    # no PC nada muda: sem token e com tudo liberado
    assert api_client.get("/api/mobile/status").status_code == 200
    assert api_client.post("/api/run", json={"id": "sql.monthly-revenue", "code": "SELECT 1"}).status_code == 200


def test_api_mobile_enable_rotate_and_pairing_url(api_client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    from studio import mobile
    from studio.api.deps import STATE

    calls: list[str] = []
    monkeypatch.setattr(mobile.LanServer, "start", lambda self, timeout=5: calls.append("start") or True)
    monkeypatch.setattr(mobile.LanServer, "stop", lambda self: calls.append("stop"))
    monkeypatch.setattr(mobile, "lan_addresses", lambda: ["192.168.0.10"])
    STATE.pop("lan", None)
    try:
        on = api_client.post("/api/mobile/enable", json={"enabled": True}).json()
        assert on["enabled"] and calls == ["start"] and store.get_setting("mobile_enabled") == "1"
        assert on["urls"] == [f"http://192.168.0.10:{mobile.LAN_PORT}/m#pair={mobile.token()}"]
        rotated = api_client.post("/api/mobile/rotate").json()
        assert rotated["urls"][0] != on["urls"][0] and rotated["urls"][0].endswith(mobile.token())
        off = api_client.post("/api/mobile/enable", json={"enabled": False}).json()
        assert not off["enabled"] and calls == ["start", "stop"]

        monkeypatch.setattr(mobile.LanServer, "start", lambda self, timeout=5: False)
        assert api_client.post("/api/mobile/enable", json={"enabled": True}).status_code == 409
        assert store.get_setting("mobile_enabled") == "0"
    finally:
        STATE.pop("lan", None)
        store.set_setting("mobile_enabled", "0")


def test_api_mobile_home_marks_what_the_phone_can_do(api_client: TestClient) -> None:
    home = api_client.get("/api/mobile/home?lang=pt").json()
    assert home["items"] and home["total"] == len(home["items"])
    for it in home["items"]:
        if it["kind"] in ("exercise", "review"):
            is_text = CATALOG.exercises[it["ref"]]["engine"] == "text"
            assert it["mobile"] == is_text and it["link"] == f"#/{'text' if is_text else 'read'}/{it['ref']}"
        elif it["kind"] in ("quiz", "guide"):
            assert it["mobile"] and it["link"]
        elif it["kind"] in ("mock", "sparklab"):
            assert not it["mobile"]
    assert {d["id"] for d in home["decks"]} == {d["id"] for d in CATALOG.theory}
    assert home["cards"]["total"] > 100 and home["study"]["total"] == len(CATALOG.guides)
    assert sum(t["total"] for t in home["tracks"]) == len(CATALOG.exercises)

    texts = api_client.get("/api/mobile/texts?lang=pt").json()["items"]
    assert len(texts) == sum(e["engine"] == "text" for e in CATALOG.exercises.values())
    assert {t["track"] for t in texts} >= {"design", "behavioral"}


def test_mobile_cards_follow_leitner(api_client: TestClient) -> None:
    from datetime import timedelta

    from studio import mobile

    cards = mobile.build_cards(CATALOG)
    assert {c["id"].split(":")[0] for c in cards} == {"take", "pit", "rubric", "aws", "aws-q"}
    assert len({c["id"] for c in cards}) == len(cards)
    assert all(c["front"] and c["back_html"] and c["source"].startswith("#/") for c in cards)

    data = api_client.get("/api/mobile/cards?deck=aws&limit=500").json()
    assert data["cards"] and len(data["cards"]) <= 100 and all(c["deck"] == "aws" for c in data["cards"])
    card = next(c for c in data["cards"] if c["state"] is None)
    today = date.today()

    def review(knew: bool) -> dict:
        return api_client.post("/api/mobile/cards/review", json={"card_id": card["id"], "knew": knew}).json()

    first = review(True)
    assert first["box"] == 1 and first["due"] == (today + timedelta(days=store.CARD_INTERVALS[0])).isoformat()
    second = review(True)
    assert second["box"] == 2 and second["due"] == (today + timedelta(days=store.CARD_INTERVALS[1])).isoformat()
    lapse = review(False)
    assert lapse["box"] == 1 and lapse["due"] == today.isoformat() and lapse["lapses"] == 1 and lapse["reviews"] == 3
    again = api_client.get("/api/mobile/cards?deck=aws&limit=100").json()
    assert again["cards"][0]["id"] == card["id"]  # vencido hoje: volta primeiro
    assert store.activity().get(today.isoformat(), 0) >= 3
    assert api_client.post("/api/mobile/cards/review", json={"card_id": "nao:existe", "knew": True}).status_code == 404


def test_ai_job_comes_with_rendered_html(api_client: TestClient, fake_ai: FakeAIProvider) -> None:
    job = api_client.post("/api/ai/ask", json={"task": "chat", "question": "oi", "page": "celular"}).json()
    done = _wait_job(api_client, job["id"])
    assert done["status"] == "done" and "<strong>falsa</strong>" in done["response_html"]


def test_phone_resends_are_idempotent(api_client: TestClient) -> None:
    q = next(iter(CATALOG.questions.values()))
    before = store.quiz_stats()["decks"].get(q["deck"], {}).get("answered", 0)
    body = {"qid": q["id"], "choice": q["answer"], "event_id": "ev-quiz-1"}
    first = api_client.post("/api/quiz/answer", json=body).json()
    again = api_client.post("/api/quiz/answer", json=body).json()
    assert first["correct"] and not first["duplicate"] and again["duplicate"]
    assert store.quiz_stats()["decks"][q["deck"]]["answered"] == before + 1

    card = next(c for c in api_client.get("/api/mobile/cards?deck=design&limit=100").json()["cards"] if c["state"] is None)
    review = {"card_id": card["id"], "knew": True, "event_id": "ev-card-1"}
    one = api_client.post("/api/mobile/cards/review", json=review).json()
    two = api_client.post("/api/mobile/cards/review", json=review).json()
    assert one["reviews"] == 1 and two["reviews"] == 1 and two["duplicate"] and two["box"] == one["box"]
    assert len(api_client.get("/api/mobile/cards?limit=-5").json()["cards"]) >= 1  # limite fora da faixa vira 1..100


def test_ai_from_the_phone_only_uses_tool_free_providers(api_client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    from studio import mobile
    from studio.ai import providers as ai_providers

    safe, risky = FakeAIProvider(), FakeAIProvider()
    safe.tool_free, risky.name = True, "risky"  # risky: como o Codex, tem ferramentas
    monkeypatch.setattr(ai_providers, "PROVIDERS", {"risky": risky, "safe": safe})
    store.set_setting("ai_provider", "risky")
    try:
        # no PC vale o provedor escolhido
        job = api_client.post("/api/ai/ask", json={"task": "chat", "question": "oi"}).json()
        assert job["provider"] == "risky"
        # pelo celular, o provedor com ferramentas cede lugar ao sem ferramentas
        lan = TestClient(server.app, base_url=f"http://testserver:{mobile.LAN_PORT}")
        headers = {"X-Delta-Token": mobile.token()}
        job = lan.post("/api/ai/ask", json={"task": "chat", "question": "oi", "provider": "risky"}, headers=headers).json()
        assert job["provider"] == "safe"
        assert _wait_job(api_client, job["id"])["status"] == "done"
        monkeypatch.setattr(ai_providers, "PROVIDERS", {"risky": risky})
        denied = lan.post("/api/ai/ask", json={"task": "chat", "question": "oi"}, headers=headers)
        assert denied.status_code == 400 and "Claude" in denied.json()["detail"]
        assert ai_providers.TOOLS_ALLOWED.get() is True  # a restricao nao vaza para fora do pedido
    finally:
        store.set_setting("ai_provider", "claude")
