"""Estrategia SQL: DuckDB em memoria sobre as tabelas mockadas (:mod:`studio.runners.sql_runner`)."""
from __future__ import annotations

from studio.engines.base import ExecutionEngine
from studio.runners import sql_runner


class SqlEngine(ExecutionEngine):
    """Executa e corrige SQL no DuckDB.

    A correcao compara o ultimo ``SELECT`` com o da solucao (modo ``result``) ou o estado das tabelas depois do script
    (modo ``state``). O setup do exercicio (DDL de tabelas auxiliares) aparece para o aluno.
    """

    name = "sql"
    required_fields = ("tables", "starter", "solution")
    shows_setup = True

    def run(self, code: str, exercise: dict | None = None) -> dict:
        return sql_runner.run(code, (exercise or {}).get("setup"))

    def check(self, code: str, exercise: dict) -> dict:
        return sql_runner.check(code, exercise["solution"], exercise.get("setup"), exercise.get("check"),
                                cache_key=exercise["id"])

    def warm(self, exercise: dict) -> None:
        """Calcula e guarda em cache o resultado da solucao de referencia.

        :param exercise: exercicio SQL.
        """
        try:
            self.check(exercise["solution"], exercise)
        except Exception:  # noqa: BLE001  (aquecimento e best-effort)
            pass

    def validate(self, exercise: dict) -> list[str]:
        errs = super().validate(exercise)
        cfg = exercise.get("check") or {}
        if cfg.get("mode") == "state" and not cfg.get("queries"):
            errs.append(f"{exercise.get('id', '?')}: check.mode=state exige check.queries")
        return errs

    def self_check(self, exercise: dict, verbose: bool = False) -> list[str]:
        """Alem da regra padrao, exige que a solucao rode e (no modo ``result``) devolva linhas.

        :param exercise: exercicio SQL.
        :param verbose: imprime as primeiras linhas do resultado da solucao.
        :returns: lista de problemas.
        """
        eid = exercise["id"]
        run = self.run(exercise["solution"], exercise)
        if not run["ok"]:
            return [f"{eid}: solucao falhou: {run['error']}"]
        errs = super().self_check(exercise, verbose)
        if verbose:
            self.print_preview(run.get("result")) if run.get("result") else print("    ", run.get("notice"))
        state_mode = (exercise.get("check") or {}).get("mode") == "state"
        if not state_mode and not (run.get("result") or {}).get("row_count"):
            errs.append(f"{eid}: a solucao retorna 0 linhas; o exercicio nao testa nada")
        return errs

    def run_example(self, code: str) -> str | None:
        """Exemplos SQL precisam terminar com um ``SELECT`` que devolve linhas.

        :param code: SQL do exemplo.
        :returns: ``None`` se rodou e devolveu linhas; senao, a mensagem de erro.
        """
        res = self.run(code)
        if not res["ok"]:
            return res.get("error")
        if not res.get("result") and not res.get("text"):
            return "o exemplo SQL deve terminar com um SELECT que retorna linhas"
        return None
