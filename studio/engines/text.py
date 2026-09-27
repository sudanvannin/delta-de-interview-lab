"""Estrategia texto: respostas escritas (system design, comportamental), avaliadas pela rubrica."""
from __future__ import annotations

from studio.engines.base import EngineError, ExecutionEngine


class TextEngine(ExecutionEngine):
    """Motor sem execucao: o aluno escreve a resposta, se autoavalia pela rubrica e compara com a resposta modelo."""

    name = "text"
    required_fields = ("template", "rubric", "reference")
    executes_code = False

    def run(self, code: str, exercise: dict | None = None) -> dict:
        """:raises EngineError: sempre; texto nao executa."""
        raise EngineError(f"engine {self.name} nao executa codigo")

    def check(self, code: str, exercise: dict) -> dict:
        """:raises EngineError: sempre; a avaliacao e pela rubrica, via ``/api/writeup``."""
        raise EngineError("exercicio de texto: use /api/writeup")

    def self_check(self, exercise: dict, verbose: bool = False) -> list[str]:
        """Nada a executar: o schema (:meth:`validate`) ja garante template, rubrica e resposta modelo.

        :returns: lista vazia.
        """
        return []
