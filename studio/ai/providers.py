"""Provedores de IA (padrao Strategy): Claude Code e Codex, os dois pelo CLI ja logado na maquina.

Nenhum dos dois precisa de chave de API: o app chama o CLI instalado, com a conta do aluno. Os dois rodam sem
ferramentas (so texto), num diretorio temporario vazio e sem guardar sessao, e devolvem texto em markdown ou, quando
a tarefa pede um formato, JSON validado por schema.

- :class:`ClaudeProvider`: ``claude -p --output-format json --tools ""`` com ``--system-prompt`` proprio e
  ``--json-schema`` quando ha formato.
- :class:`CodexProvider`: ``codex exec -s read-only --ephemeral`` com ``--output-schema`` quando ha formato.

Quem usa pede o provedor a :func:`get` e chama :meth:`AIProvider.complete`, sem saber qual CLI esta do outro lado.
"""
from __future__ import annotations

from contextvars import ContextVar

import json
import shutil
import subprocess
import tempfile
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import ClassVar

from studio import codex_status

DEFAULT_TIMEOUT = 300


class AIError(Exception):
    """A IA nao respondeu (CLI ausente, sem login, tempo esgotado, resposta invalida)."""


@dataclass
class AIResult:
    """Resposta de um provedor.

    :ivar text: resposta em markdown (ou o JSON bruto, quando houve schema).
    :ivar data: objeto validado pelo schema, quando a tarefa pediu formato.
    :ivar provider: nome do provedor.
    :ivar model: modelo usado.
    :ivar ms: duracao em milissegundos.
    :ivar cost_usd: custo estimado informado pelo CLI (so o Claude informa; na assinatura e referencia de preco).
    """

    text: str
    data: dict | None = None
    provider: str = ""
    model: str = ""
    ms: int = 0
    cost_usd: float | None = None
    extra: dict = field(default_factory=dict)


class AIProvider(ABC):
    """Estrategia de acesso a um modelo de IA.

    :cvar name: identificador (``claude`` ou ``codex``).
    :cvar label: nome para a interface.
    :cvar default_model: modelo usado quando nao ha configuracao.
    :cvar default_effort: esforco de raciocinio padrao.
    :cvar tool_free: ``True`` quando o modelo nao tem ferramenta nenhuma (nao le arquivos nem roda comandos).
    """

    name: ClassVar[str]
    label: ClassVar[str]
    default_model: ClassVar[str]
    default_effort: ClassVar[str] = "medium"
    tool_free: ClassVar[bool] = False

    @abstractmethod
    def executable(self) -> str | None:
        """Caminho do CLI, ou ``None`` se nao estiver instalado."""

    @abstractmethod
    def models(self) -> list[dict]:
        """Modelos disponiveis: ``slug``, ``name``, ``description``, ``efforts`` e ``default_effort``."""

    @abstractmethod
    def _command(self, exe: str, workdir: Path, model: str, effort: str, system: str, schema: dict | None,
                 out: Path) -> list[str]:
        """Linha de comando do CLI para uma chamada."""

    @abstractmethod
    def _parse(self, proc: subprocess.CompletedProcess, out: Path) -> tuple[str, dict | None, dict]:
        """Extrai ``(texto, dados do schema, extras)`` da saida do CLI.

        :raises AIError: se a saida nao tiver resposta.
        """

    def available(self) -> tuple[bool, str]:
        """Se o provedor pode ser usado agora.

        :returns: ``(disponivel, descricao ou motivo)``.
        """
        return (True, self.label) if self.executable() else (False, f"{self.label}: CLI nao encontrado no PATH.")

    def prompt_with_system(self, prompt: str, system: str) -> str:
        """Prompt final enviado pelo stdin. Padrao: so o prompt (o sistema vai por flag)."""
        return prompt

    def complete(self, prompt: str, *, system: str = "", schema: dict | None = None, model: str | None = None,
                 effort: str | None = None, timeout: float = DEFAULT_TIMEOUT) -> AIResult:
        """Pede uma resposta ao modelo.

        :param prompt: pergunta com todo o contexto.
        :param system: papel e regras (tutor, entrevistador...).
        :param schema: JSON Schema da resposta; sem ele, a resposta e markdown livre.
        :param model: modelo; por padrao, :attr:`default_model`.
        :param effort: esforco de raciocinio; por padrao, :attr:`default_effort`.
        :param timeout: segundos ate desistir.
        :returns: a resposta.
        :raises AIError: se o CLI faltar, falhar ou nao responder a tempo.
        """
        exe = self.executable()
        if not exe:
            raise AIError(self.available()[1])
        model, effort = model or self.default_model, effort or self.default_effort
        t0 = time.perf_counter()
        with tempfile.TemporaryDirectory(prefix=f"delta_{self.name}_") as tmp:
            workdir, out = Path(tmp), Path(tmp) / "answer.json"
            cmd = self._command(exe, workdir, model, effort, system, schema, out)
            try:
                proc = subprocess.run(cmd, input=self.prompt_with_system(prompt, system), capture_output=True,
                                      text=True, encoding="utf-8", errors="replace", timeout=timeout, cwd=workdir)
            except subprocess.TimeoutExpired:
                raise AIError(f"{self.label} nao respondeu em {timeout:.0f}s") from None
            except OSError as e:
                raise AIError(f"nao consegui rodar o {self.label}: {e}") from None
            text, data, extra = self._parse(proc, out)
        return AIResult(text=text.strip(), data=data, provider=self.name, model=model,
                        ms=int((time.perf_counter() - t0) * 1000), cost_usd=extra.pop("cost_usd", None), extra=extra)


