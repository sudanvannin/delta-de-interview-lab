"""Rotas de simulados cronometrados e do acompanhamento dos cursos do DataCamp."""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Body, HTTPException

from studio import store
from studio.api.deps import catalog

router = APIRouter(prefix="/api")


def _mock(mock_id: str) -> dict | None:
    """Simulado do catalogo pelo id, ou ``None``."""
    return next((m for m in catalog().mocks if m["id"] == mock_id), None)


@router.get("/mocks")
def mocks():
    """Simulados disponiveis e historico de execucoes."""
    return {"mocks": catalog().mocks, "runs": store.mock_runs()}


@router.post("/mocks/{mock_id}/start")
def mock_start(mock_id: str):
    """Inicia um simulado (o relogio comeca agora)."""
    m = _mock(mock_id)
    if not m:
        raise HTTPException(404, "simulado nao encontrado")
    run_id = store.start_mock(mock_id)
    return {"run": store.mock_run(run_id), "mock": m}


@router.post("/mocks/run/{run_id}/finish")
def mock_finish(run_id: int):
    """Encerra o simulado: placar pelos exercicios aprovados desde o inicio e tempo gasto."""
    r = store.mock_run(run_id)
    if not r:
        raise HTTPException(404, "execucao nao encontrada")
    m = _mock(r["mock_id"]) or {}
    items = m.get("items") or []
    passed = store.passed_since(items, r["started_at"]) if items else {}
    elapsed = int((datetime.now() - datetime.fromisoformat(r["started_at"])).total_seconds())
    store.finish_mock(run_id, {"items": passed, "score": sum(passed.values()), "total": len(items),
                               "elapsed_s": elapsed, "limit_s": m.get("minutes", 0) * 60})
    return store.mock_run(run_id)


@router.get("/datacamp")
def datacamp():
    """Areas e cursos do DataCamp com o estado de cada um."""
    return {"areas": catalog().datacamp, "status": store.datacamp_status()}


@router.put("/datacamp/{course_id}")
def datacamp_set(course_id: str, body: dict = Body(...)):
    """Altera o estado de um curso (``todo``, ``doing``, ``done`` ou ``skip``)."""
    store.set_datacamp(course_id, body.get("status", "todo"))
    return {"ok": True}
