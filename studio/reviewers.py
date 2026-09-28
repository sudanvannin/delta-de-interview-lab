"""Feedback de entrevistador para respostas escritas (system design e comportamental), padrao Strategy.

Exercicios de texto nao tem correcao automatica: a rubrica diz o que o entrevistador procura. Um
:class:`WriteupReviewer` le o enunciado, a rubrica, a resposta modelo e a resposta do aluno e devolve uma avaliacao
estruturada (:data:`REVIEW_SCHEMA`): veredito, nota, cada item da rubrica, o que faltou e perguntas de follow-up.

A estrategia padrao e :class:`ProviderReviewer`, que usa o provedor de IA escolhido na aba IA (Claude ou Codex, pelo
CLI ja logado na maquina, sem chave de API) com a resposta validada por JSON Schema. Sem provedor disponivel,
:class:`UnavailableReviewer` explica o que falta. A avaliacao roda em segundo plano (:class:`ReviewJobs`) porque leva
de 1 a 3 minutos.
"""
from __future__ import annotations

import hashlib
import json
import threading
import time
from abc import ABC, abstractmethod
from typing import Callable, ClassVar

#: Modelo e esforco padrao do Codex no feedback (o Claude usa o padrao do proprio provedor).
DEFAULT_MODEL = "gpt-6-astra"
DEFAULT_EFFORT = "medium"
VERDICTS = ["strong_hire", "hire", "lean_hire", "lean_no_hire", "no_hire"]


def _strings() -> dict:
    return {"type": "array", "items": {"type": "string"}}


#: Formato exigido da resposta (JSON Schema no modo estrito do Codex: tudo obrigatorio, sem campos extras).
REVIEW_SCHEMA: dict = {
    "type": "object",
    "additionalProperties": False,
    "required": ["verdict", "score", "summary", "rubric", "strengths", "missing", "follow_ups", "next_steps"],
    "properties": {
        "verdict": {"type": "string", "enum": VERDICTS},
        "score": {"type": "integer"},
        "summary": {"type": "string"},
        "rubric": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["item", "met", "comment"],
            "properties": {"item": {"type": "string"}, "met": {"type": "string", "enum": ["yes", "partial", "no"]},
                           "comment": {"type": "string"}}}},
        "strengths": _strings(),
        "missing": _strings(),
        "follow_ups": _strings(),
        "next_steps": _strings(),
    },
}


class ReviewError(Exception):
    """A avaliacao nao pode ser feita (revisor indisponivel, tempo esgotado, resposta invalida)."""


def content_hash(text: str) -> str:
    """Impressao digital da resposta, para saber se o feedback ficou desatualizado.

    :param text: resposta do aluno.
    :returns: 16 primeiros caracteres do SHA-256.
    """
    return hashlib.sha256((text or "").strip().encode("utf-8")).hexdigest()[:16]


def build_prompt(ex: dict, answer: str) -> str:
    """Instrucoes para o revisor: papel de entrevistador, material do exercicio e resposta do aluno.

    :param ex: exercicio de texto (``prompt``, ``rubric``, ``reference``, ``companies``, ``level``, ``track``).
    :param answer: resposta do aluno em markdown.
    :returns: prompt completo.
    """
    kind = "comportamental (STAR)" if ex.get("track") == "behavioral" else "de system design de dados"
    companies = ", ".join(ex.get("companies") or []) or "big tech"
    rubric = "\n".join(f"{i + 1}. {item}" for i, item in enumerate(ex.get("rubric") or []))
    return f"""Voce e um entrevistador senior de Data Engineering ({companies}) avaliando uma resposta {kind}.
Nivel do exercicio: {ex.get("level")}. Seja especifico e exigente como numa entrevista real para nivel senior:
cite trechos da resposta, aponte lacunas concretas (numeros, trade-offs, falhas, custo, backfill, SLA, dono da
decisao, resultado mensuravel) e nao elogie por educacao. Nao reescreva a resposta inteira.

Escreva todo o texto em portugues do Brasil. Em `rubric`, avalie cada item da rubrica abaixo, na mesma ordem, com
`met` = yes, partial ou no. `score` vai de 1 (fraco) a 5 (excelente). `follow_ups` sao 2 a 4 perguntas que voce faria
em seguida. `next_steps` sao ate 4 acoes concretas para a proxima versao. Nao execute comandos nem leia arquivos:
tudo o que voce precisa esta aqui.

## Enunciado
{ex.get("prompt", "").strip()}

## Rubrica do entrevistador
{rubric}

## Resposta modelo (referencia, nao a unica certa)
{(ex.get("reference") or "").strip()}

## Resposta do candidato
{answer.strip()}
"""


