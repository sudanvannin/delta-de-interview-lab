"""Estrategia Python: subprocesso isolado com testes escondidos (:mod:`studio.runners.py_runner`)."""
from __future__ import annotations

from studio.engines.base import ExecutionEngine
from studio.runners import py_runner


class PythonEngine(ExecutionEngine):
    """Executa o codigo do aluno num processo separado e corrige com os testes do exercicio."""

    name = "python"
    required_fields = ("starter", "solution", "tests")

    def run(self, code: str, exercise: dict | None = None) -> dict:
        return py_runner.run(code)

    def check(self, code: str, exercise: dict) -> dict:
        return py_runner.check(code, exercise["tests"])

    def validate(self, exercise: dict) -> list[str]:
        errs = super().validate(exercise)
        for t in exercise.get("tests") or []:
            if not isinstance(t, dict) or not t.get("name") or not t.get("code"):
                errs.append(f"{exercise.get('id', '?')}: cada teste precisa de name e code")
        return errs

    def self_check(self, exercise: dict, verbose: bool = False) -> list[str]:
        """Como a regra padrao, mas lista quais testes a solucao nao passou.

        :param exercise: exercicio Python.
        :param verbose: nao usado (os testes ja descrevem o resultado).
        :returns: lista de problemas.
        """
        eid = exercise["id"]
        res = self.check(exercise["solution"], exercise)
        if not res["passed"]:
            fails = [f"{t['name']}: {t.get('message')}" for t in res.get("tests", []) if not t["passed"]]
            return [f"{eid}: solucao falhou: {res.get('reason')} {fails}"]
        if self.check(exercise["starter"], exercise)["passed"]:
            return [f"{eid}: o codigo inicial (starter) ja passa nos testes"]
        return []
