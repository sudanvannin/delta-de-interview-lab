"""Correcao automatica dos exercicios.

Cada exercicio e registrado nas solucoes (sparklab/solutions/mXX.py) com o decorator @exercise:

    @exercise("m02.ex1", hint="Use groupBy + agg")
    def _(spark):
        return <DataFrame ou valor esperado>

    @exercise("m04.ex2", kind="validate")
    def _(spark, answer):
        return [lista de mensagens de erro]  # vazia = passou

No notebook o aluno chama check("m02.ex1", meu_df).
"""
from __future__ import annotations

import importlib
import inspect
import math
import pkgutil
from dataclasses import dataclass, field
from typing import Any, Callable

from sparklab import progress

_REGISTRY: dict[str, "Exercise"] = {}
_LOADED = False


@dataclass
class Exercise:
    id: str
    fn: Callable
    kind: str = "df"            # df | value | validate
    hint: str = ""
    ordered: bool = False        # df: a ordem das linhas importa?
    check_types: bool = True     # df: comparar tipos das colunas?
    tolerance: float = 0.01      # df/value: tolerancia para floats
    extra: list[Callable] = field(default_factory=list)  # validadores adicionais (spark, answer) -> [erros]


def exercise(ex_id: str, kind: str = "df", hint: str = "", ordered: bool = False,
             check_types: bool = True, tolerance: float = 0.01, also: list[Callable] | None = None):
    def deco(fn):
        _REGISTRY[ex_id] = Exercise(ex_id, fn, kind, hint, ordered, check_types, tolerance, also or [])
        return fn
    return deco


def _load_all() -> None:
    global _LOADED
    if _LOADED:
        return
    import sparklab.solutions as pkg
    for m in pkgutil.iter_modules(pkg.__path__):
        importlib.import_module(f"sparklab.solutions.{m.name}")
    _LOADED = True


def get(ex_id: str) -> Exercise:
    _load_all()
    if ex_id not in _REGISTRY:
        raise KeyError(f"Exercicio '{ex_id}' nao existe.")
    return _REGISTRY[ex_id]


def all_ids() -> list[str]:
    _load_all()
    return sorted(_REGISTRY)


# ---------------------------------------------------------------- comparacao

def _norm(v: Any, tol: float) -> Any:
    if isinstance(v, float):
        if math.isnan(v):
            return "NaN"
        digits = max(0, round(-math.log10(tol))) if tol > 0 else 10
        return round(v, digits)
    if isinstance(v, (list, tuple)):
        return tuple(_norm(x, tol) for x in v)
    if isinstance(v, dict):
        return tuple(sorted((k, _norm(x, tol)) for k, x in v.items()))
    if hasattr(v, "asDict"):
        return _norm(tuple(v), tol)
    if hasattr(v, "__float__") and type(v).__name__ == "Decimal":
        return _norm(float(v), tol)
    return v


def _sort_key(row: tuple):
    return tuple((x is None, str(type(x)), x if x is not None else 0) for x in row)


def _compare_df(ex: Exercise, answer, expected) -> list[str]:
    from pyspark.sql import DataFrame

    if not isinstance(answer, DataFrame):
        return [f"Esperava um DataFrame, recebi {type(answer).__name__}."]
    errors = []
    exp_cols = [(f.name.lower(), f.dataType.simpleString()) for f in expected.schema.fields]
    ans_cols = [(f.name.lower(), f.dataType.simpleString()) for f in answer.schema.fields]
    exp_names, ans_names = [c for c, _ in exp_cols], [c for c, _ in ans_cols]

    missing = [c for c in exp_names if c not in ans_names]
    extra = [c for c in ans_names if c not in exp_names]
    if missing:
        errors.append(f"Colunas faltando: {missing}")
    if extra:
        errors.append(f"Colunas a mais: {extra}")
    if errors:
        errors.append(f"Esperado: {exp_names}")
        return errors

    if ex.check_types:
        ans_types = dict(ans_cols)
        wrong = [f"{c}: esperado {t}, veio {ans_types[c]}" for c, t in exp_cols if ans_types[c] != t]
        if wrong:
            errors.append("Tipos diferentes -> " + "; ".join(wrong))

    # alinha a ordem das colunas com a esperada (case-insensitive)
    col_map = {f.name.lower(): f.name for f in answer.schema.fields}
    answer = answer.select(*[col_map[c] for c in exp_names])

    exp_rows = [_norm(tuple(r), ex.tolerance) for r in expected.collect()]
    ans_rows = [_norm(tuple(r), ex.tolerance) for r in answer.collect()]
    if len(exp_rows) != len(ans_rows):
        errors.append(f"Numero de linhas: esperado {len(exp_rows)}, veio {len(ans_rows)}.")
    if not ex.ordered:
        exp_rows, ans_rows = sorted(exp_rows, key=_sort_key), sorted(ans_rows, key=_sort_key)
        if exp_rows != ans_rows:
            from collections import Counter
            ce, ca = Counter(exp_rows), Counter(ans_rows)
            falta = list((ce - ca).elements())[:5]
            sobra = list((ca - ce).elements())[:5]
            errors.append("Dados diferentes.")
            if falta:
                errors.append(f"  Exemplos de linhas esperadas que faltam: {falta}")
            if sobra:
                errors.append(f"  Exemplos de linhas que nao deveriam estar: {sobra}")
    else:
        for i, (e, a) in enumerate(zip(exp_rows, ans_rows)):
            if e != a:
                errors.append(f"Linha {i} diferente (ordem importa): esperado {e}, veio {a}")
                break
    return errors


def _compare_value(ex: Exercise, answer, expected) -> list[str]:
    if _norm(answer, ex.tolerance) != _norm(expected, ex.tolerance):
        return [f"Valor esperado: {expected!r}, veio: {answer!r}"]
    return []


# ---------------------------------------------------------------- API publica

def check(ex_id: str, answer: Any, spark=None) -> bool:
    """Corrige a resposta do exercicio e registra o progresso."""
    from sparklab.session import get_spark

    ex = get(ex_id)
    spark = spark or get_spark()
    try:
        if ex.kind == "validate":
            errors = list(ex.fn(spark, answer) or [])
        else:
            expected = ex.fn(spark)
            errors = (_compare_df if ex.kind == "df" else _compare_value)(ex, answer, expected)
        for extra in ex.extra:
            errors += list(extra(spark, answer) or [])
    except Exception as e:  # erro ao avaliar a resposta do aluno
        errors = [f"Erro ao avaliar: {type(e).__name__}: {str(e).splitlines()[0][:300]}"]

    passed = not errors
    progress.record_attempt(ex_id, passed, "\n".join(errors))
    if passed:
        print(f"[OK] {ex_id} correto!")
    else:
        print(f"[X] {ex_id} ainda nao:")
        for e in errors:
            print("   ", e)
        if ex.hint:
            print(f"    (dica disponivel: hint('{ex_id}'))")
    return passed


def hint(ex_id: str) -> None:
    ex = get(ex_id)
    print(ex.hint or "Sem dica para este exercicio.")


def solution(ex_id: str) -> None:
    """Mostra a solucao de referencia (e registra que foi vista)."""
    ex = get(ex_id)
    progress.record_solution_seen(ex_id)
    src = inspect.getsource(ex.fn)
    body = src.split("\n", 1)[1] if src.lstrip().startswith("@") else src
    print(body)
