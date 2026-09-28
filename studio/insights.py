"""Leituras do historico do aluno: pontos fracos por assunto.

Cada exercicio tem ``tags`` (os mesmos termos de guias e biblioteca, em ``TAGS.txt``). Somando as tentativas por
tag da para ver onde o aluno mais erra e direcionar o estudo: a tela de Progresso mostra os assuntos mais fracos e o
plano do dia usa essas tags para escolher o guia (:class:`studio.planner.WeakTopics`).
"""
from __future__ import annotations

from collections import defaultdict

#: Minimo de tentativas numa tag para ela entrar no ranking (uma tentativa isolada nao diz nada).
MIN_ATTEMPTS = 2


def weak_topics(cat, history: dict[str, dict], limit: int = 6, min_attempts: int = MIN_ATTEMPTS) -> list[dict]:
    """Assuntos com menor taxa de acerto nas tentativas.

    :param cat: catalogo (tags dos exercicios, guias).
    :param history: historico por exercicio (:func:`studio.store.pass_history`).
    :param limit: maximo de assuntos.
    :param min_attempts: tentativas minimas para uma tag contar.
    :returns: por assunto: ``tag``, ``attempts``, ``accuracy`` (0 a 1), ``attempted``, ``solved``,
        ``exercises`` (ate 3 para praticar, nao resolvidos primeiro) e ``guide`` (um guia sobre o assunto, se houver).
    """
    stats: dict[str, dict] = defaultdict(lambda: {"attempts": 0, "passes": 0, "exercises": set(), "solved": set()})
    for eid, h in history.items():
        ex = cat.exercises.get(eid)
        if not ex or not h.get("attempts"):
            continue
        for tag in {t.lower() for t in ex.get("tags") or []}:
            s = stats[tag]
            s["attempts"] += h["attempts"]
            s["passes"] += h.get("passes", 0)
            s["exercises"].add(eid)
            if h.get("pass_days"):
                s["solved"].add(eid)
    ranked = sorted(((tag, s) for tag, s in stats.items() if s["attempts"] >= min_attempts and s["passes"] < s["attempts"]),
                    key=lambda ts: (ts[1]["passes"] / ts[1]["attempts"], -ts[1]["attempts"], ts[0]))
    out = []
    for tag, s in ranked[:limit]:
        practice = sorted(s["exercises"], key=lambda e: (e in s["solved"], e))[:3]
        guide = next((g for g in cat.guides.values() if tag in {t.lower() for t in g.get("tags") or []}), None)
        out.append({"tag": tag, "attempts": s["attempts"], "accuracy": round(s["passes"] / s["attempts"], 2),
                    "attempted": len(s["exercises"]), "solved": len(s["solved"]), "exercises": practice,
                    "guide": {"id": guide["id"], "title": guide["title"]} if guide else None})
    return out
