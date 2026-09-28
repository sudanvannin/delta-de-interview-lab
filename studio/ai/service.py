"""Servico de IA: junta tarefa, provedor e configuracao e roda o pedido em segundo plano.

O prompt e montado na hora do pedido (erros de contexto voltam imediatamente como HTTP 400); a chamada ao modelo leva
de segundos a alguns minutos e roda numa thread, com no maximo :data:`MAX_CONCURRENT` ao mesmo tempo. Cada pedido fica
em memoria para a interface acompanhar e e gravado no historico (``ai_requests``) ao terminar.
"""
from __future__ import annotations

import threading
import time
import uuid
from collections import OrderedDict

from studio import store
from studio.ai import providers, settings, tasks
from studio.ai.providers import AIError

MAX_CONCURRENT = 2
KEEP_JOBS = 200
_slots = threading.BoundedSemaphore(MAX_CONCURRENT)
_jobs: OrderedDict[str, dict] = OrderedDict()
_lock = threading.Lock()


def _set(job_id: str, **fields) -> None:
    """Atualiza um pedido em memoria."""
    with _lock:
        _jobs[job_id].update(fields)


def job(job_id: str) -> dict | None:
    """Estado de um pedido.

    :param job_id: id devolvido por :func:`ask`.
    :returns: ``status`` (``queued``, ``running``, ``done`` ou ``error``), ``response``, ``error``, ``provider``,
        ``model``, ``ms`` e ``elapsed``; ou ``None`` se o id nao existe.
    """
    with _lock:
        found = _jobs.get(job_id)
        return None if found is None else {**found, "elapsed": round(time.time() - found["started"], 1)}


def ask(task_name: str, ctx: tasks.TaskContext, provider_name: str | None = None) -> dict:
    """Dispara um pedido a IA.

    :param task_name: tarefa (:data:`studio.ai.tasks.TASKS`).
    :param ctx: contexto da tarefa.
    :param provider_name: ``claude`` ou ``codex``; por padrao, o configurado.
    :returns: o pedido (com ``id`` para acompanhar).
    :raises AIError: se a tarefa, o contexto ou o provedor nao servirem.
    """
    task = tasks.get(task_name)
    prompt = task.build(ctx)
    name = provider_name or settings.default_provider()
    provider = providers.get(name)
    ok, why = provider.available()
    if not ok:
        raise AIError(why)
    model, effort = settings.model_for(name)
    job_id = uuid.uuid4().hex[:12]
    record = {"id": job_id, "task": task.name, "title": task.title, "context_key": task.context_key(ctx),
              "provider": name, "provider_label": provider.label, "model": model, "effort": effort,
              "question": ctx.payload.get("question"), "status": "queued", "response": None, "error": None,
              "ms": None, "started": time.time()}
    with _lock:
        _jobs[job_id] = record
        while len(_jobs) > KEEP_JOBS:
            _jobs.popitem(last=False)

    def run() -> None:
        with _slots:
            _set(job_id, status="running")
            try:
                result = provider.complete(prompt, system=task.system, model=model, effort=effort)
                _set(job_id, status="done", response=result.text, ms=result.ms, cost_usd=result.cost_usd)
            except AIError as e:
                _set(job_id, status="error", error=str(e))
            except Exception as e:  # noqa: BLE001  (qualquer falha vira mensagem, nunca derruba o app)
                _set(job_id, status="error", error=f"{type(e).__name__}: {e}")
        final = job(job_id) or {}
        store.save_ai_request({k: final.get(k) for k in ("id", "task", "context_key", "provider", "model", "question",
                                                         "response", "status", "error", "ms")})

    threading.Thread(target=run, daemon=True, name=f"ai-{job_id}").start()
    return job(job_id)
