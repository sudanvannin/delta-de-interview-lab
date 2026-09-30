"""Rotas da versao mobile: pagina do celular, pareamento, inicio, cartoes de revisao e exercicios de texto.

As rotas de controle (``status``, ``enable``, ``rotate``) so respondem no PC: a politica da porta do celular
(:func:`studio.mobile.lan_policy`) as bloqueia.
"""
from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Body, HTTPException, Request
from fastapi.responses import FileResponse

from studio import insights, mobile, spaced, store
from studio.api.deps import STATE, catalog, ex_state, tr
from studio.api.plan import today as today_plan
from studio.paths import STATIC

router = APIRouter()


def lan_server(app) -> mobile.LanServer:
    """Servidor da rede local (um por processo).

    :param app: app ASGI do delta.
    :returns: o :class:`studio.mobile.LanServer`.
    """
    if "lan" not in STATE:
        STATE["lan"] = mobile.LanServer(app)
    return STATE["lan"]


@router.get("/m")
@router.get("/m/")
def mobile_page():
    """Pagina da versao mobile (instalavel na tela inicial do celular)."""
    return FileResponse(STATIC / "mobile" / "index.html")


# ------------------------------------------------------------------ controle (so no PC)
def _status(request: Request) -> dict:
    lan = lan_server(request.app)
    addresses = mobile.lan_addresses()
    tok = mobile.token()
    return {"enabled": store.get_setting("mobile_enabled", "0") == "1", "running": lan.running, "error": lan.error,
            "port": mobile.LAN_PORT, "addresses": addresses,
            "urls": [f"http://{ip}:{mobile.LAN_PORT}/m#pair={tok}" for ip in addresses]}


@router.get("/api/mobile/status")
def mobile_status(request: Request):
    """Estado do acesso pelo celular, enderecos na rede e o link de pareamento (com o token) para o QR code."""
    return _status(request)


@router.post("/api/mobile/enable")
def mobile_enable(request: Request, body: dict = Body(...)):
    """Liga ou desliga o acesso pelo celular (sobe ou derruba o servidor da rede local)."""
    enabled = bool(body.get("enabled"))
    store.set_setting("mobile_enabled", "1" if enabled else "0")
    lan = lan_server(request.app)
    if enabled:
        mobile.token()
        if not lan.start():
            store.set_setting("mobile_enabled", "0")
            raise HTTPException(409, lan.error or "nao consegui abrir o acesso pela rede")
    else:
        lan.stop()
    return _status(request)


@router.post("/api/mobile/rotate")
def mobile_rotate(request: Request):
    """Troca o token: celulares pareados antes deixam de acessar ate ler o QR code novo."""
    mobile.rotate_token()
    return _status(request)


# ------------------------------------------------------------------ celular
@router.get("/api/mobile/ping")
def mobile_ping():
    """Confere o pareamento (a politica da rede ja validou o token)."""
    return {"ok": True}


def _mobile_item(it: dict, cat) -> dict:
    """Item do plano do dia com ``mobile`` (da para fazer no celular) e ``link`` (tela da versao mobile)."""
    kind, ref = it["kind"], it.get("ref")
    link, doable = None, False
    if kind in ("exercise", "review"):
        ex = cat.exercises.get(ref) or {}
        doable = ex.get("engine") == "text"
        link = f"#/text/{ref}" if doable else f"#/read/{ref}"
    elif kind == "quiz":
        link, doable = f"#/quiz/{ref}", True
    elif kind == "guide":
        link, doable = f"#/guide/{ref}", True
    elif kind == "datacamp":
        doable = True
    return {**it, "mobile": doable, "link": link}


@router.get("/api/mobile/home")
def mobile_home(lang: str = "pt"):
    """Tela inicial do celular: plano do dia (o que da para fazer aqui), sequencia, cartoes e pontos fracos."""
    cat = catalog()
    plan = today_plan(lang)
    history = store.pass_history()
    act = store.activity()
    st = store.status()
    cards = mobile.due_cards(cat, limit=0)
    tracks = []
    for t in sorted({e["track"] for e in cat.exercises.values()}):
        exs = [e for e in cat.exercises.values() if e["track"] == t]
        tracks.append({"id": t, "done": sum(1 for e in exs if st.get(e["id"], {}).get("passed")), "total": len(exs)})
    reads = store.guide_reads()
    quiz = store.quiz_stats()["decks"]
    decks = [{"id": d["id"], "title": d["title"], "count": len(d.get("questions") or []),
              "answered": quiz.get(d["id"], {}).get("answered", 0), "correct": quiz.get(d["id"], {}).get("correct", 0)}
             for d in cat.theory]
    return {
        "decks": decks,
        "day": plan["day"], "phase": {k: plan["phase"].get(k) for k in ("week", "title", "focus", "day_index")},
        "items": [_mobile_item(it, cat) for it in plan["items"]],
        "done": plan["done"], "total": plan["total"],
        "streak": store.streak({d for d, n in act.items() if n}),
        "cards": {"due": cards["due"], "new": cards["new"], "total": cards["total"]},
        "reviews_due": len(spaced.schedule(history, date.today(), set(cat.exercises))),
        "weak_topics": insights.weak_topics(cat, history, limit=4),
        "study": {"read": len(set(reads) & set(cat.guides)), "total": len(cat.guides)},
        "tracks": tracks,
    }


@router.get("/api/mobile/cards")
def mobile_cards(deck: str | None = None, limit: int = 20):
    """Cartoes para revisar agora (vencidos primeiro, depois novos)."""
    return mobile.due_cards(catalog(), limit=max(1, min(limit, 100)), deck=deck)


@router.post("/api/mobile/cards/review")
def mobile_card_review(body: dict = Body(...)):
    """Registra se o aluno lembrou do cartao e agenda a proxima revisao (Leitner)."""
    card_id = body.get("card_id") or ""
    if card_id not in {c["id"] for c in mobile.build_cards(catalog())}:
        raise HTTPException(404, "cartao nao encontrado")
    return store.review_card(card_id, bool(body.get("knew")), body.get("event_id"))


@router.get("/api/mobile/texts")
def mobile_texts(lang: str = "pt"):
    """Exercicios de texto (system design, comportamental, arquitetura AWS): o que da para treinar no celular."""
    cat, st = catalog(), store.status()
    out = []
    for ex in sorted(cat.exercises.values(), key=lambda e: (e["track"], e["order"])):
        if ex["engine"] != "text":
            continue
        out.append({"id": ex["id"], "track": ex["track"], "level": ex["level"], "minutes": ex.get("minutes"),
                    "companies": ex.get("companies", []), "title": tr(ex, "title", lang),
                    "state": ex_state(st.get(ex["id"]))})
    return {"items": out}
