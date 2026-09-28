"""Rota da aba AWS: roteiro por modulo com guias, exercicios, progresso, dominios do exame e recursos oficiais."""
from __future__ import annotations

from fastapi import APIRouter

from studio import store
from studio.api.deps import catalog, index_entry, lib_public

router = APIRouter(prefix="/api")


def _module(m: dict, cat, st: dict, reads: dict, lang: str) -> dict:
    """Um modulo do roteiro com guias, exercicios e progresso resolvidos.

    :param m: modulo de ``aws_roadmap.yaml``.
    :param cat: catalogo.
    :param st: estado dos exercicios.
    :param reads: guias lidos.
    :param lang: idioma dos titulos.
    :returns: modulo pronto para a tela.
    """
    guides = [{"id": g, "title": cat.guides[g]["title"], "summary": cat.guides[g]["summary"],
               "minutes": cat.guides[g].get("minutes"), "read": g in reads}
              for g in m.get("guides") or [] if g in cat.guides]
    exercises = [index_entry(cat.exercises[e], st, lang) for e in m.get("exercises") or [] if e in cat.exercises]
    done = sum(g["read"] for g in guides) + sum(e["state"] == "done" for e in exercises)
    return {**{k: m.get(k) for k in ("id", "title", "domain", "summary", "services", "interview")},
            "guides": guides, "exercises": exercises, "done": done, "total": len(guides) + len(exercises)}


@router.get("/aws")
def aws_hub(lang: str = "en"):
    """Tudo da aba AWS: roteiro, equivalentes open source, dominios do exame, quiz e biblioteca oficial."""
    cat = catalog()
    roadmap = cat.aws or {}
    st, reads = store.status(), store.guide_reads()
    modules = [_module(m, cat, st, reads, lang) for m in roadmap.get("modules") or []]
    exam = roadmap.get("exam") or {}
    domains = [{**d, "modules": [m["id"] for m in modules if m["domain"] == d["id"]],
                "done": sum(m["done"] for m in modules if m["domain"] == d["id"]),
                "total": sum(m["total"] for m in modules if m["domain"] == d["id"])} for d in exam.get("domains") or []]
    deck = next((d for d in cat.theory if d["id"] == "aws"), None)
    quiz = store.quiz_stats()["decks"].get("aws", {})
    library = sorted((it for it in cat.library.values() if "aws" in (it.get("tracks") or [])),
                     key=lambda it: (0 if it.get("level") == "essential" else 1, it["title"].lower()))
    source = cat.library.get(exam.get("source") or "")
    return {
        "title": roadmap.get("title"), "summary": roadmap.get("summary"), "analogs": roadmap.get("analogs") or [],
        "modules": modules,
        "exam": {"name": exam.get("name"), "domains": domains, "source": lib_public(source) if source else None},
        "quiz": {"deck": "aws", "count": len((deck or {}).get("questions") or []), "answered": quiz.get("answered", 0),
                 "correct": quiz.get("correct", 0)},
        "library": [lib_public(it) for it in library],
        "done": sum(m["done"] for m in modules), "total": sum(m["total"] for m in modules),
    }
