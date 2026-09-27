"""Executa SQL no DuckDB. Cada execucao abre uma conexao nova em memoria, com as tabelas mockadas
anexadas em modo leitura e expostas como views: o aluno pode criar/alterar tabelas sem estragar nada."""
from __future__ import annotations

import threading
import time

import duckdb

from studio.datagen import TABLES
from studio.paths import DUCKDB_FILE
from studio.runners.common import compare, table

DISPLAY_LIMIT = 500
MAX_ROWS = 200_000
ROW_TYPES = {"SELECT", "EXPLAIN", "PRAGMA", "CALL", "RELATION"}


class SqlError(Exception):
    pass


def connect() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect(":memory:")
    con.execute(f"ATTACH '{DUCKDB_FILE.as_posix()}' AS src (READ_ONLY)")
    for name in TABLES:
        con.execute(f"CREATE VIEW {name} AS SELECT * FROM src.{name}")
    return con


def _clean_error(e: Exception) -> str:
    msg = str(e).strip()
    return msg.replace("src.", "")


def exec_script(con, sql: str, what: str = "") -> tuple[list[str], list, str] | None:
    """Executa todos os comandos; devolve (colunas, linhas, tipo) do ultimo comando que retorna linhas."""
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


def _with_timeout(con, seconds: float):
    timer = threading.Timer(seconds, con.interrupt)
    timer.daemon = True
    timer.start()
    return timer


def run(code: str, setup: str | None = None, timeout: float = 20) -> dict:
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


_ref_cache: dict[tuple, list] = {}


def _state(con, script: str, runs: int, queries: list[str], what: str):
    for _ in range(runs):
        exec_script(con, script, what)
    outs = []
    for q in queries:
        last = exec_script(con, q, "consulta de verificacao: ")
        outs.append((last[0], last[1]) if last else ([], []))
    return outs


def _reference(key: tuple, solution: str, setup: str | None, cfg: dict):
    if key in _ref_cache:
        return _ref_cache[key]
    con = connect()
    try:
        if setup:
            exec_script(con, setup, "setup: ")
        if cfg.get("mode") == "state":
            res = _state(con, solution, int(cfg.get("runs", 1)), cfg["queries"], "solucao de referencia: ")
        else:
            last = exec_script(con, solution, "solucao de referencia: ")
            res = [(last[0], last[1])]
    finally:
        con.close()
    _ref_cache[key] = res
    return res


def check(code: str, solution: str, setup: str | None = None, cfg: dict | None = None,
          timeout: float = 25, cache_key: str = "") -> dict:
    cfg = cfg or {}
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
        if cfg.get("mode") == "state":
            runs = int(cfg.get("runs", 1))
            got = _state(con, code, runs, cfg["queries"], "")
        else:
            last = exec_script(con, code)
            if last is None:
                return {"passed": False, "reason": "Seu codigo nao retornou linhas. Termine com um SELECT.",
                        "ms": _ms(t0)}
            got = [(last[0], last[1])]
    except SqlError as e:
        msg = str(e)
        if cfg.get("mode") == "state" and "consulta de verificacao" in msg:
            msg += " (a tabela pedida foi criada com esse nome e essas colunas?)"
        return {"passed": False, "reason": msg, "ms": _ms(t0)}
    finally:
        timer.cancel()
        con.close()
    ordered = bool(cfg.get("ordered"))
    labels = cfg.get("labels") or []
    for i, ((gc, gr), (ec, er)) in enumerate(zip(got, expected)):
        label = labels[i] if i < len(labels) else (f"verificacao {i + 1}" if len(expected) > 1 else "")
        res = compare(gc, gr, ec, er, ordered=ordered, label=label)
        if not res["passed"]:
            res["ms"] = _ms(t0)
            if cfg.get("mode") == "state" and cfg.get("runs", 1) > 1:
                res["reason"] += f" (o script roda {cfg['runs']}x para testar idempotencia)"
            return res
    res["ms"] = _ms(t0)
    return res


def schema() -> dict:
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
    return int((time.perf_counter() - t0) * 1000)
