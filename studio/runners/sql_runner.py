"""Executa SQL no DuckDB.

Cada execucao abre uma conexao nova em memoria, com as tabelas mockadas anexadas em modo leitura e expostas como
views: o aluno pode criar e alterar tabelas sem estragar nada.

A correcao segue o padrao Strategy: o campo ``check.mode`` do exercicio escolhe um :class:`CheckMode`, que sabe
quais saidas coletar de um script e como explicar uma falha. A comparacao das saidas e sempre a de
:func:`studio.runners.common.compare`.
"""
from __future__ import annotations

import threading
import time
from abc import ABC, abstractmethod
from typing import ClassVar

import duckdb

from studio.datagen import TABLES
from studio.paths import DUCKDB_FILE
from studio.runners.common import compare, table

DISPLAY_LIMIT = 500
MAX_ROWS = 200_000
ROW_TYPES = {"SELECT", "EXPLAIN", "PRAGMA", "CALL", "RELATION"}

#: Uma saida comparavel: ``(colunas, linhas)``.
Output = tuple[list[str], list]


class SqlError(Exception):
    """Erro de execucao ja formatado para o aluno."""


def connect() -> duckdb.DuckDBPyConnection:
    """Abre um DuckDB em memoria com as tabelas mockadas como views somente leitura.

    :returns: conexao nova; quem abre fecha.
    """
    con = duckdb.connect(":memory:")
    con.execute(f"ATTACH '{DUCKDB_FILE.as_posix()}' AS src (READ_ONLY)")
    for name in TABLES:
        con.execute(f"CREATE VIEW {name} AS SELECT * FROM src.{name}")
    return con


def _clean_error(e: Exception) -> str:
    """Mensagem do DuckDB sem o prefixo interno ``src.``."""
    return str(e).strip().replace("src.", "")


def exec_script(con, sql: str, what: str = "") -> tuple[list[str], list, str] | None:
    """Executa todos os comandos de um script.

    :param con: conexao DuckDB.
    :param sql: script com um ou mais comandos.
    :param what: prefixo das mensagens de erro (ex.: ``"setup do exercicio: "``).
    :returns: ``(colunas, linhas, tipo)`` do ultimo comando que retorna linhas, ou ``None``.
    :raises SqlError: erro de sintaxe, de execucao ou tempo esgotado.
    """
    try:
        stmts = duckdb.extract_statements(sql)
    except duckdb.Error as e:
        raise SqlError(f"{what}Erro de sintaxe: {_clean_error(e)}") from None
    last = None
    for i, st in enumerate(stmts, 1):
        try:
            cur = con.execute(st)
        except duckdb.InterruptException:
            raise SqlError("Tempo esgotado: a consulta foi interrompida (produto cartesiano ou join sem condicao?).") \
                from None
        except duckdb.Error as e:
            where = f"comando {i} de {len(stmts)}: " if len(stmts) > 1 else ""
            raise SqlError(f"{what}Erro no {where}{_clean_error(e)}") from None
        kind = st.type.name
        if kind in ROW_TYPES and con.description:
            cols = [d[0] for d in con.description]
            rows = cur.fetchmany(MAX_ROWS + 1)
            last = (cols, rows, kind)
    return last


def _with_timeout(con, seconds: float) -> threading.Timer:
    """Agenda ``con.interrupt()`` depois de ``seconds``; cancele o timer ao terminar."""
    timer = threading.Timer(seconds, con.interrupt)
    timer.daemon = True
    timer.start()
    return timer


