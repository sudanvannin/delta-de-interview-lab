"""Rotas de apoio de IA: provedores (Claude e Codex), configuracao, pedidos em segundo plano e historico."""
from __future__ import annotations

from fastapi import APIRouter, Body, HTTPException

from studio import store
from studio.ai import providers, service, settings, tasks
from studio.ai.providers import AIError
from studio.api.deps import catalog, render, schema

router = APIRouter(prefix="/api/ai")


def _provider_info(name: str, provider: providers.AIProvider) -> dict:
    """Estado de um provedor para a interface."""
    ok, why = provider.available()
    model, effort = settings.model_for(name)
    return {"name": name, "label": provider.label, "available": ok, "reason": None if ok else why,
            "models": provider.models() if ok else [], "model": model, "effort": effort,
            "tool_free": getattr(provider, "tool_free", False)}


@router.get("")
def ai_status():
    """Provedores disponiveis, provedor padrao, tarefas por tela, uso e historico recente."""
    return {"providers": [_provider_info(n, p) for n, p in providers.PROVIDERS.items()],
            "provider": settings.default_provider(),
            "tasks": [t.describe() for t in tasks.TASKS.values()],
            "usage": store.ai_usage(), "history": store.ai_history(limit=15)}


@router.put("/settings")
def ai_settings(body: dict = Body(...)):
    """Provedor padrao e modelo/esforco de cada provedor."""
    try:
        return settings.update(body)
    except ValueError as e:
        raise HTTPException(400, str(e)) from None


@router.post("/ask")
def ai_ask(body: dict = Body(...)):
    """Dispara um pedido a IA: ``task``, ``provider`` opcional e o contexto da tela (ids, codigo, pergunta)."""
    payload = {k: v for k, v in body.items() if k not in ("task", "provider")}
    ctx = tasks.TaskContext(catalog(), schema(), payload)
    try:
        return service.ask(body.get("task", ""), ctx, body.get("provider"))
    except AIError as e:
        raise HTTPException(400, str(e)) from None


@router.get("/jobs/{job_id}")
def ai_job(job_id: str):
    """Estado de um pedido (a interface consulta ate ficar ``done`` ou ``error``)."""
    found = service.job(job_id)
    if not found:
        raise HTTPException(404, "pedido nao encontrado (o servidor pode ter reiniciado)")
    # resposta ja em HTML: a versao mobile nao depende de biblioteca de markdown vinda de CDN
    return {**found, "response_html": render(found["response"]) if found.get("response") else None}


@router.get("/history")
def ai_history(context_key: str | None = None, limit: int = 20):
    """Pedidos anteriores, de um contexto (ex.: ``exercise_id:sql.dau``) ou de todos."""
    return {"items": store.ai_history(context_key, min(limit, 100))}