def validate_review(data: dict, rubric_size: int) -> dict:
    """Confere e normaliza a avaliacao devolvida pelo revisor.

    :param data: JSON devolvido.
    :param rubric_size: itens da rubrica do exercicio.
    :returns: avaliacao com ``score`` entre 1 e 5.
    :raises ReviewError: se faltar campo ou a rubrica vier com tamanho errado.
    """
    missing = [k for k in REVIEW_SCHEMA["required"] if k not in data]
    if missing:
        raise ReviewError(f"avaliacao sem os campos {missing}")
    if data["verdict"] not in VERDICTS:
        raise ReviewError(f"veredito invalido: {data['verdict']}")
    if rubric_size and len(data["rubric"]) != rubric_size:
        raise ReviewError(f"a avaliacao cobriu {len(data['rubric'])} de {rubric_size} itens da rubrica")
    return {**data, "score": min(5, max(1, int(data["score"])))}


class WriteupReviewer(ABC):
    """Estrategia de avaliacao de respostas escritas.

    :cvar name: identificador mostrado na interface.
    """

    name: ClassVar[str]

    @abstractmethod
    def available(self) -> tuple[bool, str]:
        """Se o revisor pode ser usado agora.

        :returns: ``(disponivel, descricao ou motivo)``.
        """

    @abstractmethod
    def review(self, ex: dict, answer: str) -> dict:
        """Avalia a resposta.

        :param ex: exercicio de texto.
        :param answer: resposta do aluno.
        :returns: avaliacao no formato de :data:`REVIEW_SCHEMA`.
        :raises ReviewError: se a avaliacao falhar.
        """


class ProviderReviewer(WriteupReviewer):
    """Avalia com um provedor de IA (:mod:`studio.ai.providers`): Claude ou Codex, com saida em JSON Schema.

    :param provider: provedor (Claude ou Codex).
    :param model: modelo.
    :param effort: esforco de raciocinio.
    :param timeout: segundos ate desistir.
    """

    name = "provider"

    def __init__(self, provider, model: str, effort: str, timeout: float = 420) -> None:
        self.provider, self.model, self.effort, self.timeout = provider, model, effort, timeout

    def available(self) -> tuple[bool, str]:
        ok, why = self.provider.available()
        return (True, f"{self.provider.label} · {self.model} ({self.effort})") if ok else (False, why)

    def review(self, ex: dict, answer: str) -> dict:
        from studio.ai.providers import AIError

        try:
            result = self.provider.complete(build_prompt(ex, answer), schema=REVIEW_SCHEMA, model=self.model,
                                            effort=self.effort, timeout=self.timeout)
        except AIError as e:
            raise ReviewError(str(e)) from None
        data = result.data
        if data is None:
            try:
                data = json.loads(result.text)
            except ValueError:
                raise ReviewError("a avaliacao veio fora do formato esperado") from None
        return validate_review(data, len(ex.get("rubric") or []))


class UnavailableReviewer(WriteupReviewer):
    """Revisor nulo: explica por que nao ha feedback automatico.

    :param reason: motivo mostrado na interface.
    """

    name = "none"

    def __init__(self, reason: str) -> None:
        self.reason = reason

    def available(self) -> tuple[bool, str]:
        return False, self.reason

    def review(self, ex: dict, answer: str) -> dict:
        raise ReviewError(self.reason)


def default_reviewer() -> WriteupReviewer:
    """Revisor configurado: o provedor de IA padrao (aba IA), com o modelo e o esforco dele.

    :returns: a estrategia a usar; :class:`UnavailableReviewer` se o provedor nao estiver disponivel.
    """
    from studio.ai import providers, settings

    name = settings.default_provider()
    model, effort = settings.model_for(name)
    reviewer = ProviderReviewer(providers.get(name), model, effort)
    ok, why = reviewer.available()
    return reviewer if ok else UnavailableReviewer(why)


class ReviewJobs:
    """Avaliacoes em segundo plano, uma por exercicio, com estado consultavel pela interface."""

    def __init__(self) -> None:
        self._jobs: dict[str, dict] = {}
        self._lock = threading.Lock()

    def status(self, eid: str) -> dict:
        """Estado da avaliacao de um exercicio.

        :param eid: id do exercicio.
        :returns: ``status`` (``idle``, ``running``, ``done`` ou ``error``), ``error`` e ``started``.
        """
        with self._lock:
            return dict(self._jobs.get(eid) or {"status": "idle"})

    def start(self, eid: str, work: Callable[[], None]) -> bool:
        """Dispara ``work`` numa thread, se nao houver outra avaliacao do mesmo exercicio rodando.

        :param eid: id do exercicio.
        :param work: funcao que faz a avaliacao e grava o resultado.
        :returns: ``True`` se iniciou; ``False`` se ja estava rodando.
        """
        with self._lock:
            if (self._jobs.get(eid) or {}).get("status") == "running":
                return False
            self._jobs[eid] = {"status": "running", "started": time.time()}

        def run() -> None:
            try:
                work()
                result = {"status": "done"}
            except ReviewError as e:
                result = {"status": "error", "error": str(e)}
            except Exception as e:  # noqa: BLE001  (qualquer falha vira mensagem na tela, nunca derruba o app)
                result = {"status": "error", "error": f"{type(e).__name__}: {e}"}
            with self._lock:
                self._jobs[eid] = result

        threading.Thread(target=run, daemon=True, name=f"review-{eid}").start()
        return True


jobs = ReviewJobs()