def run(code: str, setup: str | None = None, timeout: float = 20) -> dict:
    """Executa o SQL do aluno e devolve o ultimo resultado para exibicao.

    :param code: script do aluno.
    :param setup: script do exercicio que roda antes (tabelas auxiliares).
    :param timeout: segundos ate interromper.
    :returns: ``ok`` e ``result`` (tabela), ``text`` (EXPLAIN), ``notice`` ou ``error``; sempre ``ms``.
    """
    t0 = time.perf_counter()
    con = connect()
    timer = _with_timeout(con, timeout)
    try:
        if setup:
            exec_script(con, setup, "setup do exercicio: ")
        last = exec_script(con, code)
    except SqlError as e:
        return {"ok": False, "error": str(e), "ms": _ms(t0)}
    finally:
        timer.cancel()
        con.close()
    out = {"ok": True, "ms": _ms(t0)}
    if last is None:
        out["notice"] = "Comandos executados. Nenhum deles retorna linhas; termine com um SELECT para ver o resultado."
        return out
    cols, rows, kind = last
    if kind == "EXPLAIN":
        out["text"] = "\n".join(str(r[-1]) for r in rows)
        return out
    out["result"] = table(cols, rows, DISPLAY_LIMIT)
    if len(rows) > MAX_ROWS:
        out["notice"] = f"Mais de {MAX_ROWS:,} linhas; mostrando as primeiras {DISPLAY_LIMIT}."
    return out


# ------------------------------------------------------------------ modos de correcao (Strategy)
class CheckMode(ABC):
    """Estrategia de correcao: o que comparar depois de rodar um script.

    :cvar name: valor de ``check.mode`` no conteudo.
    """

    name: ClassVar[str]

    @abstractmethod
    def collect(self, con, script: str, cfg: dict, what: str) -> list[Output]:
        """Roda o script e devolve as saidas a comparar, na ordem.

        :param con: conexao ja com o setup aplicado.
        :param script: codigo do aluno ou da solucao.
        :param cfg: bloco ``check`` do exercicio.
        :param what: prefixo das mensagens de erro.
        :returns: lista de saidas ``(colunas, linhas)``.
        :raises SqlError: se o script ou a verificacao falharem.
        """

    def explain_error(self, message: str, cfg: dict) -> str:
        """Acrescenta contexto a um erro de execucao do aluno. Padrao: mensagem inalterada.

        :param message: erro original.
        :param cfg: bloco ``check``.
        :returns: mensagem para o aluno.
        """
        return message

    def explain_mismatch(self, reason: str, cfg: dict) -> str:
        """Acrescenta contexto a uma diferenca de resultado. Padrao: motivo inalterado.

        :param reason: motivo vindo de :func:`~studio.runners.common.compare`.
        :param cfg: bloco ``check``.
        :returns: motivo para o aluno.
        """
        return reason


class ResultMode(CheckMode):
    """Compara o ultimo comando que retorna linhas (normalmente o ``SELECT`` final)."""

    name = "result"

    def collect(self, con, script: str, cfg: dict, what: str) -> list[Output]:
        last = exec_script(con, script, what)
        if last is None:
            raise SqlError(f"{what}Seu codigo nao retornou linhas. Termine com um SELECT.")
        return [(last[0], last[1])]


class StateMode(CheckMode):
    """Roda o script ``runs`` vezes e compara o resultado das consultas de verificacao (ETL, modelagem).

    Com ``runs: 2`` o exercicio prova idempotencia: rodar de novo nao pode duplicar nem perder linhas.
    """

    name = "state"

    @staticmethod
    def runs(cfg: dict) -> int:
        """Quantas vezes o script roda.

        :param cfg: bloco ``check``.
        :returns: ``check.runs`` (padrao 1).
        """
        return int(cfg.get("runs", 1))

    def collect(self, con, script: str, cfg: dict, what: str) -> list[Output]:
        for _ in range(self.runs(cfg)):
            exec_script(con, script, what)
        outs = []
        for q in cfg["queries"]:
            last = exec_script(con, q, "consulta de verificacao: ")
            outs.append((last[0], last[1]) if last else ([], []))
        return outs

    def explain_error(self, message: str, cfg: dict) -> str:
        if "consulta de verificacao" in message:
            return message + " (a tabela pedida foi criada com esse nome e essas colunas?)"
        return message

    def explain_mismatch(self, reason: str, cfg: dict) -> str:
        if self.runs(cfg) > 1:
            return reason + f" (o script roda {self.runs(cfg)}x para testar idempotencia)"
        return reason


CHECK_MODES: dict[str, CheckMode] = {m.name: m for m in (ResultMode(), StateMode())}


def mode_for(cfg: dict) -> CheckMode:
    """Estrategia de correcao do exercicio.

    :param cfg: bloco ``check`` (``mode`` ausente vale ``result``).
    :returns: o :class:`CheckMode` correspondente.
    :raises KeyError: se o modo nao existe.
    """
    return CHECK_MODES[cfg.get("mode", "result")]


