"""Revisao espacada dos exercicios ja resolvidos.

Resolver uma vez nao basta para a entrevista: o que conta e lembrar sob pressao. Cada exercicio aprovado volta para
ser refeito do zero depois de :data:`INTERVALS` dias (3, 7, 21 e depois a cada 60), contando um estagio por dia
distinto em que foi aprovado. Errar um exercicio que ja estava aprovado (recaida) faz ele voltar no dia seguinte,
com prioridade.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

#: Dias ate a proxima revisao, pelo numero de dias distintos com aprovacao (o ultimo se repete).
INTERVALS = (3, 7, 21, 60)


@dataclass(frozen=True)
class Due:
    """Um exercicio que precisa ser revisto.

    :ivar exercise_id: id do exercicio.
    :ivar due: data em que a revisao venceu.
    :ivar stage: em quantos dias distintos ja foi aprovado.
    :ivar last_pass: dia da ultima aprovacao.
    :ivar relapse: ``True`` se a ultima tentativa falhou depois de ja ter sido aprovado.
    """

    exercise_id: str
    due: date
    stage: int
    last_pass: date
    relapse: bool

    def to_item(self) -> dict:
        """Campos para o item do plano.

        :returns: ``stage``, ``last_pass`` (ISO) e ``relapse``.
        """
        return {"stage": self.stage, "last_pass": self.last_pass.isoformat(), "relapse": self.relapse}


def interval(stage: int) -> int:
    """Dias ate a proxima revisao.

    :param stage: dias distintos com aprovacao (1 ou mais).
    :returns: intervalo em dias.
    """
    return INTERVALS[min(max(stage, 1), len(INTERVALS)) - 1]


def schedule(history: dict[str, dict], today: date, eligible: set[str] | None = None) -> list[Due]:
    """Revisoes vencidas ate ``today``: recaidas primeiro, depois as mais atrasadas.

    :param history: historico por exercicio (:func:`studio.store.pass_history`).
    :param today: data de referencia.
    :param eligible: exercicios que podem ser revistos (ex.: so os que executam codigo); ``None`` aceita todos.
    :returns: revisoes vencidas.
    """
    out = []
    for eid, h in history.items():
        if (eligible is not None and eid not in eligible) or not h.get("pass_days"):
            continue
        last_pass = date.fromisoformat(h["pass_days"][-1])
        if last_pass >= today:
            continue
        stage = len(h["pass_days"])
        relapse = h.get("last_passed") is False
        due = last_pass + timedelta(days=1 if relapse else interval(stage))
        if due <= today:
            out.append(Due(eid, due, stage, last_pass, relapse))
    return sorted(out, key=lambda d: (not d.relapse, d.due, d.exercise_id))
