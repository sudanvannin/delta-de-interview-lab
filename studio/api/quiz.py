"""Rotas do quiz de teoria.

O deck pedido escolhe a estrategia de selecao de perguntas (:data:`POOLS`): ``review`` so as erradas por ultimo,
``mix`` todas, qualquer outro id as do deck.
"""
from __future__ import annotations

import random
from collections.abc import Callable

from fastapi import APIRouter, Body, HTTPException

from studio import store
from studio.api.deps import catalog, render

router = APIRouter(prefix="/api/quiz")

#: ``(perguntas, ultima resposta por pergunta) -> perguntas elegiveis``.
Pool = Callable[[list[dict], dict[str, bool]], list[dict]]

POOLS: dict[str, Pool] = {
    "review": lambda qs, last: [q for q in qs if last.get(q["id"]) is False],
    "mix": lambda qs, last: list(qs),
}


def _deck_pool(deck: str) -> Pool:
    """Estrategia de selecao para um deck.

    :param deck: ``review``, ``mix`` ou id de um deck.
    :returns: funcao que filtra as perguntas elegiveis.
    """
    return POOLS.get(deck, lambda qs, last: [q for q in qs if q["deck"] == deck])


def _order(pool: list[dict], last: dict[str, bool], n: int) -> list[dict]:
    """Ordem da rodada: um quarto de erradas primeiro, depois ineditas, o resto das erradas e as acertadas.

    :param pool: perguntas elegiveis.
    :param last: ultima resposta por pergunta.
    :param n: tamanho da rodada.
    :returns: ate ``n`` perguntas sem repeticao.
    """
    rnd = random.Random()
    unseen = [q for q in pool if q["id"] not in last]
    wrong = [q for q in pool if last.get(q["id"]) is False]
    rest = [q for q in pool if last.get(q["id"]) is True]
    for group in (unseen, wrong, rest):
        rnd.shuffle(group)
    out, seen = [], set()
    for q in wrong[: max(1, n // 4)] + unseen + wrong + rest:
        if q["id"] not in seen:
            seen.add(q["id"])
            out.append(q)
        if len(out) >= n:
            break
    return out


@router.get("/{deck}")
def quiz(deck: str, n: int = 8, lang: str = "en"):
    """Rodada de ``n`` perguntas do deck, com alternativas e explicacao renderizadas."""
    cat = catalog()
    stats = store.quiz_stats()
    last = stats["last"]
    pool = _deck_pool(deck)(list(cat.questions.values()), last)
    questions = [{"id": q["id"], "deck": q["deck"], "q_html": render(cat.tr_q(q, "q", lang)),
                  "options": [render(o) for o in cat.tr_q(q, "options", lang)], "answer": q["answer"],
                  "explain_html": render(q.get("explain")), "last": last.get(q["id"])}
                 for q in _order(pool, last, n)]
    return {"questions": questions, "stats": stats}


@router.post("/answer")
def quiz_answer(body: dict = Body(...)):
    """Registra uma resposta e devolve se acertou."""
    q = catalog().questions.get(body.get("qid", ""))
    if not q:
        raise HTTPException(404, "pergunta nao encontrada")
    correct = int(body.get("choice", -1)) == q["answer"]
    recorded = store.record_answer(q["id"], q["deck"], correct, body.get("event_id"))
    return {"correct": correct, "answer": q["answer"], "duplicate": not recorded}
