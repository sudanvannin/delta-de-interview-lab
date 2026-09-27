"""Registro das estrategias de execucao, indexadas pelo nome usado no campo ``engine`` do conteudo."""
from __future__ import annotations

from collections.abc import Iterator

from studio.engines.base import EngineError, ExecutionEngine

_ENGINES: dict[str, ExecutionEngine] = {}


def register(engine: ExecutionEngine) -> ExecutionEngine:
    """Registra (ou substitui) a estrategia de um motor.

    :param engine: instancia de uma subclasse de :class:`~studio.engines.base.ExecutionEngine`.
    :returns: a propria instancia, para uso encadeado.
    """
    _ENGINES[engine.name] = engine
    return engine


def get(name: str | None) -> ExecutionEngine:
    """Estrategia do motor ``name``.

    :param name: valor do campo ``engine`` (``sql``, ``python``, ``spark`` ou ``text``).
    :returns: a estrategia registrada.
    :raises EngineError: se o motor nao existe.
    """
    try:
        return _ENGINES[name or ""]
    except KeyError:
        raise EngineError(f"engine desconhecido: {name}") from None


def names() -> set[str]:
    """Nomes dos motores registrados.

    :returns: conjunto de nomes, usado para validar o conteudo.
    """
    return set(_ENGINES)


def runnable_names() -> set[str]:
    """Nomes dos motores que executam codigo (os unicos aceitos em exemplos de guias).

    :returns: conjunto de nomes.
    """
    return {name for name, engine in _ENGINES.items() if engine.executes_code}


def all_engines() -> Iterator[ExecutionEngine]:
    """Itera sobre as estrategias registradas, na ordem de registro.

    :returns: iterador de estrategias.
    """
    return iter(list(_ENGINES.values()))
