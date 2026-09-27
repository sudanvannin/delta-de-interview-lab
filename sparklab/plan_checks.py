"""Inspecao do plano fisico de um DataFrame, para exercicios de performance."""
from __future__ import annotations


def physical_plan(df, final: bool = True) -> str:
    """Plano fisico como string. Com AQE, final=True executa a query para obter o plano final."""
    qe = df._jdf.queryExecution()
    if final:
        df._jdf.queryExecution().executedPlan().execute()  # forca a execucao para o AQE finalizar
        return qe.executedPlan().toString()
    return qe.sparkPlan().toString()


def count_op(df, op: str, final: bool = False) -> int:
    return physical_plan(df, final).count(op)


def require(df, op: str, final: bool = False) -> list[str]:
    plan = physical_plan(df, final)
    return [] if op in plan else [f"O plano fisico deveria conter {op}. Confira com df.explain()."]


def forbid(df, op: str, final: bool = False) -> list[str]:
    plan = physical_plan(df, final)
    return [f"O plano fisico nao deveria conter {op}. Confira com df.explain()."] if op in plan else []


def num_partitions(df) -> int:
    return df.rdd.getNumPartitions()
