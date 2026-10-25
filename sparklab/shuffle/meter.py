"""Mede quanto uma query shuffla.

Os numeros vem da API REST da propria Spark UI (http://localhost:4040/api/v1/...), ou seja, sao os mesmos
que voce ve nas abas Stages e SQL / DataFrame:

  shuffle_write  bytes que os stages gravaram para o shuffle (comprimidos, como ficam no disco)
  exchanges      operadores Exchange (= shuffles) no plano FINAL, depois do AQE
  broadcasts     operadores BroadcastExchange (copia o lado pequeno para todos, sem shuffle)
  sorts          operadores Sort (o sort-merge join e a window ordenam cada particao)

Uso:
    m = measure(df, "minha query")     # executa df inteiro (write noop) e mede
    print(m); print(m.plan)            # resumo e plano fisico final
    compare(antes, depois, keys=["id"])  # mede os dois, mostra lado a lado e confere se o resultado e igual
    count_exchanges(df)                # so olha o plano, sem executar
"""
from __future__ import annotations

import itertools
import json
from contextlib import contextmanager
import re
import time
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Callable

from pyspark.sql import DataFrame
from pyspark.sql import functions as F

_seq = itertools.count(1)
# a UI e local: ignora proxies configurados no ambiente
_http = urllib.request.build_opener(urllib.request.ProxyHandler({}))
NUMERIC = ("tinyint", "smallint", "int", "bigint", "float", "double")


@dataclass
class Measure:
    label: str
    seconds: float
    shuffle_write: int = 0
    shuffle_read: int = 0
    spill: int = 0
    stages: int = 0
    exchanges: int | None = None  # None = sem plano SQL (ex.: RDD)
    broadcasts: int | None = None
    sorts: int | None = None
    nodes: list[str] = field(default_factory=list)
    plan: str = ""
    result: Any = None  # o que a funcao devolveu (so quando a acao e uma funcao)

    def __str__(self) -> str:
        plan = ("" if self.exchanges is None else
                f" | Exchange x{self.exchanges} | BroadcastExchange x{self.broadcasts} | Sort x{self.sorts}")
        shuffle = fmt_bytes(self.shuffle_write)
        return f"{self.label}: {self.seconds:.2f}s | shuffle {shuffle}{plan} | stages {self.stages}"


def show(v) -> str:
    return "-" if v is None else str(v)


def fmt_bytes(n: float) -> str:
    for unit in ("B", "KB", "MB"):
        if n < 1024:
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.2f} GB"


def _get(spark, path: str):
    sc = spark.sparkContext
    if not sc.uiWebUrl:
        raise RuntimeError("A Spark UI esta desligada (spark.ui.enabled=false): o medidor usa a API REST dela.")
    with _http.open(f"{sc.uiWebUrl}/api/v1/applications/{sc.applicationId}{path}", timeout=10) as r:
        return json.load(r)


def _wait(spark, tag: str, expect_sql: bool, timeout: float = 30.0):
    """A UI e atualizada de forma assincrona: espera os jobs (e a query SQL) com esta tag terminarem."""
    deadline = time.monotonic() + timeout
    while True:
        jobs = [j for j in _get(spark, "/jobs") if j.get("description") == tag]
        execs = [s for s in _get(spark, "/sql?details=false&planDescription=false&offset=0&length=100000")
                 if s.get("description") == tag] if expect_sql else []
        jobs_done = bool(jobs) and all(j["status"] in ("SUCCEEDED", "FAILED") for j in jobs)
        sql_done = not expect_sql or (bool(execs) and execs[-1]["status"] in ("COMPLETED", "FAILED"))
        if (jobs_done and sql_done) or time.monotonic() > deadline:
            return jobs, (execs[-1] if execs else None)
        time.sleep(0.1)


def final_plan(plan_description: str) -> str:
    """So a arvore do plano final (sem a secao 'Initial Plan' do AQE nem os detalhes numerados)."""
    tree = plan_description.split("\n\n\n")[0]
    if "== Final Plan ==" in tree:
        tree = tree.split("== Final Plan ==", 1)[1].split("+- == Initial Plan ==")[0]
    lines = [ln for ln in tree.splitlines() if ln.strip() and "== Physical Plan ==" not in ln]
    indent = min(len(ln) - len(ln.lstrip()) for ln in lines) if lines else 0
    return "\n".join(ln[indent:] for ln in lines)


def measure(action: DataFrame | Callable[[], Any], label: str) -> Measure:
    """Executa a query e mede o shuffle.

    DataFrame: executado inteiro com write.format("noop") - roda o plano todo, nao grava nada e nao traz
    linhas para o Python. Funcao: chamada como esta (para RDDs ou para um write de verdade).
    """
    is_df = isinstance(action, DataFrame)
    spark = action.sparkSession if is_df else _active_spark()
    sc = spark.sparkContext
    tag = f"shuffle-lab #{next(_seq)} | {label}"
    sc.setJobDescription(tag)  # vira o nome dos jobs e da query nas abas Jobs e SQL / DataFrame da UI
    t0 = time.perf_counter()
    try:
        if is_df:
            action.write.format("noop").mode("overwrite").save()
            result = None
        else:
            result = action()
    finally:
        seconds = time.perf_counter() - t0
        sc.setJobDescription(None)

    jobs, sql = _wait(spark, tag, expect_sql=is_df)
    m = Measure(label, seconds, result=result)
    for stage_id in sorted({s for j in jobs for s in j["stageIds"]}):
        for attempt in _get(spark, f"/stages/{stage_id}"):
            if attempt["status"] != "COMPLETE":  # SKIPPED = o shuffle ja existia e foi reaproveitado
                continue
            m.stages += 1
            m.shuffle_write += attempt["shuffleWriteBytes"]
            m.shuffle_read += attempt["shuffleReadBytes"]
            m.spill += attempt["diskBytesSpilled"]
    if sql is not None:
        detail = _get(spark, f"/sql/{sql['id']}?details=true&planDescription=true")
        m.nodes = [n["nodeName"] for n in detail["nodes"]]
        m.exchanges = m.nodes.count("Exchange")
        m.broadcasts = m.nodes.count("BroadcastExchange")
        m.sorts = m.nodes.count("Sort")
        m.plan = final_plan(detail["planDescription"])
    return m


