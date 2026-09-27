"""Tipos de item do plano diario (padrao Strategy).

Cada item do plano tem um ``kind`` (exercicio, quiz, guia, simulado, Spark Lab, DataCamp). A estrategia do tipo
sabe tres coisas: criar o item (:meth:`make` de cada classe), dizer se ele foi cumprido hoje
(:meth:`PlanItemKind.is_done`) e completar os dados para a tela (:meth:`PlanItemKind.decorate`). O servidor e o
planejador nao testam ``kind`` com if/elif; pedem a estrategia a :func:`kind_of`.

O que o aluno fez no dia e lido uma vez do banco em :class:`DayActivity` e passado para todas as estrategias.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import ClassVar

from studio import store


@dataclass
class DayActivity:
    """Tudo o que o aluno fez num dia, lido uma vez do banco.

    :ivar day: data ISO.
    :ivar status: estado por exercicio (:func:`studio.store.status`).
    :ivar checks: chaves de itens marcados como feitos a mao.
    :ivar quiz_answers: respostas do quiz no dia, por deck.
    :ivar lab_active: houve atividade no Spark Lab no dia.
    :ivar mocks_finished: simulados encerrados no dia.
    :ivar guides_read: guias lidos no dia.
    :ivar datacamp: estado dos cursos do DataCamp.
    :ivar passed_today: exercicios aprovados no dia (revisoes contam so se refeitas hoje).
    """

    day: str
    status: dict
    checks: set[str]
    quiz_answers: dict[str, int]
    lab_active: bool
    mocks_finished: set[str]
    guides_read: set[str]
    datacamp: dict[str, str]
    passed_today: set[str]

    @classmethod
    def collect(cls, day: str, status: dict, lab_active_days: list[str]) -> "DayActivity":
        """Le a atividade do dia no banco.

        :param day: data ISO.
        :param status: estado por exercicio, ja lido pelo chamador.
        :param lab_active_days: dias com atividade no Spark Lab.
        :returns: atividade do dia.
        """
        return cls(
            day=day,
            status=status,
            checks=store.plan_checks(day),
            quiz_answers=store.quiz_answers_on(day),
            lab_active=day in lab_active_days,
            mocks_finished={m["mock_id"] for m in store.mock_runs() if (m.get("finished_at") or "")[:10] == day},
            guides_read={gid for gid, r in store.guide_reads().items() if (r.get("last_ts") or "")[:10] == day},
            datacamp=store.datacamp_status(),
            passed_today=store.passed_on(day),
        )


class PlanItemKind(ABC):
    """Estrategia de um tipo de item do plano.

    :cvar kind: valor do campo ``kind`` do item.
    """

    kind: ClassVar[str]

    @abstractmethod
    def is_done(self, item: dict, act: DayActivity) -> bool:
        """Se o item foi cumprido hoje pela atividade registrada (marcar a mao e tratado em :func:`enrich`).

        :param item: item do plano.
        :param act: atividade do dia.
        :returns: ``True`` se cumprido.
        """

    def decorate(self, item: dict, act: DayActivity, cat, lang: str | None) -> None:
        """Completa o item com dados que mudam ao longo do dia (progresso, traducao). Padrao: nada.

        :param item: item do plano (alterado no lugar).
        :param act: atividade do dia.
        :param cat: catalogo de conteudo.
        :param lang: idioma pedido pela interface.
        """


class ExerciseItem(PlanItemKind):
    """Exercicio de uma trilha; cumprido quando aprovado."""

    kind = "exercise"

    @staticmethod
    def make(ex: dict, review: bool) -> dict:
        """Item para um exercicio.

        :param ex: exercicio do catalogo.
        :param review: ``True`` se ja foi resolvido (revisao).
        :returns: item do plano.
        """
        return {"key": f"ex:{ex['id']}", "kind": "exercise", "ref": ex["id"], "track": ex["track"],
                "title": ex["title"], "level": ex["level"], "minutes": ex.get("minutes", 15), "review": review}

    def is_done(self, item: dict, act: DayActivity) -> bool:
        return bool(act.status.get(item["ref"], {}).get("passed"))

    def decorate(self, item: dict, act: DayActivity, cat, lang: str | None) -> None:
        ex = cat.exercises.get(item["ref"])
        if ex:
            item["companies"] = ex.get("companies", [])
            item["title"] = cat.tr(ex, "title", lang)


class ReviewItem(PlanItemKind):
    """Revisao espacada (:mod:`studio.spaced`): refazer do zero um exercicio ja resolvido; cumprida se aprovado hoje."""

    kind = "review"

    @staticmethod
    def make(ex: dict, due) -> dict:
        """Item de revisao.

        :param ex: exercicio do catalogo.
        :param due: :class:`studio.spaced.Due` com estagio, ultima aprovacao e recaida.
        :returns: item do plano.
        """
        return {"key": f"rev:{ex['id']}", "kind": "review", "ref": ex["id"], "track": ex["track"],
                "title": ex["title"], "level": ex["level"], "minutes": ex.get("minutes", 15), **due.to_item()}

    def is_done(self, item: dict, act: DayActivity) -> bool:
        return item["ref"] in act.passed_today

    def decorate(self, item: dict, act: DayActivity, cat, lang: str | None) -> None:
        ex = cat.exercises.get(item["ref"])
        if ex:
            item["title"] = cat.tr(ex, "title", lang)


class QuizItem(PlanItemKind):
    """Rodada do quiz de um deck; cumprida ao responder ``size`` perguntas do deck no dia."""

    kind = "quiz"
    SIZE = 8

    @classmethod
    def make(cls, deck: str) -> dict:
        """Item para uma rodada do quiz.

        :param deck: id do deck.
        :returns: item do plano.
        """
        return {"key": f"quiz:{deck}", "kind": "quiz", "ref": deck, "track": "theory",
                "title": f"Quiz de teoria: {deck}", "minutes": 10, "size": cls.SIZE}

    def is_done(self, item: dict, act: DayActivity) -> bool:
        return act.quiz_answers.get(item["ref"], 0) >= item.get("size", self.SIZE)

    def decorate(self, item: dict, act: DayActivity, cat, lang: str | None) -> None:
        item["progress"] = act.quiz_answers.get(item["ref"], 0)


class GuideItem(PlanItemKind):
    """Guia de estudo; cumprido quando marcado como lido no dia."""

    kind = "guide"

    @staticmethod
    def make(guide: dict, reason: str) -> dict:
        """Item para um guia.

        :param guide: guia do catalogo.
        :param reason: por que o guia foi escolhido hoje (mostrado na tela).
        :returns: item do plano.
        """
        return {"key": f"guide:{guide['id']}", "kind": "guide", "ref": guide["id"], "track": guide["track"],
                "title": f"Estudo: {guide['title']}", "minutes": guide.get("minutes", 10), "reason": reason}

    def is_done(self, item: dict, act: DayActivity) -> bool:
        return item["ref"] in act.guides_read


class MockItem(PlanItemKind):
    """Simulado cronometrado; cumprido quando encerrado no dia."""

    kind = "mock"

    @staticmethod
    def make(mock: dict) -> dict:
        """Item para um simulado.

        :param mock: simulado do catalogo.
        :returns: item do plano.
        """
        return {"key": f"mock:{mock['id']}", "kind": "mock", "ref": mock["id"], "track": "mock",
                "title": mock["title"], "minutes": mock["minutes"], "level": "hard"}

    def is_done(self, item: dict, act: DayActivity) -> bool:
        return item["ref"] in act.mocks_finished


class SparkLabItem(PlanItemKind):
    """Proximo modulo do Spark Lab (notebooks); cumprido com qualquer atividade no Spark Lab no dia."""

    kind = "sparklab"

    @staticmethod
    def make(next_module: dict) -> dict:
        """Item para o proximo modulo do Spark Lab.

        :param next_module: ``module``, ``title`` e ``notebook`` do proximo modulo pendente.
        :returns: item do plano.
        """
        return {"key": f"lab:{next_module['module']}", "kind": "sparklab", "ref": next_module["module"],
                "track": "spark", "title": f"Spark Lab: {next_module['title']}", "minutes": 30,
                "notebook": next_module["notebook"]}

    def is_done(self, item: dict, act: DayActivity) -> bool:
        return act.lab_active


class DataCampItem(PlanItemKind):
    """Meia hora de DataCamp nas areas da fase; so e cumprido marcando a mao."""

    kind = "datacamp"

    @staticmethod
    def make(areas: list[str]) -> dict:
        """Item de DataCamp.

        :param areas: areas de curso da fase.
        :returns: item do plano.
        """
        return {"key": "datacamp", "kind": "datacamp", "ref": areas, "track": "datacamp",
                "title": "DataCamp: 30 min de curso", "minutes": 30}

    def is_done(self, item: dict, act: DayActivity) -> bool:
        return False

    def decorate(self, item: dict, act: DayActivity, cat, lang: str | None) -> None:
        item["course"] = self.pick_course(cat, act.datacamp, item["ref"])

    @staticmethod
    def pick_course(cat, status: dict[str, str], areas: list[str]) -> dict | None:
        """Curso sugerido: o que esta em andamento; senao, o primeiro ainda nao feito nas areas da fase.

        :param cat: catalogo (``cat.datacamp``).
        :param status: estado de cada curso.
        :param areas: areas da fase.
        :returns: curso com ``area`` e ``status``, ou ``None``.
        """
        courses = [(area, c) for area in cat.datacamp if area["id"] in areas for c in area["courses"]]
        doing = [(a, c) for a, c in courses if status.get(c["id"]) == "doing"]
        todo = [(a, c) for a, c in courses if status.get(c["id"]) not in ("done", "skip")]
        for area, c in doing or todo:
            return {**c, "area": area["title"], "status": status.get(c["id"]) or "todo"}
        return None


class UnknownItem(PlanItemKind):
    """Tipo desconhecido (plano salvo por uma versao antiga): so conta como feito se marcado a mao."""

    kind = "unknown"

    def is_done(self, item: dict, act: DayActivity) -> bool:
        return False


KINDS: dict[str, PlanItemKind] = {k.kind: k for k in (ExerciseItem(), ReviewItem(), QuizItem(), GuideItem(),
                                                      MockItem(), SparkLabItem(), DataCampItem())}
_UNKNOWN = UnknownItem()


def kind_of(item: dict) -> PlanItemKind:
    """Estrategia do tipo do item.

    :param item: item do plano.
    :returns: a estrategia; :class:`UnknownItem` para tipos desconhecidos.
    """
    return KINDS.get(item.get("kind"), _UNKNOWN)


def enrich(items: list[dict], act: DayActivity, cat, lang: str | None) -> None:
    """Marca ``done`` e completa cada item do plano com a estrategia do seu tipo.

    :param items: itens do plano (alterados no lugar).
    :param act: atividade do dia.
    :param cat: catalogo.
    :param lang: idioma pedido pela interface.
    """
    for item in items:
        strategy = kind_of(item)
        item["done"] = item["key"] in act.checks or strategy.is_done(item, act)
        strategy.decorate(item, act, cat, lang)
