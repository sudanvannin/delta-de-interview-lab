"""Plano diario.

Segue o plano de 4 semanas das pesquisas (SQL/modelagem, Spark/ETL, system design, simulados/comportamental) e
depois entra em modo manutencao. O plano do dia e congelado no banco na primeira vez que e gerado, para nao mudar
enquanto voce resolve.

Os itens sao criados pelas estrategias de :mod:`studio.plan_items`. O guia de estudo do dia vem de uma cadeia de
:class:`GuideSource` (erros recentes, depois quiz, depois a base da semana): a primeira fonte com um guia nao lido
vence.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import date

from studio import engines, insights, spaced, store
from studio.plan_items import DataCampItem, ExerciseItem, GuideItem, MockItem, QuizItem, ReviewItem, SparkLabItem

PHASES = [
    {"week": 1, "title": "SQL + Modelagem", "focus": "Janela, CTEs, coortes e grao das tabelas. Base de tudo.",
     "extra": ["modeling", "sql"], "decks": ["sql", "modeling"], "datacamp": ["sql", "modeling"],
     "study": ["sql", "modeling", "python"]},
    {"week": 2, "title": "Spark + ETL/ELT", "focus": "PySpark, joins e planos, Delta MERGE, cargas incrementais e idempotencia.",
     "extra": ["spark|streaming", "etl"], "decks": ["spark", "pipelines", "storage"], "datacamp": ["spark", "etl"],
     "study": ["spark", "etl", "streaming", "aws"]},
    {"week": 3, "title": "System Design", "focus": "Batch x streaming, lakehouse, CDC, qualidade. Um design por dia com timer.",
     "extra": ["design", "spark|etl|streaming|aws"], "decks": ["streaming", "storage", "pipelines", "aws"],
     "datacamp": ["etl", "design"], "study": ["design", "aws", "streaming"]},
    {"week": 4, "title": "Simulados + Comportamental", "focus": "Loops cronometrados por empresa e historias STAR ensaiadas.",
     "extra": ["mock|behavioral", "behavioral"], "decks": ["spark", "sql", "modeling", "streaming"],
     "datacamp": ["python", "sql"], "study": ["behavioral", "design"]},
]
MAINTENANCE = {"week": 5, "title": "Manutencao", "focus": "Mistura diaria para nao enferrujar ate o dia da entrevista.",
               "extra": ["spark|etl|modeling|streaming|aws", "design|behavioral"],
               "decks": ["spark", "sql", "modeling", "storage", "streaming", "pipelines", "aws"],
               "datacamp": ["sql", "python", "spark", "etl", "modeling", "design"],
               "study": ["sql", "spark", "etl", "modeling", "streaming", "aws", "design", "python", "behavioral"]}
#: Trilhas fixas de todo dia, antes das extras da fase.
DAILY_TRACKS = ["sql", "sql", "python"]
#: Semana em que o Spark Lab entra no plano.
SPARKLAB_WEEK = 2
#: Maximo de revisoes espacadas por dia (as mais urgentes primeiro).
REVIEWS_PER_DAY = 2


def start_date() -> date:
    """Data de inicio do plano (gravada na primeira chamada).

    :returns: data de inicio.
    """
    s = store.get_setting("start_date")
    if not s:
        s = store.today()
        store.set_setting("start_date", s)
    return date.fromisoformat(s)


def phase_for(day: date) -> dict:
    """Fase do plano num dia.

    :param day: dia.
    :returns: a fase (ou :data:`MAINTENANCE` depois da semana 4) com ``day_index`` (1 no primeiro dia).
    """
    idx = max(0, (day - start_date()).days // 7)
    ph = PHASES[idx] if idx < len(PHASES) else MAINTENANCE
    return {**ph, "day_index": (day - start_date()).days + 1}


def _next(cat, track: str, status: dict, taken: set[str]) -> dict | None:
    """Proximo exercicio de uma trilha: o primeiro nao resolvido; se acabou, a revisao do resolvido ha mais tempo.

    :param cat: catalogo.
    :param track: trilha.
    :param status: estado por exercicio.
    :param taken: exercicios ja escolhidos hoje.
    :returns: exercicio, ou ``None`` se a trilha nao tem mais nada.
    """
    exs = [e for e in cat.by_track(track) if e["id"] not in taken]
    for e in exs:
        if not status.get(e["id"], {}).get("passed"):
            return e
    done = sorted(exs, key=lambda e: status.get(e["id"], {}).get("first_pass") or "")
    return done[0] if done else None


def build(cat, day: date, status: dict, sparklab_next: dict | None, history: dict | None = None) -> list[dict]:
    """Gera os itens do dia.

    Todo dia: as revisoes espacadas vencidas (ate :data:`REVIEWS_PER_DAY`), dois exercicios de SQL e um de Python,
    os extras da fase (``a|b`` alterna por dia; ``mock`` vira um simulado), o Spark Lab na semana 2, uma rodada do
    quiz e DataCamp.

    :param cat: catalogo.
    :param day: dia.
    :param status: estado por exercicio.
    :param sparklab_next: proximo modulo pendente do Spark Lab, se houver.
    :param history: historico de tentativas (:func:`studio.store.pass_history`) para as revisoes.
    :returns: itens do plano.
    """
    ph = phase_for(day)
    n = ph["day_index"]
    taken: set[str] = set()
    items: list[dict] = []

    runnable = {eid for eid, ex in cat.exercises.items() if engines.get(ex["engine"]).executes_code}
    for due in spaced.schedule(history or {}, day, runnable)[:REVIEWS_PER_DAY]:
        taken.add(due.exercise_id)
        items.append(ReviewItem.make(cat.exercises[due.exercise_id], due))

    def add_exercise(track: str) -> None:
        e = _next(cat, track, status, taken)
        if e:
            taken.add(e["id"])
            items.append(ExerciseItem.make(e, review=bool(status.get(e["id"], {}).get("passed"))))

    for track in DAILY_TRACKS:
        add_exercise(track)
    for spec in ph["extra"]:
        options = spec.split("|")
        track = options[n % len(options)]
        if track == "mock":
            if cat.mocks:
                items.append(MockItem.make(cat.mocks[(n // 2) % len(cat.mocks)]))
        else:
            add_exercise(track)
    if ph["week"] == SPARKLAB_WEEK and sparklab_next:
        items.append(SparkLabItem.make(sparklab_next))
    items.append(QuizItem.make(ph["decks"][n % len(ph["decks"])]))
    items.append(DataCampItem.make(ph["datacamp"]))
    return items


def today_plan(cat, status: dict, sparklab_next: dict | None) -> dict:
    """Plano de hoje: o congelado no banco ou um novo.

    :param cat: catalogo.
    :param status: estado por exercicio.
    :param sparklab_next: proximo modulo pendente do Spark Lab.
    :returns: ``day``, ``phase``, ``items`` e ``start_date``.
    """
    day = date.today()
    items = store.get_plan(day.isoformat())
    if items is None:
        items = build(cat, day, status, sparklab_next, store.pass_history())
        store.save_plan(day.isoformat(), items)
    return {"day": day.isoformat(), "phase": phase_for(day), "items": items, "start_date": start_date().isoformat()}


# ------------------------------------------------------------------ guia do dia (cadeia de estrategias)
@dataclass
class GuideContext:
    """Entradas da escolha do guia.

    :ivar cat: catalogo.
    :ivar phase: fase do dia.
    :ivar reads: guias ja lidos.
    :ivar failures: exercicios reprovados recentemente, do mais recente ao mais antigo.
    :ivar wrong_decks: decks do quiz com erros recentes, do mais errado ao menos.
    :ivar weak_tags: assuntos com menor taxa de acerto (:func:`studio.insights.weak_topics`).
    """

    cat: object
    phase: dict
    reads: dict
    failures: list[str]
    wrong_decks: list[str]
    weak_tags: list[str] = field(default_factory=list)


class GuideSource(ABC):
    """Uma fonte de sugestoes de guia, em ordem de preferencia."""

    @abstractmethod
    def candidates(self, ctx: GuideContext) -> Iterator[tuple[dict, str]]:
        """Guias sugeridos com o motivo, do mais ao menos relevante (lidos ou nao).

        :param ctx: entradas da escolha.
        :returns: iterador de ``(guia, motivo)``.
        """


class RecentFailures(GuideSource):
    """Guias que explicam exercicios reprovados nos ultimos dias."""

    def candidates(self, ctx: GuideContext) -> Iterator[tuple[dict, str]]:
        for eid in ctx.failures:
            if eid in ctx.cat.exercises:
                reason = f"Explica o que faltou em: {ctx.cat.exercises[eid]['title']}"
                for g in ctx.cat.guides_for_exercise(eid):
                    yield g, reason


class WrongQuizDecks(GuideSource):
    """Guias ligados aos decks do quiz com erros recentes."""

    def candidates(self, ctx: GuideContext) -> Iterator[tuple[dict, str]]:
        for deck in ctx.wrong_decks:
            for g in ctx.cat.guides.values():
                if deck in (g.get("decks") or []):
                    yield g, f"Revisão dos erros no quiz de {deck}"


class WeakTopics(GuideSource):
    """Guias sobre os assuntos com menor taxa de acerto no historico todo."""

    def candidates(self, ctx: GuideContext) -> Iterator[tuple[dict, str]]:
        for tag in ctx.weak_tags:
            for g in ctx.cat.guides.values():
                if tag in {t.lower() for t in g.get("tags") or []}:
                    yield g, f"Ponto fraco: {tag}"


class PhaseStudy(GuideSource):
    """Guias das trilhas de estudo da fase, na ordem do curriculo."""

    def candidates(self, ctx: GuideContext) -> Iterator[tuple[dict, str]]:
        for track in ctx.phase.get("study", []):
            for g in sorted((g for g in ctx.cat.guides.values() if g["track"] == track), key=lambda g: g["order"]):
                yield g, "Base da semana"


GUIDE_SOURCES: list[GuideSource] = [RecentFailures(), WrongQuizDecks(), WeakTopics(), PhaseStudy()]


def pick_guide(cat, day_phase: dict, reads: dict, failures: list[str], wrong_decks: list[str],
               weak_tags: list[str] | None = None) -> dict | None:
    """Um guia por dia: o primeiro nao lido da primeira fonte de :data:`GUIDE_SOURCES` que tiver um.

    :param cat: catalogo.
    :param day_phase: fase do dia.
    :param reads: guias ja lidos.
    :param failures: exercicios reprovados recentemente.
    :param wrong_decks: decks com erros recentes.
    :param weak_tags: assuntos mais fracos.
    :returns: item de plano do guia, ou ``None`` se tudo ja foi lido.
    """
    ctx = GuideContext(cat, day_phase, reads, failures, wrong_decks, list(weak_tags or []))
    for source in GUIDE_SOURCES:
        for guide, reason in source.candidates(ctx):
            if guide["id"] not in reads:
                return GuideItem.make(guide, reason)
    return None


def ensure_guide(cat, plan: dict) -> None:
    """Insere o guia de estudo do dia no plano (antes do quiz e do DataCamp), se ainda nao houver um.

    Tambem cobre planos congelados antes dos guias existirem. O plano e salvo de novo.

    :param cat: catalogo.
    :param plan: plano de :func:`today_plan` (alterado no lugar).
    """
    if not cat.guides or any(it["kind"] == GuideItem.kind for it in plan["items"]):
        return
    weak = [t["tag"] for t in insights.weak_topics(cat, store.pass_history())]
    g = pick_guide(cat, plan["phase"], store.guide_reads(), store.recent_failures(), store.recent_wrong_decks(), weak)
    if g:
        plan["items"].insert(max(0, len(plan["items"]) - 2), g)
    store.save_plan(plan["day"], plan["items"])
