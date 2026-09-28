"""Rotas do plano do dia, do progresso e do Spark Lab (trilha de notebooks)."""
from __future__ import annotations

from datetime import date, timedelta

import yaml
from fastapi import APIRouter, Body

from sparklab import progress as lab_progress
from studio import content, engines, insights, plan_items, planner, spaced, store
from studio.api.deps import JUPYTER, catalog, port_open, tr
from studio.paths import ROOT

router = APIRouter(prefix="/api")
HEATMAP_WEEKS = 26


def sparklab_state() -> dict:
    """Modulos do Spark Lab com o progresso dos notebooks e o proximo modulo pendente.

    :returns: ``modules``, ``next``, ``jupyter`` (se o JupyterLab esta no ar) e ``active_days``.
    """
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
    return {"modules": out, "next": nxt, "jupyter": port_open(8888), "active_days": lab_progress.active_days()}


@router.get("/sparklab")
def sparklab():
    """Estado da trilha de notebooks."""
    return sparklab_state()


@router.get("/today")
def today(lang: str = "en"):
    """Plano do dia com o estado de cada item, calculado pela estrategia do tipo (:mod:`studio.plan_items`)."""
    store.backup()  # servidor aberto por dias seguidos tambem ganha a copia diaria
    cat, st = catalog(), store.status()
    lab = sparklab_state()
    plan = planner.today_plan(cat, st, lab["next"])
    planner.ensure_guide(cat, plan)
    activity = plan_items.DayActivity.collect(plan["day"], st, lab["active_days"])
    plan_items.enrich(plan["items"], activity, cat, lang)
    plan["done"] = sum(it["done"] for it in plan["items"])
    plan["total"] = len(plan["items"])
    plan["minutes"] = sum(it.get("minutes", 0) for it in plan["items"])
    plan["phases"] = planner.PHASES
    return plan


@router.post("/today/check")
def today_check(body: dict = Body(...)):
    """Marca ou desmarca um item do plano a mao."""
    store.toggle_check(store.today(), body["key"], bool(body.get("value", True)))
    return {"ok": True}


@router.post("/today/regenerate")
def today_regenerate(lang: str = "en"):
    """Descarta o plano de hoje e gera outro."""
    store.reset_plan(store.today())
    return today(lang)


def _track_progress(cat, st: dict) -> list[dict]:
    """Progresso por trilha e nivel.

    :param cat: catalogo.
    :param st: estado por exercicio.
    :returns: por trilha, total, feitos e a quebra por nivel.
    """
    out = []
    for t in content.TRACKS:
        by_level = {lvl: {"done": 0, "total": 0} for lvl in content.LEVELS}
        for e in cat.by_track(t["id"]):
            by_level[e["level"]]["total"] += 1
            by_level[e["level"]]["done"] += int(bool(st.get(e["id"], {}).get("passed")))
        out.append({"id": t["id"], "title": t["title"], "total": sum(v["total"] for v in by_level.values()),
                    "done": sum(v["done"] for v in by_level.values()), "levels": by_level})
    return out


def _heatmap(act: dict[str, int]) -> list[dict]:
    """Atividade diaria das ultimas :data:`HEATMAP_WEEKS` semanas.

    :param act: atividade por dia ISO.
    :returns: lista de ``{day, n}`` do mais antigo ao mais recente.
    """
    days = 7 * HEATMAP_WEEKS
    start = date.today() - timedelta(days=days - 1)
    return [{"day": d, "n": act.get(d, 0)} for d in ((start + timedelta(days=i)).isoformat() for i in range(days))]


@router.get("/progress")
def progress_view(lang: str = "en"):
    """Painel de progresso: trilhas, heatmap, sequencia, quiz, tentativas, Spark Lab, DataCamp e simulados."""
    cat, st = catalog(), store.status()
    lab = sparklab_state()
    act = store.activity(extra_days=lab["active_days"])
    history = store.pass_history()
    runnable = {eid for eid, ex in cat.exercises.items() if engines.get(ex["engine"]).executes_code}
    titles = {e["id"]: tr(e, "title", lang) for e in cat.exercises.values()}
    dc = store.datacamp_status()
    return {
        "tracks": _track_progress(cat, st),
        "heatmap": _heatmap(act),
        "streak": store.streak({d for d, n in act.items() if n}),
        "active_days": sum(1 for n in act.values() if n),
        "quiz": store.quiz_stats(),
        "decks": [{"id": d["id"], "title": d["title"], "count": len(d.get("questions") or [])} for d in cat.theory],
        "recent": [{**a, "title": titles.get(a["exercise_id"], a["exercise_id"])} for a in store.recent_attempts(25)],
        "sparklab": {"done": sum(m["done"] for m in lab["modules"]), "total": sum(m["total"] for m in lab["modules"])},
        "datacamp": {"done": sum(1 for v in dc.values() if v == "done"),
                     "doing": sum(1 for v in dc.values() if v == "doing"),
                     "total": sum(len(a["courses"]) for a in cat.datacamp)},
        "mocks": store.mock_runs()[:10],
        "weak_topics": insights.weak_topics(cat, history),
        "reviews_due": len(spaced.schedule(history, date.today(), runnable)),
    }
