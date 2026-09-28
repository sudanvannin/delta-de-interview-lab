"""Estrategia Spark: worker com SparkSession quente e Delta (:mod:`studio.runners.spark_runner`)."""
from __future__ import annotations

from studio.engines.base import ExecutionEngine
from studio.runners import spark_runner


class SparkEngine(ExecutionEngine):
    """Envia jobs ao worker Spark local.

    O worker e caro para subir (~30 s), por isso o motor tem ciclo de vida (:meth:`start`/:meth:`stop`) e e marcado
    como ``heavy``: a validacao completa dos exercicios Spark so roda com ``--spark``.

    :param manager: gerenciador do processo worker; por padrao, o singleton de :mod:`studio.runners.spark_runner`.
        Os testes trocam por um stub.
    """

    name = "spark"
    required_fields = ("starter", "solution")
    heavy = True

    def __init__(self, manager: spark_runner.SparkManager | None = None) -> None:
        self.manager = manager or spark_runner.manager

    def run(self, code: str, exercise: dict | None = None) -> dict:
        ex = exercise or {}
        return self.manager.request({"mode": "run", "code": code, "setup": ex.get("setup"), "conf": ex.get("conf")})

    def check(self, code: str, exercise: dict) -> dict:
        return self.manager.request({"mode": "check", "code": code, "solution": exercise["solution"],
                                     "setup": exercise.get("setup"), "conf": exercise.get("conf"),
                                     "check": exercise.get("check"), "cache_key": exercise["id"]})

    def start(self) -> None:
        self.manager.start()

    def stop(self) -> None:
        self.manager.stop()

    def status(self) -> dict:
        """Estado do worker (``off``, ``starting``, ``ready``, ``busy`` ou ``error``) e metadados da sessao.

        :returns: dicionario de :meth:`studio.runners.spark_runner.SparkManager.status`.
        """
        return self.manager.status()

    def self_check(self, exercise: dict, verbose: bool = False) -> list[str]:
        errs = super().self_check(exercise, verbose)
        if verbose and not errs:
            self.print_preview(self.run(exercise["solution"], exercise).get("result"))
        return errs
