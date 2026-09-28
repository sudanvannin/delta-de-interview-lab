"""Rota da aba Codex: estado do CLI, plano, limites de uso, modelos e o revisor usado no feedback de entrevistador."""
from __future__ import annotations

from fastapi import APIRouter, Body, HTTPException

from studio import codex_status, reviewers, store
from studio.api.deps import catalog, tr

router = APIRouter(prefix="/api/codex")


def _reviewer_settings() -> dict:
    """Modelo e esforco configurados para o feedback de entrevistador."""
    return {"model": store.get_setting("review_model", reviewers.DEFAULT_MODEL),
            "effort": store.get_setting("review_effort", reviewers.DEFAULT_EFFORT)}


@router.get("")
def codex(lang: str = "en", refresh: bool = False):
    """Estado do Codex desta maquina (sem gastar cota) e o uso dele pelo app."""
    info = codex_status.status(use_cache=not refresh)
    exercises = catalog().exercises
    history = [{**h, "title": tr(exercises[h["exercise_id"]], "title", lang) if h["exercise_id"] in exercises
                else h["exercise_id"]} for h in store.review_history(15)]
    return {**info, "reviewer": _reviewer_settings(), "usage": {"reviews": store.review_count(), "recent": history}}


@router.put("/settings")
def codex_settings(body: dict = Body(...)):
    """Escolhe o modelo e o esforco do feedback de entrevistador (validados contra os modelos da conta)."""
    model, effort = body.get("model"), body.get("effort")
    available = {m["slug"]: m for m in codex_status.status()["models"]}
    if available and model not in available:
        raise HTTPException(400, f"modelo indisponivel nesta conta: {model}")
    efforts = available.get(model, {}).get("efforts") or ["low", "medium", "high"]
    if effort not in efforts:
        raise HTTPException(400, f"esforco {effort} nao existe para {model}; use {', '.join(efforts)}")
    store.set_setting("review_model", model)
    store.set_setting("review_effort", effort)
    return _reviewer_settings()
