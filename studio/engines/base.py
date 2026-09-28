"""Contrato comum dos motores de execucao (padrao Strategy).

Cada exercicio declara um ``engine`` (``sql``, ``python``, ``spark`` ou ``text``). Quem precisa executar, corrigir ou
validar um exercicio pede a estrategia ao registro (:mod:`studio.engines.registry`) e chama o metodo, sem saber qual
motor esta do outro lado. Adicionar um motor novo e escrever uma subclasse de :class:`ExecutionEngine` e registra-la.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import ClassVar


class EngineError(Exception):
    """Operacao que o motor nao suporta (por exemplo, executar um exercicio de texto).

    A API converte em HTTP 400 com a mensagem.
    """


class ExecutionEngine(ABC):
    """Estrategia de execucao e correcao de um tipo de exercicio.

    As subclasses definem os atributos de classe e implementam :meth:`run` e :meth:`check`. Os demais metodos tem
    comportamento padrao razoavel e so precisam ser sobrescritos quando o motor tem algo especifico.

    :cvar name: identificador usado no campo ``engine`` do conteudo.
    :cvar required_fields: campos obrigatorios de um exercicio deste motor, alem dos comuns.
    :cvar executes_code: ``False`` para motores sem execucao (respostas escritas avaliadas por rubrica).
    :cvar shows_setup: ``True`` quando o script de setup do exercicio e exibido para o aluno.
    :cvar heavy: ``True`` quando o motor depende de um runtime caro (a validacao completa so roda sob demanda).
    """

    name: ClassVar[str]
    required_fields: ClassVar[tuple[str, ...]] = ()
    executes_code: ClassVar[bool] = True
    shows_setup: ClassVar[bool] = False
    heavy: ClassVar[bool] = False

    # ------------------------------------------------------------------ execucao
    @abstractmethod
    def run(self, code: str, exercise: dict | None = None) -> dict:
        """Executa o codigo do aluno e devolve o resultado para exibicao.

        :param code: codigo digitado no editor.
        :param exercise: exercicio de contexto (setup, configuracoes); ``None`` no Playground.
        :returns: dicionario com ``ok`` e, conforme o caso, ``result``, ``text``, ``notice``, ``error`` e ``ms``.
        :raises EngineError: se o motor nao executa codigo.
        """

    @abstractmethod
    def check(self, code: str, exercise: dict) -> dict:
        """Corrige o codigo do aluno contra a referencia do exercicio.

        :param code: codigo do aluno.
        :param exercise: exercicio com solucao, testes ou configuracao de correcao.
        :returns: dicionario com ``passed`` (bool), ``reason`` e detalhes do motor.
        :raises EngineError: se o motor nao corrige automaticamente.
        """

    # ------------------------------------------------------------------ ciclo de vida
    def start(self) -> None:
        """Liga o runtime do motor, se houver. Padrao: nada a fazer."""

    def stop(self) -> None:
        """Desliga o runtime do motor, se houver. Padrao: nada a fazer."""

    def status(self) -> dict | None:
        """Estado do runtime do motor para a barra de status.

        :returns: dicionario de estado, ou ``None`` quando o motor nao tem runtime proprio.
        """
        return None

    def warm(self, exercise: dict) -> None:
        """Pre-calcula o que for possivel para a primeira correcao ser rapida. Padrao: nada a fazer.

        :param exercise: exercicio deste motor.
        """

    # ------------------------------------------------------------------ validacao de conteudo
    def validate(self, exercise: dict) -> list[str]:
        """Regras de schema especificas do motor (os campos comuns sao validados em :mod:`studio.content`).

        :param exercise: exercicio cru, como veio do YAML.
        :returns: lista de problemas; vazia quando o exercicio esta valido.
        """
        eid = exercise.get("id", "?")
        return [f"{eid}: engine {self.name} exige o campo {f}" for f in self.required_fields if not exercise.get(f)]

    def self_check(self, exercise: dict, verbose: bool = False) -> list[str]:
        """Prova que o exercicio corrige de verdade: a solucao passa e o codigo inicial nao.

        :param exercise: exercicio ja validado por :meth:`validate`.
        :param verbose: imprime as primeiras linhas do resultado da solucao.
        :returns: lista de problemas; vazia quando o exercicio esta correto.
        """
        eid = exercise["id"]
        res = self.check(exercise["solution"], exercise)
        if not res.get("passed"):
            return [f"{eid}: solucao nao passa no proprio check: {res.get('reason')}"]
        if self.check(exercise["starter"], exercise).get("passed"):
            return [f"{eid}: o codigo inicial (starter) ja passa no check; deixe-o incompleto"]
        return []

    def run_example(self, code: str) -> str | None:
        """Roda um exemplo de guia de estudo.

        :param code: codigo do exemplo.
        :returns: ``None`` se rodou bem; senao, a mensagem de erro.
        """
        res = self.run(code)
        return None if res.get("ok") else (res.get("error") or "falhou")

    # ------------------------------------------------------------------ utilidades
    @staticmethod
    def print_preview(result: dict | None) -> None:
        """Imprime colunas e as tres primeiras linhas de um resultado tabular (modo verboso do validador).

        :param result: bloco ``result`` devolvido por :meth:`run`.
        """
        if not result:
            return
        print(f"    {result['row_count']} linhas | {result['columns']}")
        for row in result["rows"][:3]:
            print("     ", row)

    def __repr__(self) -> str:
        return f"<{type(self).__name__} {self.name!r}>"