def _tail(proc: subprocess.CompletedProcess) -> str:
    """Ultimas linhas de erro de um processo, para a mensagem ao aluno."""
    return " ".join((proc.stderr or proc.stdout or "").strip().splitlines()[-3:])[:400]


class ClaudeProvider(AIProvider):
    """Claude pelo Claude Code CLI (``claude -p``), sem ferramentas e sem sessao persistida."""

    name = "claude"
    tool_free = True  # --tools ""
    label = "Claude"
    default_model = "sonnet"
    EFFORTS = ["low", "medium", "high", "xhigh", "max"]
    MODELS = [
        ("sonnet", "Claude Sonnet", "Rápido e forte; bom padrão para dicas e explicações."),
        ("opus", "Claude Opus", "Raciocínio mais profundo; bom para feedback de design e revisão de código."),
        ("fable", "Claude Fable", "O modelo mais capaz; use para as avaliações mais exigentes."),
        ("haiku", "Claude Haiku", "O mais rápido e econômico; bom para perguntas curtas."),
    ]

    def executable(self) -> str | None:
        shim = shutil.which("claude")
        if not shim:
            return None
        native = Path(shim).parent / "node_modules" / "@anthropic-ai" / "claude-code" / "bin" / "claude.exe"
        return str(native) if native.exists() else shim  # o .exe evita o cmd.exe mexer nas aspas do schema

    def models(self) -> list[dict]:
        return [{"slug": s, "name": n, "description": d, "efforts": self.EFFORTS, "default_effort": "medium"}
                for s, n, d in self.MODELS]

    def _command(self, exe, workdir, model, effort, system, schema, out):
        cmd = [exe, "-p", "--output-format", "json", "--model", model, "--effort", effort, "--tools", "",
               "--no-session-persistence", "--strict-mcp-config", "--setting-sources", ""]
        if system:
            cmd += ["--system-prompt", system]
        if schema:
            cmd += ["--json-schema", json.dumps(schema, separators=(",", ":"))]
        return cmd

    def _parse(self, proc, out):
        try:
            payload = json.loads(proc.stdout)
        except ValueError:
            raise AIError(f"Claude terminou sem resposta. {_tail(proc)}") from None
        if payload.get("is_error"):
            raise AIError(f"Claude: {payload.get('result') or payload.get('subtype') or 'erro'}")
        return (payload.get("result") or "", payload.get("structured_output"),
                {"cost_usd": payload.get("total_cost_usd")})


