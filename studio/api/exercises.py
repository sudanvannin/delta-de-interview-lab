"""Rotas de exercicios: enunciado, solucao, rascunho, execucao, correcao e respostas escritas.

Execucao e correcao nao conhecem os motores: pedem a estrategia a :mod:`studio.engines`.
"""
from __future__ import annotations

from fastapi import APIRouter, Body, HTTPException

from studio import content, engines, reviewers, store
from studio.api.deps import catalog, ex_or_404, ex_state, lib_public, render, schema, tr

router = APIRouter(prefix="/api")


def _study_block(ex: dict) -> dict:
    """Guias e leituras ligados ao exercicio (aba Estudo).

    :param ex: exercicio.
    :returns: ``guides`` (com estado de leitura) e ``library`` (ate 4 itens).
    """
    cat, reads = catalog(), store.guide_reads()
    guides = cat.guides_for_exercise(ex["id"])
    tags = [t for g in guides for t in g.get("tags") or []] + list(ex.get("tags") or [])
    track = ex["track"] if ex["track"] in content.GUIDE_TRACKS else "etl"
    return {
        "guides": [{"id": g["id"], "title": g["title"], "summary": g["summary"], "minutes": g.get("minutes"),
                    "read": g["id"] in reads} for g in guides],
        "library": [lib_public(it) for it in content.library_for(cat, track, tags, 4)],
    }


@router.get("/exercise/{eid}")
def exercise(eid: str, lang: str = "en"):
    """Exercicio completo para a tela de resolucao, com rascunho, estado, estudo e vizinhos na trilha."""
    ex = ex_or_404(eid)
    engine = engines.get(ex["engine"])
    st = store.status().get(eid) or {}
    tables = schema()
    cfg = ex.get("check") or {}
    out = {k: ex.get(k) for k in ("id", "track", "level", "companies", "tags", "minutes", "engine",
                                  "starter", "template")}
    out.update(
        title=tr(ex, "title", lang),
        rubric=tr(ex, "rubric", lang),
        prompt_html=render(tr(ex, "prompt", lang)),
        lang=lang,
        translated=lang == "pt" and eid in catalog().pt_exercises,
        hints=[render(h) for h in ex.get("hints") or []],
        tables=[{"name": t, **tables[t]} for t in ex.get("tables") or [] if t in tables],
        draft=store.get_draft(eid),
        state=ex_state(st),
        attempts=st.get("attempts", 0),
        solution_seen=bool(st.get("solution_seen")),
        has_setup=bool(ex.get("setup")),
        setup=ex.get("setup") if engine.shows_setup else None,
        writeup=None if engine.executes_code else store.get_writeup(eid),
        check_mode=cfg.get("mode", "result"),
        ordered=bool(cfg.get("ordered")),
        study=_study_block(ex),
    )
    ids = [e["id"] for e in catalog().by_track(ex["track"])]
    i = ids.index(eid)
    out["prev"] = ids[i - 1] if i > 0 else None
    out["next"] = ids[i + 1] if i + 1 < len(ids) else None
    return out


@router.get("/exercise/{eid}/solution")
def solution(eid: str, lang: str = "en"):
    """Solucao e explicacao (marca a solucao como vista); para texto, a resposta modelo renderizada."""
    ex = ex_or_404(eid)
    store.mark_solution_seen(eid)
    engine = engines.get(ex["engine"])
    return {"solution": ex.get("solution") or ex.get("reference"), "explain_html": render(ex.get("explain")),
            "reference_html": None if engine.executes_code else render(tr(ex, "reference", lang))}


@router.put("/exercise/{eid}/draft")
def save_draft(eid: str, body: dict = Body(...)):
    """Salva o rascunho do editor."""
    ex_or_404(eid)
    store.save_draft(eid, body.get("code", ""))
    return {"ok": True}


@router.delete("/exercise/{eid}/draft")
def reset_draft(eid: str):
    """Apaga o rascunho (volta ao codigo inicial)."""
    store.delete_draft(eid)
    return {"ok": True}


@router.post("/run")
def run(body: dict = Body(...)):
    """Executa codigo: no contexto de um exercicio (``id``) ou livre no Playground (``engine``)."""
    ex = catalog().exercises.get(body.get("id") or "")
    engine = engines.get(ex["engine"] if ex else body.get("engine", "sql"))
    return engine.run(body.get("code", ""), ex)


@router.post("/check")
def check(body: dict = Body(...)):
    """Corrige o codigo do aluno com a estrategia do motor do exercicio e registra a tentativa."""
    ex = ex_or_404(body.get("id", ""))
    code = body.get("code", "")
    store.save_draft(ex["id"], code)
    res = engines.get(ex["engine"]).check(code, ex)
    passed = bool(res.get("passed"))
    store.record_attempt(ex["id"], ex["track"], passed, res.get("ms"), res.get("reason", ""))
    if passed:
        st = store.status().get(ex["id"], {})
        res["first_time"] = st.get("attempts", 0) >= 1 and st.get("first_pass", "")[:16] == store.now()[:16]
    return res


@router.get("/writeup/{eid}")
def get_writeup(eid: str):
    """Resposta escrita salva (system design, comportamental)."""
    ex_or_404(eid)
    return store.get_writeup(eid) or {}


def _reviewer() -> reviewers.WriteupReviewer:
    """Revisor configurado (Codex por padrao)."""
    return reviewers.default_reviewer(store.get_setting)


@router.get("/writeup/{eid}/review")
def get_review(eid: str):
    """Feedback de entrevistador mais recente, estado da avaliacao em andamento e se o revisor esta disponivel."""
    ex_or_404(eid)
    job = reviewers.jobs.status(eid)  # antes do banco: "done" aqui garante que o feedback ja foi gravado
    ok, label = _reviewer().available()
    last = store.latest_review(eid)
    current = (store.get_writeup(eid) or {}).get("content") or ""
    return {**job, "available": ok, "reviewer": label, "last": last,
            "stale": bool(last) and last["content_hash"] != reviewers.content_hash(current)}


@router.post("/writeup/{eid}/review")
def request_review(eid: str, body: dict = Body(default={})):
    """Pede o feedback do revisor para a resposta salva (ou a enviada em ``content``); roda em segundo plano."""
    ex = ex_or_404(eid)
    if engines.get(ex["engine"]).executes_code:
        raise HTTPException(400, "feedback de entrevistador e para exercicios de texto")
    answer = body.get("content") or (store.get_writeup(eid) or {}).get("content") or ""
    if len(answer.strip()) < 200:
        raise HTTPException(400, "escreva pelo menos alguns paragrafos antes de pedir feedback")
    reviewer = _reviewer()
    ok, why = reviewer.available()
    if not ok:
        raise HTTPException(400, why)
    label = why

    def work() -> None:
        store.save_review(eid, reviewers.content_hash(answer), label, reviewer.review(ex, answer))

    started = reviewers.jobs.start(eid, work)
    return {**reviewers.jobs.status(eid), "started": started}


@router.put("/writeup/{eid}")
def put_writeup(eid: str, body: dict = Body(...)):
    """Salva resposta escrita, rubrica marcada, nota de autoavaliacao e se esta concluida."""
    ex_or_404(eid)
    store.save_writeup(eid, body.get("content", ""), body.get("rubric") or [], body.get("self_score"),
                       bool(body.get("done")))
    return store.get_writeup(eid)
