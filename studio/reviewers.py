"""Feedback de entrevistador para respostas escritas (system design e comportamental), padrao Strategy.

Exercicios de texto nao tem correcao automatica: a rubrica diz o que o entrevistador procura. Um
:class:`WriteupReviewer` le o enunciado, a rubrica, a resposta modelo e a resposta do aluno e devolve uma avaliacao
estruturada (:data:`REVIEW_SCHEMA`): veredito, nota, cada item da rubrica, o que faltou e perguntas de follow-up.

A estrategia padrao e :class:`CodexReviewer`, que usa o Codex CLI ja instalado e logado na maquina (sem chave de
API), num diretorio vazio, com sandbox somente leitura e sessao efemera. Sem o Codex, :class:`UnavailableReviewer`
explica o que falta. A avaliacao roda em segundo plano (:class:`ReviewJobs`) porque leva de 1 a 3 minutos.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import tempfile
import threading
import time
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Callable, ClassVar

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


class CodexReviewer(WriteupReviewer):
    """Avalia com o Codex CLI local (``codex exec`` com ``--output-schema``).

    :param model: modelo do Codex (ex.: ``gpt-6-astra``).
    :param effort: esforco de raciocinio (``low``, ``medium``, ``high``...).
    :param timeout: segundos ate desistir.
    :param executable: caminho do ``codex``; por padrao, o do ``PATH``.
    """

    name = "codex"

    def __init__(self, model: str = DEFAULT_MODEL, effort: str = DEFAULT_EFFORT, timeout: float = 420,
                 executable: str | None = None) -> None:
        self.model, self.effort, self.timeout = model, effort, timeout
        self.executable = executable or shutil.which("codex")

    def available(self) -> tuple[bool, str]:
        if not self.executable:
            return False, "Codex CLI nao encontrado no PATH (instale com npm i -g @openai/codex e faca login)."
        return True, f"Codex · {self.model} ({self.effort})"

    def review(self, ex: dict, answer: str) -> dict:
        ok, why = self.available()
        if not ok:
            raise ReviewError(why)
        with tempfile.TemporaryDirectory(prefix="delta_review_") as tmp:
            schema, out = Path(tmp) / "schema.json", Path(tmp) / "review.json"
            schema.write_text(json.dumps(REVIEW_SCHEMA), encoding="utf-8")
            cmd = [self.executable, "exec", "-m", self.model, "-c", f'model_reasoning_effort="{self.effort}"',
                   "-s", "read-only", "--ephemeral", "--skip-git-repo-check", "--color", "never",
                   "--output-schema", str(schema), "-o", str(out), "-C", tmp, "-"]
            try:
                proc = subprocess.run(cmd, input=build_prompt(ex, answer), capture_output=True, text=True,
                                      encoding="utf-8", errors="replace", timeout=self.timeout)
            except subprocess.TimeoutExpired:
                raise ReviewError(f"o Codex nao respondeu em {self.timeout:.0f}s") from None
            if not out.exists() or not out.read_text(encoding="utf-8").strip():
                tail = (proc.stderr or proc.stdout or "").strip().splitlines()[-3:]
                raise ReviewError("o Codex terminou sem avaliacao. " + " ".join(tail))
            try:
                data = json.loads(out.read_text(encoding="utf-8"))
            except json.JSONDecodeError as e:
                raise ReviewError(f"avaliacao em formato invalido: {e}") from None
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


def default_reviewer(settings: Callable[[str, str], str]) -> WriteupReviewer:
    """Revisor configurado: Codex com o modelo e o esforco das configuracoes ``review_model``/``review_effort``.

    :param settings: leitura de configuracao ``(chave, padrao) -> valor`` (normalmente :func:`studio.store.get_setting`).
    :returns: a estrategia a usar.
    """
    codex = CodexReviewer(settings("review_model", DEFAULT_MODEL), settings("review_effort", DEFAULT_EFFORT))
    ok, why = codex.available()
    return codex if ok else UnavailableReviewer(why)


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
