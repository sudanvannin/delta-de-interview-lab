"""Plano diario. Segue o plano de 4 semanas das pesquisas (SQL/modelagem -> Spark/ETL -> system design ->
simulados/comportamental) e depois entra em modo manutencao. O plano do dia e congelado no banco na primeira
vez que e gerado, para nao mudar enquanto voce resolve."""
from __future__ import annotations

from datetime import date

from studio import store

PHASES = [
    {"week": 1, "title": "SQL + Modelagem", "focus": "Janela, CTEs, coortes e grao das tabelas. Base de tudo.",
     "extra": ["modeling", "sql"], "decks": ["sql", "modeling"], "datacamp": ["sql", "modeling"],
     "study": ["sql", "modeling", "python"]},
    {"week": 2, "title": "Spark + ETL/ELT", "focus": "PySpark, joins e planos, Delta MERGE, cargas incrementais e idempotencia.",
     "extra": ["spark", "etl"], "decks": ["spark", "pipelines", "storage"], "datacamp": ["spark", "etl"],
     "study": ["spark", "etl", "streaming"]},
    {"week": 3, "title": "System Design", "focus": "Batch x streaming, lakehouse, CDC, qualidade. Um design por dia com timer.",
     "extra": ["design", "spark|etl"], "decks": ["streaming", "storage", "pipelines"], "datacamp": ["etl", "design"],
     "study": ["design", "streaming"]},
    {"week": 4, "title": "Simulados + Comportamental", "focus": "Loops cronometrados por empresa e historias STAR ensaiadas.",
     "extra": ["mock|behavioral", "behavioral"], "decks": ["spark", "sql", "modeling", "streaming"],
     "datacamp": ["python", "sql"], "study": ["behavioral", "design"]},
]
MAINTENANCE = {"week": 5, "title": "Manutencao", "focus": "Mistura diaria para nao enferrujar ate o dia da entrevista.",
               "extra": ["spark|etl|modeling", "design|behavioral"],
               "decks": ["spark", "sql", "modeling", "storage", "streaming", "pipelines"],
               "datacamp": ["sql", "python", "spark", "etl", "modeling", "design"],
               "study": ["sql", "spark", "etl", "modeling", "streaming", "design", "python", "behavioral"]}
QUIZ_SIZE = 8


def start_date() -> date:
    s = store.get_setting("start_date")
    if not s:
        s = store.today()
        store.set_setting("start_date", s)
    return date.fromisoformat(s)


def phase_for(day: date) -> dict:
    idx = (day - start_date()).days // 7
    if idx < 0:
        idx = 0
    ph = PHASES[idx] if idx < len(PHASES) else MAINTENANCE
    return {**ph, "day_index": (day - start_date()).days + 1}


def _next(cat, track: str, status: dict, taken: set[str]) -> dict | None:
    exs = [e for e in cat.by_track(track) if e["id"] not in taken]
    for e in exs:
        if not status.get(e["id"], {}).get("passed"):
            return e
    # tudo resolvido: revisao do mais antigo
    done = sorted(exs, key=lambda e: status.get(e["id"], {}).get("first_pass") or "")
    return done[0] if done else None


def _item(e: dict, review: bool) -> dict:
    return {"key": f"ex:{e['id']}", "kind": "exercise", "ref": e["id"], "track": e["track"], "title": e["title"],
            "level": e["level"], "minutes": e.get("minutes", 15), "review": review}


def build(cat, day: date, status: dict, sparklab_next: dict | None) -> list[dict]:
    ph = phase_for(day)
    n = ph["day_index"]
    taken: set[str] = set()
    items: list[dict] = []

    def add(track: str) -> None:
        e = _next(cat, track, status, taken)
        if e:
            taken.add(e["id"])
            items.append(_item(e, bool(status.get(e["id"], {}).get("passed"))))

    add("sql")
    add("sql")
    add("python")
    for spec in ph["extra"]:
        options = spec.split("|")
        track = options[n % len(options)]
        if track == "mock":
            mocks = cat.mocks
            if mocks:
                m = mocks[(n // 2) % len(mocks)]
                items.append({"key": f"mock:{m['id']}", "kind": "mock", "ref": m["id"], "track": "mock",
                              "title": m["title"], "minutes": m["minutes"], "level": "hard"})
            continue
        add(track)
    if ph["week"] == 2 and sparklab_next:
        items.append({"key": f"lab:{sparklab_next['module']}", "kind": "sparklab", "ref": sparklab_next["module"],
                      "track": "spark", "title": f"Spark Lab: {sparklab_next['title']}", "minutes": 30,
                      "notebook": sparklab_next["notebook"]})
    decks = ph["decks"]
    deck = decks[n % len(decks)]
    items.append({"key": f"quiz:{deck}", "kind": "quiz", "ref": deck, "track": "theory",
                  "title": f"Quiz de teoria: {deck}", "minutes": 10, "size": QUIZ_SIZE})
    items.append({"key": "datacamp", "kind": "datacamp", "ref": ph["datacamp"], "track": "datacamp",
                  "title": "DataCamp: 30 min de curso", "minutes": 30})
    return items


def today_plan(cat, status: dict, sparklab_next: dict | None) -> dict:
    day = date.today()
    items = store.get_plan(day.isoformat())
    if items is None:
        items = build(cat, day, status, sparklab_next)
        store.save_plan(day.isoformat(), items)
    return {"day": day.isoformat(), "phase": phase_for(day), "items": items, "start_date": start_date().isoformat()}


def pick_guide(cat, day_phase: dict, reads: dict, failures: list[str], wrong_decks: list[str]) -> dict | None:
    """Um guia por dia: primeiro o que explica um erro recente, depois o do deck errado no quiz, depois a base da semana."""
    def unread(gs):
        return [g for g in gs if g["id"] not in reads]
    for eid in failures:
        if eid in cat.exercises:
            gs = unread(cat.guides_for_exercise(eid))
            if gs:
                return _guide_item(gs[0], f"Explica o que faltou em: {cat.exercises[eid]['title']}")
    for deck in wrong_decks:
        gs = unread([g for g in cat.guides.values() if deck in (g.get("decks") or [])])
        if gs:
            return _guide_item(gs[0], f"Revisão dos erros no quiz de {deck}")
    for track in day_phase.get("study", []):
        gs = unread(sorted((g for g in cat.guides.values() if g["track"] == track), key=lambda g: g["order"]))
        if gs:
            return _guide_item(gs[0], "Base da semana")
    return None


def _guide_item(g: dict, reason: str) -> dict:
    return {"key": f"guide:{g['id']}", "kind": "guide", "ref": g["id"], "track": g["track"],
            "title": f"Estudo: {g['title']}", "minutes": g.get("minutes", 10), "reason": reason}
