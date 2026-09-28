"""Configuracao da IA: provedor padrao e modelo/esforco de cada provedor, guardados em ``settings`` do store."""
from __future__ import annotations

from studio import store
from studio.ai import providers


def default_provider() -> str:
    """Provedor padrao: o configurado; senao o primeiro disponivel (Claude, depois Codex).

    :returns: ``claude`` ou ``codex``.
    """
    chosen = store.get_setting("ai_provider")
    if chosen in providers.PROVIDERS:
        return chosen
    return next((name for name, p in providers.PROVIDERS.items() if p.available()[0]), "claude")


def model_for(name: str) -> tuple[str, str]:
    """Modelo e esforco configurados para um provedor.

    O Codex herda as chaves antigas ``review_model``/``review_effort`` do feedback de entrevistador.

    :param name: provedor.
    :returns: ``(modelo, esforco)``.
    """
    provider = providers.get(name)
    legacy_model = store.get_setting("review_model") if name == "codex" else None
    legacy_effort = store.get_setting("review_effort") if name == "codex" else None
    model = store.get_setting(f"ai_{name}_model") or legacy_model or provider.default_model
    effort = store.get_setting(f"ai_{name}_effort") or legacy_effort or provider.default_effort
    return model, effort


def snapshot() -> dict:
    """Configuracao completa para a interface.

    :returns: ``provider`` e, por provedor, ``model`` e ``effort``.
    """
    return {"provider": default_provider(),
            **{name: dict(zip(("model", "effort"), model_for(name))) for name in providers.PROVIDERS}}


def update(body: dict) -> dict:
    """Grava a configuracao enviada pela interface, validando provedor, modelo e esforco.

    :param body: ``provider`` e/ou ``{claude|codex: {model, effort}}``.
    :returns: a configuracao resultante.
    :raises ValueError: se algum valor nao existir.
    """
    if "provider" in body:
        if body["provider"] not in providers.PROVIDERS:
            raise ValueError(f"provedor desconhecido: {body['provider']}")
        store.set_setting("ai_provider", body["provider"])
    for name, provider in providers.PROVIDERS.items():
        conf = body.get(name)
        if not isinstance(conf, dict):
            continue
        models = {m["slug"]: m for m in provider.models()}
        model, effort = conf.get("model"), conf.get("effort")
        if models and model not in models:
            raise ValueError(f"modelo indisponivel para {provider.label}: {model}")
        efforts = (models.get(model) or {}).get("efforts") or ["low", "medium", "high"]
        if effort not in efforts:
            raise ValueError(f"esforco {effort} nao existe para {model}; use {', '.join(efforts)}")
        store.set_setting(f"ai_{name}_model", model)
        store.set_setting(f"ai_{name}_effort", effort)
    return snapshot()
