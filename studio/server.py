"""API + app web do delta.  Rode com:  .venv\\Scripts\\python.exe -m uvicorn studio.server:app --port 8000"""
from __future__ import annotations

import random
import re
import socket
import threading
from contextlib import asynccontextmanager
from datetime import date, timedelta
from functools import lru_cache

import markdown as md
import yaml
from fastapi import Body, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from sparklab import progress as lab_progress
from studio import content, datagen, planner, store
from studio.paths import ROOT, STATIC
from studio.runners import py_runner, sql_runner
from studio.runners.spark_runner import manager as spark

JUPYTER = "http://localhost:8888/lab/tree/"
STATE: dict = {}


def catalog() -> content.Catalog:
    return STATE["catalog"]


@asynccontextmanager
async def lifespan(_app):
    datagen.build()
    STATE["catalog"] = content.load()
    STATE["schema"] = sql_runner.schema()
    if store.get_setting("auto_spark", "1") == "1":
        spark.start()
    threading.Thread(target=_warm_sql, daemon=True).start()
    yield
    spark.stop()


app = FastAPI(title="delta", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.middleware("http")
async def no_stale_assets(request, call_next):
    """Sempre revalida HTML/JS/CSS: depois de uma atualizacao do app o navegador nao fica com versao velha."""
    response = await call_next(request)
    if request.url.path == "/" or request.url.path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-cache"
    return response


LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s")


def _fix_lists(text: str) -> str:
    """Python-Markdown exige linha em branco antes de uma lista; o conteudo nem sempre tem."""
    out, fence, prev = [], False, ""
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fence = not fence
        if not fence and LIST_ITEM.match(line) and prev.strip() and not LIST_ITEM.match(prev) \
                and not prev.startswith((" ", "\t")):
            out.append("")
        out.append(line)
        prev = line
    return "\n".join(out)


@lru_cache(maxsize=2048)
def render(text: str | None) -> str:
    if not text:
        return ""
    return md.markdown(_fix_lists(text), extensions=["fenced_code", "tables", "sane_lists"])


def ex_or_404(eid: str) -> dict:
    ex = catalog().exercises.get(eid)
    if not ex:
        raise HTTPException(404, f"Exercicio {eid} nao encontrado")
    return ex


def ex_state(s: dict | None) -> str:
    if not s:
        return "new"
    if s.get("passed"):
        return "done"
    return "tried" if s.get("attempts") or s.get("written") else "new"


def tr(ex: dict, field: str, lang: str | None):
    """Campo traduzido (content/i18n/pt) quando lang=pt; cai para o original em ingles."""
    if lang == "pt":
        t = catalog().pt_exercises.get(ex["id"]) or {}
        if t.get(field):
            return t[field]
    return ex.get(field)


def tr_q(q: dict, field: str, lang: str | None):
    if lang == "pt":
        t = catalog().pt_questions.get(q["id"]) or {}
        if t.get(field):
            return t[field]
    return q.get(field)


def index_entry(ex: dict, st: dict, lang: str | None = None) -> dict:
    s = st.get(ex["id"])
    return {k: ex.get(k) for k in ("id", "track", "level", "companies", "tags", "minutes", "engine")} | {
        "title": tr(ex, "title", lang), "state": ex_state(s), "attempts": (s or {}).get("attempts", 0)}


# ------------------------------------------------------------------ app
@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/api/bootstrap")
def bootstrap(lang: str = "en"):
    cat, st = catalog(), store.status()
    tracks = []
    for t in content.TRACKS:
        exs = cat.by_track(t["id"])
        tracks.append({**t, "total": len(exs), "done": sum(1 for e in exs if st.get(e["id"], {}).get("passed"))})
    return {
        "tracks": tracks,
        "exercises": [index_entry(e, st, lang) for t in content.TRACK_IDS for e in cat.by_track(t)],
        "i18n": {"pt_exercises": len(cat.pt_exercises), "pt_questions": len(cat.pt_questions)},
        "decks": [{"id": d["id"], "title": d["title"], "count": len(d.get("questions") or [])} for d in cat.theory],
        "schema": STATE["schema"],
        "mocks": cat.mocks,
        "content_errors": cat.errors,
        "study": {"read": len(set(store.guide_reads()) & set(cat.guides)), "total": len(cat.guides)},
        "settings": {"start_date": planner.start_date().isoformat(),
                     "auto_spark": store.get_setting("auto_spark", "1") == "1"},
    }


@app.get("/api/status")
def status():
    return {"spark": spark.status(), "jupyter": _port_open(8888), "duckdb": True}


def _port_open(port: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.15)
        return s.connect_ex(("127.0.0.1", port)) == 0


@app.post("/api/spark/start")
def spark_start():
    spark.start()
    return spark.status()


@app.post("/api/reload")
def reload_content():
    STATE["catalog"] = content.load()
    render.cache_clear()
    return {"errors": catalog().errors, "exercises": len(catalog().exercises)}


# ------------------------------------------------------------------ exercicios
@app.get("/api/exercise/{eid}")
def exercise(eid: str, lang: str = "en"):
    ex = ex_or_404(eid)
    st = store.status().get(eid) or {}
    schema = STATE["schema"]
    out = {k: ex.get(k) for k in ("id", "track", "level", "companies", "tags", "minutes", "engine",
                                  "starter", "template")}
    out.update(
        title=tr(ex, "title", lang),
        rubric=tr(ex, "rubric", lang),
        prompt_html=render(tr(ex, "prompt", lang)),
        lang=lang,
        translated=lang == "pt" and eid in catalog().pt_exercises,
        hints=[render(h) for h in ex.get("hints") or []],
        tables=[{"name": t, **schema[t]} for t in ex.get("tables") or [] if t in schema],
        draft=store.get_draft(eid),
        state=ex_state(st),
        attempts=st.get("attempts", 0),
        solution_seen=bool(st.get("solution_seen")),
        has_setup=bool(ex.get("setup")),
        setup=ex.get("setup") if ex["engine"] == "sql" else None,
        writeup=store.get_writeup(eid) if ex["engine"] == "text" else None,
        check_mode=(ex.get("check") or {}).get("mode", "result"),
        ordered=bool((ex.get("check") or {}).get("ordered")),
    )
    track = catalog().by_track(ex["track"])
    ids = [e["id"] for e in track]
    i = ids.index(eid)
    reads = store.guide_reads()
    guides = catalog().guides_for_exercise(eid)
    tags = [t for g in guides for t in g.get("tags") or []] + list(ex.get("tags") or [])
    out["study"] = {
        "guides": [{"id": g["id"], "title": g["title"], "summary": g["summary"], "minutes": g.get("minutes"),
                    "read": g["id"] in reads} for g in guides],
        "library": [_lib_public(it) for it in content.library_for(catalog(), ex["track"] if ex["track"] in
                    content.GUIDE_TRACKS else "etl", tags, 4)],
    }
    out["prev"] = ids[i - 1] if i > 0 else None
    out["next"] = ids[i + 1] if i + 1 < len(ids) else None
    return out


@app.get("/api/exercise/{eid}/solution")
def solution(eid: str, lang: str = "en"):
    ex = ex_or_404(eid)
    store.mark_solution_seen(eid)
    return {"solution": ex.get("solution") or ex.get("reference"), "explain_html": render(ex.get("explain")),
            "reference_html": render(tr(ex, "reference", lang)) if ex["engine"] == "text" else None}


@app.put("/api/exercise/{eid}/draft")
def save_draft(eid: str, body: dict = Body(...)):
    ex_or_404(eid)
    store.save_draft(eid, body.get("code", ""))
    return {"ok": True}


@app.delete("/api/exercise/{eid}/draft")
def reset_draft(eid: str):
    store.delete_draft(eid)
    return {"ok": True}


def _engine_run(engine: str, code: str, ex: dict | None) -> dict:
    ex = ex or {}
    if engine == "sql":
        return sql_runner.run(code, ex.get("setup"))
    if engine == "python":
        return py_runner.run(code)
    if engine == "spark":
        return spark.request({"mode": "run", "code": code, "setup": ex.get("setup"), "conf": ex.get("conf")})
    raise HTTPException(400, f"engine {engine} nao executa codigo")


@app.post("/api/run")
def run(body: dict = Body(...)):
    ex = catalog().exercises.get(body.get("id") or "")
    engine = ex["engine"] if ex else body.get("engine", "sql")
    return _engine_run(engine, body.get("code", ""), ex)


@app.post("/api/check")
def check(body: dict = Body(...)):
    ex = ex_or_404(body.get("id", ""))
    code = body.get("code", "")
    store.save_draft(ex["id"], code)
    eng = ex["engine"]
    if eng == "sql":
        res = sql_runner.check(code, ex["solution"], ex.get("setup"), ex.get("check"), cache_key=ex["id"])
    elif eng == "python":
        res = py_runner.check(code, ex["tests"])
    elif eng == "spark":
        res = spark.request({"mode": "check", "code": code, "solution": ex["solution"], "setup": ex.get("setup"),
                             "conf": ex.get("conf"), "check": ex.get("check"), "cache_key": ex["id"]})
    else:
        raise HTTPException(400, "exercicio de texto: use /api/writeup")
    passed = bool(res.get("passed"))
    store.record_attempt(ex["id"], ex["track"], passed, res.get("ms"), res.get("reason", ""))
    if passed:
        st = store.status().get(ex["id"], {})
        res["first_time"] = st.get("attempts", 0) >= 1 and st.get("first_pass", "")[:16] == store.now()[:16]
    return res


@app.get("/api/writeup/{eid}")
def get_writeup(eid: str):
    ex_or_404(eid)
    return store.get_writeup(eid) or {}


@app.put("/api/writeup/{eid}")
def put_writeup(eid: str, body: dict = Body(...)):
    ex_or_404(eid)
    store.save_writeup(eid, body.get("content", ""), body.get("rubric") or [], body.get("self_score"),
                       bool(body.get("done")))
    return store.get_writeup(eid)


# ------------------------------------------------------------------ dados
@app.get("/api/schema")
def schema():
    return STATE["schema"]


@app.get("/api/table/{name}")
def table(name: str, limit: int = 50):
    try:
        return sql_runner.sample(name, min(limit, 500))
    except KeyError:
        raise HTTPException(404, "tabela desconhecida") from None


# ------------------------------------------------------------------ quiz
@app.get("/api/quiz/{deck}")
def quiz(deck: str, n: int = 8, lang: str = "en"):
    cat = catalog()
    stats = store.quiz_stats()
    last = stats["last"]
    if deck == "review":
        pool = [q for q in cat.questions.values() if last.get(q["id"]) is False]
    elif deck == "mix":
        pool = list(cat.questions.values())
    else:
        pool = [q for q in cat.questions.values() if q["deck"] == deck]
    if not pool:
        return {"questions": [], "stats": stats}
    rnd = random.Random()
    unseen = [q for q in pool if q["id"] not in last]
    wrong = [q for q in pool if last.get(q["id"]) is False]
    rest = [q for q in pool if last.get(q["id"]) is True]
    for group in (unseen, wrong, rest):
        rnd.shuffle(group)
    picked = (wrong[: max(1, n // 4)] + unseen + wrong + rest)
    seen, questions = set(), []
    for q in picked:
        if q["id"] not in seen:
            seen.add(q["id"])
            questions.append({"id": q["id"], "deck": q["deck"], "q_html": render(tr_q(q, "q", lang)),
                              "options": [render(o) for o in tr_q(q, "options", lang)], "answer": q["answer"],
                              "explain_html": render(q.get("explain")), "last": last.get(q["id"])})
        if len(questions) >= n:
            break
    return {"questions": questions, "stats": stats}


@app.post("/api/quiz/answer")
def quiz_answer(body: dict = Body(...)):
    q = catalog().questions.get(body.get("qid", ""))
    if not q:
        raise HTTPException(404, "pergunta nao encontrada")
    try:
        choice = int(body.get("choice", -1))
    except (TypeError, ValueError):
        raise HTTPException(400, "choice deve ser um numero") from None
    correct = choice == q["answer"]
    store.record_answer(q["id"], q["deck"], correct)
    return {"correct": correct, "answer": q["answer"]}


# ------------------------------------------------------------------ spark lab (notebooks)
def sparklab_state() -> dict:
    mods = yaml.safe_load((ROOT / "curriculum.yaml").read_text(encoding="utf-8"))["modules"]
    st = lab_progress.status()
    nxt = None
    out = []
    for m in mods:
        exs = []
        for e in m["exercises"]:
            s = st.get(e["id"], {})
            exs.append({"id": e["id"], "title": e["title"], "level": e.get("level"),
                        "state": "done" if s.get("passed") else ("tried" if s.get("attempts") else "new")})
            if not s.get("passed") and nxt is None:
                nxt = {"module": m["id"], "title": m["title"], "notebook": JUPYTER + m["notebook"]}
        out.append({"id": m["id"], "title": m["title"], "summary": m.get("summary"), "topics": m.get("topics", []),
                    "notebook": JUPYTER + m["notebook"], "exercises": exs,
                    "done": sum(e["state"] == "done" for e in exs), "total": len(exs),
                    "references": m.get("references", [])})
    return {"modules": out, "next": nxt, "jupyter": _port_open(8888), "active_days": lab_progress.active_days()}


@app.get("/api/sparklab")
def sparklab():
    return sparklab_state()


# ------------------------------------------------------------------ hoje, progresso
def _item_done(item: dict, st: dict, checks: set[str], quiz_today: dict, lab_today: bool, mocks_today: set,
               guides_today: set) -> bool:
    if item["key"] in checks:
        return True
    k = item["kind"]
    if k == "exercise":
        return bool(st.get(item["ref"], {}).get("passed"))
    if k == "quiz":
        return quiz_today.get(item["ref"], 0) >= item.get("size", 8)
    if k == "sparklab":
        return lab_today
    if k == "mock":
        return item["ref"] in mocks_today
    if k == "guide":
        return item["ref"] in guides_today
    return False


@app.get("/api/today")
def today(lang: str = "en"):
    cat, st = catalog(), store.status()
    lab = sparklab_state()
    plan = planner.today_plan(cat, st, lab["next"])
    day = plan["day"]
    reads = store.guide_reads()
    if cat.guides and not any(it["kind"] == "guide" for it in plan["items"]) and not plan.get("guide_checked"):
        g = planner.pick_guide(cat, plan["phase"], reads, store.recent_failures(), store.recent_wrong_decks())
        if g:  # planos gerados antes dos guias existirem ganham o estudo do dia uma vez
            plan["items"].insert(max(0, len(plan["items"]) - 2), g)
        store.save_plan(day, plan["items"])
    guides_today = {gid for gid, r in reads.items() if (r.get("last_ts") or "")[:10] == day}
    checks = store.plan_checks(day)
    quiz_today: dict[str, int] = {}
    for r in store._read("SELECT deck, COUNT(*) n FROM quiz_answers WHERE substr(ts, 1, 10) = ? GROUP BY deck", (day,)):
        quiz_today[r["deck"]] = r["n"]
    lab_today = day in lab["active_days"]
    mocks_today = {m["mock_id"] for m in store.mock_runs() if (m.get("finished_at") or "")[:10] == day}
    dc = store.datacamp_status()
    for it in plan["items"]:
        it["done"] = _item_done(it, st, checks, quiz_today, lab_today, mocks_today, guides_today)
        if it["kind"] == "exercise" and it["ref"] in cat.exercises:
            it["companies"] = cat.exercises[it["ref"]].get("companies", [])
            it["title"] = tr(cat.exercises[it["ref"]], "title", lang)
        if it["kind"] == "quiz":
            it["progress"] = quiz_today.get(it["ref"], 0)
        if it["kind"] == "datacamp":
            it["course"] = _datacamp_pick(cat, dc, it["ref"])
    plan["done"] = sum(it["done"] for it in plan["items"])
    plan["total"] = len(plan["items"])
    plan["minutes"] = sum(it.get("minutes", 0) for it in plan["items"])
    plan["phases"] = planner.PHASES
    return plan


def _datacamp_pick(cat, dc: dict, areas: list[str]) -> dict | None:
    for status_wanted in ("doing", None):
        for area in cat.datacamp:
            if area["id"] not in areas:
                continue
            for c in area["courses"]:
                s = dc.get(c["id"])
                if (status_wanted == "doing" and s == "doing") or (status_wanted is None and s not in ("done", "skip")):
                    return {**c, "area": area["title"], "status": s or "todo"}
    return None


@app.post("/api/today/check")
def today_check(body: dict = Body(...)):
    store.toggle_check(store.today(), body["key"], bool(body.get("value", True)))
    return {"ok": True}


@app.post("/api/today/regenerate")
def today_regenerate():
    store._write("DELETE FROM plans WHERE day = ?", (store.today(),))
    return today()


@app.get("/api/progress")
def progress_view(lang: str = "en"):
    cat, st = catalog(), store.status()
    lab = sparklab_state()
    act = store.activity(extra_days=lab["active_days"])
    per_track = []
    for t in content.TRACKS:
        exs = cat.by_track(t["id"])
        by_level = {lvl: {"done": 0, "total": 0} for lvl in content.LEVELS}
        for e in exs:
            by_level[e["level"]]["total"] += 1
            by_level[e["level"]]["done"] += int(bool(st.get(e["id"], {}).get("passed")))
        per_track.append({"id": t["id"], "title": t["title"], "total": len(exs),
                          "done": sum(v["done"] for v in by_level.values()), "levels": by_level})
    titles = {e["id"]: tr(e, "title", lang) for e in cat.exercises.values()}
    recent = [{**a, "title": titles.get(a["exercise_id"], a["exercise_id"])} for a in store.recent_attempts(25)]
    start = date.today() - timedelta(days=7 * 26 - 1)
    heat = [{"day": (start + timedelta(days=i)).isoformat(),
             "n": act.get((start + timedelta(days=i)).isoformat(), 0)} for i in range(7 * 26)]
    dc = store.datacamp_status()
    return {
        "tracks": per_track,
        "heatmap": heat,
        "streak": store.streak({d for d, n in act.items() if n}),
        "active_days": sum(1 for n in act.values() if n),
        "quiz": store.quiz_stats(),
        "decks": [{"id": d["id"], "title": d["title"], "count": len(d.get("questions") or [])} for d in cat.theory],
        "recent": recent,
        "sparklab": {"done": sum(m["done"] for m in lab["modules"]), "total": sum(m["total"] for m in lab["modules"])},
        "datacamp": {"done": sum(1 for v in dc.values() if v == "done"),
                     "doing": sum(1 for v in dc.values() if v == "doing"),
                     "total": sum(len(a["courses"]) for a in cat.datacamp)},
        "mocks": store.mock_runs()[:10],
    }


# ------------------------------------------------------------------ datacamp, simulados, settings
@app.get("/api/datacamp")
def datacamp():
    return {"areas": catalog().datacamp, "status": store.datacamp_status()}


@app.put("/api/datacamp/{course_id}")
def datacamp_set(course_id: str, body: dict = Body(...)):
    store.set_datacamp(course_id, body.get("status", "todo"))
    return {"ok": True}


@app.get("/api/mocks")
def mocks():
    return {"mocks": catalog().mocks, "runs": store.mock_runs()}


@app.post("/api/mocks/{mock_id}/start")
def mock_start(mock_id: str):
    m = next((m for m in catalog().mocks if m["id"] == mock_id), None)
    if not m:
        raise HTTPException(404, "simulado nao encontrado")
    run_id = store.start_mock(mock_id)
    return {"run": store.mock_run(run_id), "mock": m}


@app.post("/api/mocks/run/{run_id}/finish")
def mock_finish(run_id: int):
    r = store.mock_run(run_id)
    if not r:
        raise HTTPException(404, "execucao nao encontrada")
    m = next((m for m in catalog().mocks if m["id"] == r["mock_id"]), None)
    items = m["items"] if m else []
    passed = store.passed_since(items, r["started_at"]) if items else {}
    from datetime import datetime
    elapsed = int((datetime.now() - datetime.fromisoformat(r["started_at"])).total_seconds())
    result = {"items": passed, "score": sum(passed.values()), "total": len(items), "elapsed_s": elapsed,
              "limit_s": (m or {}).get("minutes", 0) * 60}
    store.finish_mock(run_id, result)
    return store.mock_run(run_id)


# ------------------------------------------------------------------ estudo: guias e biblioteca
def _lib_public(it: dict) -> dict:
    return {k: it.get(k) for k in ("id", "title", "author", "kind", "url", "free", "level", "tracks", "topics", "why")}


@app.get("/api/guides")
def guides_index():
    cat, reads = catalog(), store.guide_reads()
    tracks = []
    for t in content.GUIDE_TRACKS:
        gs = sorted((g for g in cat.guides.values() if g["track"] == t), key=lambda g: g["order"])
        if not gs:
            continue
        tracks.append({"id": t, "title": content.GUIDE_TRACK_TITLES[t], "guides": [
            {"id": g["id"], "title": g["title"], "summary": g["summary"], "minutes": g.get("minutes"),
             "examples": len(g["examples"]), "exercises": len(g["exercises"]), "read": g["id"] in reads,
             "tags": g.get("tags", [])} for g in gs]})
    return {"tracks": tracks, "read": len(reads), "total": len(cat.guides), "library": len(cat.library)}


@app.get("/api/guide/{gid}")
def guide(gid: str, lang: str = "en"):
    cat = catalog()
    g = cat.guides.get(gid)
    if not g:
        raise HTTPException(404, "guia nao encontrado")
    st, reads = store.status(), store.guide_reads()
    same = sorted((x for x in cat.guides.values() if x["track"] == g["track"]), key=lambda x: x["order"])
    ids = [x["id"] for x in same]
    i = ids.index(gid)
    return {
        "id": gid, "track": g["track"], "track_title": content.GUIDE_TRACK_TITLES.get(g["track"], g["track"]),
        "title": g["title"], "summary": g["summary"], "minutes": g.get("minutes"),
        "body_html": render(g["body"]),
        "examples": [{"title": e["title"], "engine": e["engine"], "code": e["code"], "note": e.get("note")}
                     for e in g["examples"]],
        "takeaways": [render(t) for t in g["takeaways"]], "pitfalls": [render(p) for p in g["pitfalls"]],
        "exercises": [index_entry(cat.exercises[e], st, lang) for e in g["exercises"] if e in cat.exercises],
        "references": [{**_lib_public(cat.library[r["ref"]]), "where": r.get("where")}
                       for r in g.get("references", []) if r.get("ref") in cat.library],
        "library": [_lib_public(it) for it in content.library_for(cat, g["track"], g.get("tags", []), 8)
                    if it["id"] not in {r.get("ref") for r in g.get("references", [])}][:4],
        "tags": g.get("tags", []), "read": gid in reads, "read_info": reads.get(gid),
        "prev": ids[i - 1] if i > 0 else None, "next": ids[i + 1] if i + 1 < len(ids) else None,
    }


@app.post("/api/guide/{gid}/read")
def guide_read(gid: str):
    if gid not in catalog().guides:
        raise HTTPException(404, "guia nao encontrado")
    store.mark_guide_read(gid)
    return {"ok": True, "read": store.guide_reads().get(gid)}


@app.get("/api/library")
def library(track: str | None = None, kind: str | None = None):
    items = [it for it in catalog().library.values()
             if (not track or track in (it.get("tracks") or [])) and (not kind or it.get("kind") == kind)]
    items.sort(key=lambda it: (0 if it.get("level") == "essential" else 1, it.get("kind", ""), it["title"].lower()))
    return {"items": [_lib_public(it) for it in items], "tracks": content.GUIDE_TRACK_TITLES,
            "kinds": sorted(content.LIBRARY_KINDS), "total": len(catalog().library)}


@app.put("/api/settings")
def settings(body: dict = Body(...)):
    if "start_date" in body:
        try:
            date.fromisoformat(body["start_date"])
        except (TypeError, ValueError):
            raise HTTPException(400, "start_date deve estar no formato AAAA-MM-DD") from None
        store.set_setting("start_date", body["start_date"])
        store._write("DELETE FROM plans WHERE day = ?", (store.today(),))
    if "auto_spark" in body:
        store.set_setting("auto_spark", "1" if body["auto_spark"] else "0")
    return {"ok": True}


# aquece o cache de referencias SQL em segundo plano (primeira verificacao fica instantanea)
def _warm_sql() -> None:
    for ex in list(STATE.get("catalog").exercises.values()) if STATE.get("catalog") else []:
        if ex["engine"] == "sql":
            try:
                sql_runner.check(ex["solution"], ex["solution"], ex.get("setup"), ex.get("check"), cache_key=ex["id"])
            except Exception:  # noqa: BLE001
                pass

