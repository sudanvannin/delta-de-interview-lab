"""Rota da aba Codex: estado do CLI, plano, limites de uso, modelos e o revisor usado no feedback de entrevistador."""
from __future__ import annotations

from fastapi import APIRouter, Body, HTTPException

from studio import codex_status, store
from studio.ai import settings as ai_settings
from studio.api.deps import catalog, tr

router = APIRouter(prefix="/api/codex")


def _reviewer_settings() -> dict:
    """Modelo e esforco configurados para o Codex (aba IA)."""
    model, effort = ai_settings.model_for("codex")
    return {"model": model, "effort": effort}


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
    """Escolhe o modelo e o esforco do Codex (validados contra os modelos da conta); o mesmo da aba IA."""
    try:
        ai_settings.update({"codex": {"model": body.get("model"), "effort": body.get("effort")}})
    except ValueError as e:
        raise HTTPException(400, str(e)) from None
    return _reviewer_settings()