class CodexProvider(AIProvider):
    """Codex pelo ``codex exec``, com sandbox somente leitura e sessao efemera."""

    name = "codex"
    label = "Codex"
    default_model = "gpt-6-astra"

    def executable(self) -> str | None:
        return shutil.which("codex")

    def models(self) -> list[dict]:
        return codex_status.models(codex_status.codex_home())

    def prompt_with_system(self, prompt: str, system: str) -> str:
        return f"{system}\n\nNao execute comandos nem leia arquivos: tudo o que voce precisa esta abaixo.\n\n{prompt}" \
            if system else prompt

    def _command(self, exe, workdir, model, effort, system, schema, out):
        cmd = [exe, "exec", "-m", model, "-c", f'model_reasoning_effort="{effort}"', "-s", "read-only", "--ephemeral",
               "--skip-git-repo-check", "--color", "never", "-o", str(out), "-C", str(workdir)]
        if schema:
            schema_file = workdir / "schema.json"
            schema_file.write_text(json.dumps(schema), encoding="utf-8")
            cmd += ["--output-schema", str(schema_file)]
        return [*cmd, "-"]

    def _parse(self, proc, out):
        text = out.read_text(encoding="utf-8").strip() if out.exists() else ""
        if not text:
            raise AIError(f"Codex terminou sem resposta. {_tail(proc)}")
        data = None
        if text.startswith("{"):
            try:
                data = json.loads(text)
            except ValueError:
                data = None
        return text, data, {}


class UnavailableProvider(AIProvider):
    """Provedor nulo: explica por que nao ha IA (nenhum CLI instalado)."""

    name = "none"
    label = "IA"
    default_model = ""

    def __init__(self, reason: str) -> None:
        self.reason = reason

    def executable(self) -> str | None:
        return None

    def available(self) -> tuple[bool, str]:
        return False, self.reason

    def models(self) -> list[dict]:
        return []

    def _command(self, *args, **kwargs):  # pragma: no cover - nunca chamado
        raise AIError(self.reason)

    def _parse(self, *args, **kwargs):  # pragma: no cover - nunca chamado
        raise AIError(self.reason)


PROVIDERS: dict[str, AIProvider] = {p.name: p for p in (ClaudeProvider(), CodexProvider())}


def get(name: str | None) -> AIProvider:
    """Provedor pelo nome.

    :param name: ``claude`` ou ``codex``.
    :returns: o provedor; :class:`UnavailableProvider` se o nome nao existe.
    """
    return PROVIDERS.get(name or "") or UnavailableProvider(f"provedor de IA desconhecido: {name}")


#: ``False`` durante pedidos que chegaram pela rede local (celular): ai so vale provedor sem ferramentas, porque o
#: Codex, mesmo em sandbox somente leitura, consegue ler arquivos do PC. O middleware ``lan_guard`` liga e desliga.
TOOLS_ALLOWED: ContextVar[bool] = ContextVar("delta_ai_tools_allowed", default=True)


def resolve(name: str | None) -> tuple[str, AIProvider]:
    """Provedor para o pedido atual, respeitando :data:`TOOLS_ALLOWED`.

    Sem ferramentas permitidas (pedido do celular), um provedor com ferramentas cede lugar ao primeiro provedor sem
    ferramentas disponivel.

    :param name: provedor pedido (ou o padrao).
    :returns: ``(nome, provedor)``; :class:`UnavailableProvider` se nada serve.
    """
    provider = get(name)
    if TOOLS_ALLOWED.get() or getattr(provider, "tool_free", False):
        return name or "", provider
    for other, candidate in PROVIDERS.items():
        if getattr(candidate, "tool_free", False) and candidate.available()[0]:
            return other, candidate
    return "none", UnavailableProvider("pelo celular a IA roda so com o Claude (sem ferramentas); o Codex pode ler "
                                       "arquivos do PC e fica so no PC. Instale e faca login no Claude Code.")