# ------------------------------------------------------------------ correcao
_ref_cache: dict[tuple, list[Output]] = {}


def _reference(key: tuple, solution: str, setup: str | None, cfg: dict) -> list[Output]:
    """Saidas da solucao de referencia, calculadas uma vez por exercicio.

    :param key: chave do cache (exercicio, solucao, setup e configuracao).
    :param solution: script de referencia.
    :param setup: setup do exercicio.
    :param cfg: bloco ``check``.
    :returns: saidas esperadas.
    :raises SqlError: se a propria referencia falhar.
    """
    if key not in _ref_cache:
        con = connect()
        try:
            if setup:
                exec_script(con, setup, "setup: ")
            _ref_cache[key] = mode_for(cfg).collect(con, solution, cfg, "solucao de referencia: ")
        finally:
            con.close()
    return _ref_cache[key]


def check(code: str, solution: str, setup: str | None = None, cfg: dict | None = None,
          timeout: float = 25, cache_key: str = "") -> dict:
    """Corrige o SQL do aluno comparando suas saidas com as da referencia.

    :param code: script do aluno.
    :param solution: script de referencia.
    :param setup: setup do exercicio.
    :param cfg: bloco ``check`` (``mode``, ``ordered``, ``queries``, ``runs``, ``labels``).
    :param timeout: segundos ate interromper o script do aluno.
    :param cache_key: id do exercicio, para o cache da referencia.
    :returns: ``passed``, ``reason`` e, quando compara, ``expected``/``got``/``diff``; sempre ``ms``.
    """
    cfg = cfg or {}
    mode = mode_for(cfg)
    t0 = time.perf_counter()
    try:
        expected = _reference((cache_key, solution, setup, repr(cfg)), solution, setup, cfg)
    except SqlError as e:
        return {"passed": False, "reason": f"Falha interna na solucao de referencia: {e}", "ms": _ms(t0)}
    con = connect()
    timer = _with_timeout(con, timeout)
    try:
        if setup:
            exec_script(con, setup, "setup do exercicio: ")
        got = mode.collect(con, code, cfg, "")
    except SqlError as e:
        return {"passed": False, "reason": mode.explain_error(str(e), cfg), "ms": _ms(t0)}
    finally:
        timer.cancel()
        con.close()
    labels = cfg.get("labels") or []
    res: dict = {"passed": True}
    for i, ((gc, gr), (ec, er)) in enumerate(zip(got, expected)):
        label = labels[i] if i < len(labels) else (f"verificacao {i + 1}" if len(expected) > 1 else "")
        res = compare(gc, gr, ec, er, ordered=bool(cfg.get("ordered")), label=label)
        if not res["passed"]:
            res["reason"] = mode.explain_mismatch(res["reason"], cfg)
            break
    res["ms"] = _ms(t0)
    return res


# ------------------------------------------------------------------ catalogo de dados
def schema() -> dict:
    """Descricao das tabelas mockadas para a interface.

    :returns: por tabela: dominio, descricao, numero de linhas e colunas com tipo.
    """
    con = connect()
    try:
        out = {}
        for name, (domain, desc, cols) in TABLES.items():
            n = con.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0]
            out[name] = {"domain": domain, "description": desc, "rows": n,
                         "columns": [{"name": c, "type": t} for c, t in cols]}
        return out
    finally:
        con.close()


def sample(name: str, limit: int = 50) -> dict:
    """Primeiras linhas de uma tabela mockada.

    :param name: nome da tabela.
    :param limit: numero de linhas.
    :returns: tabela no formato de :func:`~studio.runners.common.table`.
    :raises KeyError: se a tabela nao existe.
    """
    if name not in TABLES:
        raise KeyError(name)
    con = connect()
    try:
        cur = con.execute(f"SELECT * FROM {name} LIMIT {int(limit)}")
        cols = [d[0] for d in con.description]
        return table(cols, cur.fetchall())
    finally:
        con.close()


def _ms(t0: float) -> int:
    """Milissegundos desde ``t0`` (``time.perf_counter``)."""
    return int((time.perf_counter() - t0) * 1000)
