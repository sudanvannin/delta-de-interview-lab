"""Estado compartilhado e utilidades dos routers da API.

O catalogo de conteudo e o schema das tabelas sao carregados uma vez no ``lifespan`` do app
(:mod:`studio.server`) e guardados em :data:`STATE`; os routers leem por :func:`catalog` e :func:`schema`.
"""
from __future__ import annotations

import re
import socket
from functools import lru_cache

import markdown as md
from fastapi import HTTPException

from studio import content

#: Estado do processo: ``catalog`` (:class:`studio.content.Catalog`) e ``schema`` (tabelas mockadas).
STATE: dict = {}
JUPYTER = "http://localhost:8888/lab/tree/"
LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s")
LIBRARY_FIELDS = ("id", "title", "author", "kind", "url", "free", "level", "tracks", "topics", "why")


def catalog() -> content.Catalog:
    """Catalogo carregado no inicio do app (ou no ultimo ``/api/reload``).

    :returns: o catalogo.
    """
    return STATE["catalog"]


def schema() -> dict:
    """Schema das tabelas mockadas, calculado no inicio do app.

    :returns: por tabela, dominio, descricao, linhas e colunas.
    """
    return STATE["schema"]


# ------------------------------------------------------------------ markdown
def _fix_lists(text: str) -> str:
    """Insere a linha em branco que o Python-Markdown exige antes de uma lista (o conteudo nem sempre tem).

    :param text: markdown.
    :returns: markdown com listas separadas do paragrafo anterior; blocos de codigo ficam intactos.
    """
    out, fence, prev = [], False, ""
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fence = not fence
        if not fence and LIST_ITEM.match(line) and prev.strip() and not LIST_ITEM.match(prev) \
                and not prev.startswith((" ", "\t")):
            out.append("")
        out.append(line)
        prev = line
    return "\n".join(out)


@lru_cache(maxsize=2048)
def render(text: str | None) -> str:
    """Converte markdown do conteudo em HTML (com cache; limpo em ``/api/reload``).

    :param text: markdown, ou ``None``.
    :returns: HTML; vazio quando nao ha texto.
    """
    if not text:
        return ""
    return md.markdown(_fix_lists(text), extensions=["fenced_code", "tables", "sane_lists"])


# ------------------------------------------------------------------ exercicios
def ex_or_404(eid: str) -> dict:
    """Exercicio pelo id.

    :param eid: id do exercicio.
    :returns: o exercicio.
    :raises HTTPException: 404 se nao existe.
    """
    ex = catalog().exercises.get(eid)
    if not ex:
        raise HTTPException(404, f"Exercicio {eid} nao encontrado")
    return ex


def ex_state(s: dict | None) -> str:
    """Estado de um exercicio para a interface.

    :param s: estado do exercicio em :func:`studio.store.status`.
    :returns: ``done`` (aprovado), ``tried`` (tentou ou escreveu) ou ``new``.
    """
    if not s:
        return "new"
    if s.get("passed"):
        return "done"
    return "tried" if s.get("attempts") or s.get("written") else "new"


def tr(ex: dict, field: str, lang: str | None):
    """Campo traduzido do exercicio (ver :meth:`studio.content.Catalog.tr`)."""
    return catalog().tr(ex, field, lang)


def index_entry(ex: dict, st: dict, lang: str | None = None) -> dict:
    """Resumo de um exercicio para listas (trilhas, guias).

    :param ex: exercicio.
    :param st: estado de todos os exercicios.
    :param lang: idioma do titulo.
    :returns: campos de indice, titulo traduzido, estado e tentativas.
    """
    s = st.get(ex["id"])
    return {k: ex.get(k) for k in ("id", "track", "level", "companies", "tags", "minutes", "engine")} | {
        "title": tr(ex, "title", lang), "state": ex_state(s), "attempts": (s or {}).get("attempts", 0)}


def lib_public(item: dict) -> dict:
    """Campos publicos de um item da biblioteca.

    :param item: item de ``library.yaml``.
    :returns: dicionario so com :data:`LIBRARY_FIELDS`.
    """
    return {k: item.get(k) for k in LIBRARY_FIELDS}


def port_open(port: int) -> bool:
    """Se ha algo escutando numa porta local (usado para detectar o JupyterLab).

    :param port: porta TCP.
    :returns: ``True`` se a conexao foi aceita.
    """
    with socket.socket() as s:
        s.settimeout(0.15)
        return s.connect_ex(("127.0.0.1", port)) == 0