def best_of(action, label: str, repeat: int = 1) -> Measure:
    """Mede `repeat` vezes e fica com a mais rapida (os bytes de shuffle nao mudam entre execucoes)."""
    runs = [measure(action, label) for _ in range(max(1, repeat))]
    return min(runs, key=lambda m: m.seconds)


def count_exchanges(df: DataFrame) -> dict[str, int]:
    """Conta shuffles no plano fisico planejado (antes do AQE), sem executar a query.

    O select("*") cria um plano novo: reflete a configuracao atual da sessao, mesmo que df ja tenha sido executado."""
    plan = df.select("*")._jdf.queryExecution().executedPlan().toString()
    return {
        "Exchange": len(re.findall(r"(?<![A-Za-z])Exchange ", plan)),
        "BroadcastExchange": plan.count("BroadcastExchange "),
    }


def diff_rows(a: DataFrame, b: DataFrame, keys: list[str], tol: float = 0.011) -> int:
    """Quantas linhas diferem entre a e b: full outer join pelas chaves, numeros com tolerancia."""
    if sorted(a.columns) != sorted(b.columns):
        raise ValueError(f"colunas diferentes: {a.columns} x {b.columns}")
    types = dict(a.dtypes)
    left = a.select(*[F.col(c).alias(c if c in keys else f"a_{c}") for c in a.columns], F.lit(1).alias("_a"))
    right = b.select(*[F.col(c).alias(c if c in keys else f"b_{c}") for c in b.columns], F.lit(1).alias("_b"))
    bad = F.col("_a").isNull() | F.col("_b").isNull()
    for c in a.columns:
        if c in keys:
            continue
        x, y = F.col(f"a_{c}"), F.col(f"b_{c}")
        if types[c] in NUMERIC or types[c].startswith("decimal"):
            differs = (F.when(x.isNull() & y.isNull(), False)
                       .when(x.isNull() | y.isNull(), True)
                       .otherwise(F.abs(x - y) > tol))
        else:
            differs = ~x.eqNullSafe(y)
        bad = bad | differs
    return left.join(right, keys, "full_outer").filter(bad).count()


@contextmanager
def described(spark, text: str):
    """Da nome aos jobs rodados dentro do bloco (aparece nas abas Jobs e SQL / DataFrame da UI)."""
    spark.sparkContext.setJobDescription(f"shuffle-lab | {text}")
    try:
        yield
    finally:
        spark.sparkContext.setJobDescription(None)


def same_result(a: DataFrame, b: DataFrame, keys: list[str]) -> str:
    with described(a.sparkSession, "conferindo se antes e depois dao o mesmo resultado"):
        n, bad = b.count(), diff_rows(a, b, keys)
    return f"mesmo resultado ({n:,} linhas)" if bad == 0 else f"DIFERENTE: {bad:,} linhas nao batem"


def _pct(before: float, after: float) -> str:
    if before == 0:
        return ""
    return f"{100 * (after - before) / before:+.0f}%"


def side_by_side(before: Measure, after: Measure) -> str:
    rows = [
        ("tempo", f"{before.seconds:.2f} s", f"{after.seconds:.2f} s", _pct(before.seconds, after.seconds)),
        ("shuffle (escrita)", fmt_bytes(before.shuffle_write), fmt_bytes(after.shuffle_write),
         _pct(before.shuffle_write, after.shuffle_write)),
        ("Exchange (shuffles)", show(before.exchanges), show(after.exchanges), ""),
        ("BroadcastExchange", show(before.broadcasts), show(after.broadcasts), ""),
        ("Sort", show(before.sorts), show(after.sorts), ""),
        ("stages executados", before.stages, after.stages, ""),
    ]
    if before.spill or after.spill:
        rows.append(("spill em disco", fmt_bytes(before.spill), fmt_bytes(after.spill), ""))
    lines = [f"{'':<22}{'antes':>12}{'depois':>12}"]
    lines += [f"{name:<22}{str(b):>12}{str(a):>12}  {d}".rstrip() for name, b, a, d in rows]
    return "\n".join(lines)


def compare(before: DataFrame, after: DataFrame, keys: list[str] | None = None, label: str = "",
            show_plans: bool = False, repeat: int = 1) -> tuple[Measure, Measure]:
    """Mede as duas versoes, imprime lado a lado e (com keys) confere se o resultado e o mesmo."""
    mb = best_of(before, f"{label} - antes".strip(" -"), repeat)
    ma = best_of(after, f"{label} - depois".strip(" -"), repeat)
    if show_plans:
        print(f"--- plano final ANTES ---\n{mb.plan}\n\n--- plano final DEPOIS ---\n{ma.plan}\n")
    print(side_by_side(mb, ma))
    if keys:
        print(same_result(before, after, keys))
    return mb, ma


def _active_spark():
    from pyspark.sql import SparkSession
    return SparkSession.getActiveSession() or SparkSession.builder.getOrCreate()
