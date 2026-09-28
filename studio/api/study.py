"""Rotas de estudo: guias e biblioteca curada."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from studio import content, store
from studio.api.deps import catalog, index_entry, lib_public, render

router = APIRouter(prefix="/api")


def _guide_or_404(gid: str) -> dict:
    """Guia pelo id.

    :param gid: id do guia.
    :returns: o guia.
    :raises HTTPException: 404 se nao existe.
    """
    g = catalog().guides.get(gid)
    if not g:
        raise HTTPException(404, "guia nao encontrado")
    return g


def _track_guides(track: str) -> list[dict]:
    """Guias de uma trilha, na ordem do curriculo."""
    return sorted((g for g in catalog().guides.values() if g["track"] == track), key=lambda g: g["order"])


@router.get("/guides")
def guides_index():
    """Indice dos guias por trilha, com estado de leitura."""
    cat, reads = catalog(), store.guide_reads()
    tracks = []
    for t in content.GUIDE_TRACKS:
        gs = _track_guides(t)
        if gs:
            tracks.append({"id": t, "title": content.GUIDE_TRACK_TITLES[t], "guides": [
                {"id": g["id"], "title": g["title"], "summary": g["summary"], "minutes": g.get("minutes"),
                 "examples": len(g["examples"]), "exercises": len(g["exercises"]), "read": g["id"] in reads,
                 "tags": g.get("tags", [])} for g in gs]})
    return {"tracks": tracks, "read": len(reads), "total": len(cat.guides), "library": len(cat.library)}


@router.get("/guide/{gid}")
def guide(gid: str, lang: str = "en"):
    """Guia completo: texto, exemplos executaveis, pontos-chave, pegadinhas, exercicios, referencias e leituras."""
    cat = catalog()
    g = _guide_or_404(gid)
    st, reads = store.status(), store.guide_reads()
    ids = [x["id"] for x in _track_guides(g["track"])]
    i = ids.index(gid)
    refs = [r for r in g.get("references", []) if r.get("ref") in cat.library]
    ref_ids = {r["ref"] for r in refs}
    return {
        "id": gid, "track": g["track"], "track_title": content.GUIDE_TRACK_TITLES.get(g["track"], g["track"]),
        "title": g["title"], "summary": g["summary"], "minutes": g.get("minutes"),
        "body_html": render(g["body"]),
        "examples": [{"title": e["title"], "engine": e["engine"], "code": e["code"], "note": e.get("note")}
                     for e in g["examples"]],
        "takeaways": [render(t) for t in g["takeaways"]], "pitfalls": [render(p) for p in g["pitfalls"]],
        "exercises": [index_entry(cat.exercises[e], st, lang) for e in g["exercises"] if e in cat.exercises],
        "references": [{**lib_public(cat.library[r["ref"]]), "where": r.get("where")} for r in refs],
        "library": [lib_public(it) for it in content.library_for(cat, g["track"], g.get("tags", []), 8)
                    if it["id"] not in ref_ids][:4],
        "tags": g.get("tags", []), "read": gid in reads, "read_info": reads.get(gid),
        "prev": ids[i - 1] if i > 0 else None, "next": ids[i + 1] if i + 1 < len(ids) else None,
    }


@router.post("/guide/{gid}/read")
def guide_read(gid: str):
    """Marca o guia como lido (conta no plano do dia)."""
    _guide_or_404(gid)
    store.mark_guide_read(gid)
    return {"ok": True, "read": store.guide_reads().get(gid)}


@router.get("/library")
def library(track: str | None = None, kind: str | None = None):
    """Biblioteca filtrada por trilha e tipo; essenciais primeiro."""
    items = [it for it in catalog().library.values()
             if (not track or track in (it.get("tracks") or [])) and (not kind or it.get("kind") == kind)]
    items.sort(key=lambda it: (0 if it.get("level") == "essential" else 1, it.get("kind", ""), it["title"].lower()))
    return {"items": [lib_public(it) for it in items], "tracks": content.GUIDE_TRACK_TITLES,
            "kinds": sorted(content.LIBRARY_KINDS), "total": len(catalog().library)}
