"""Normalizacao e comparacao de resultados tabulares (DuckDB e Spark usam a mesma regra)."""
from __future__ import annotations

import json
import math
from datetime import date, datetime, time, timedelta
from decimal import Decimal

TOL = 0.011  # numeros sao comparados com 2 casas de tolerancia


def display_value(v):
    """Valor pronto para JSON/tela (sem arredondar)."""
    if v is None or isinstance(v, (bool, int, str)):
        return v
    if isinstance(v, float):
        return None if math.isnan(v) else v
    if isinstance(v, Decimal):
        return float(v)
    if isinstance(v, datetime):
        return v.isoformat(sep=" ", timespec="seconds")
    if isinstance(v, (date, time)):
        return v.isoformat()
    if isinstance(v, timedelta):
        return str(v)
    if isinstance(v, (list, tuple)):
        return [display_value(x) for x in v]
    if isinstance(v, dict):
        return {str(k): display_value(x) for k, x in v.items()}
    if hasattr(v, "asDict"):  # pyspark Row aninhada
        return display_value(v.asDict(recursive=True))
    return str(v)


def key_value(v):
    """Valor canonico para comparacao: numeros viram float com 2 casas."""
    v = display_value(v)
    if isinstance(v, bool) or v is None or isinstance(v, str):
        return v
    if isinstance(v, (int, float)):
        r = round(float(v), 2)
        return 0.0 if r == 0 else r
    if isinstance(v, list):
        return [key_value(x) for x in v]
    if isinstance(v, dict):
        return {k: key_value(x) for k, x in sorted(v.items())}
    return v


def _sort_key(row) -> str:
    """Chave de ordenacao estavel para linhas ja normalizadas."""
    return json.dumps(row, default=str, sort_keys=True)


def _cell_eq(a, b) -> bool:
    """Igualdade de celulas com tolerancia :data:`TOL` para floats (inclusive dentro de listas)."""
    if isinstance(a, float) and isinstance(b, float):
        return abs(a - b) <= TOL
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_cell_eq(x, y) for x, y in zip(a, b))
    return a == b


def table(columns: list[str], rows: list, limit: int | None = None) -> dict:
    """Tabela pronta para JSON.

    :param columns: nomes das colunas.
    :param rows: linhas.
    :param limit: maximo de linhas exibidas (``row_count`` conta todas).
    :returns: ``columns``, ``rows`` e ``row_count``.
    """
    shown = rows if limit is None else rows[:limit]
    return {"columns": list(columns), "rows": [[display_value(v) for v in r] for r in shown], "row_count": len(rows)}


def compare(got_cols: list[str], got_rows: list, exp_cols: list[str], exp_rows: list,
            ordered: bool = False, label: str = "") -> dict:
    """Compara dois resultados. Nomes de coluna nao importam; quantidade e ordem das colunas sim."""
    prefix = f"{label}: " if label else ""
    out = {"passed": False, "expected": table(exp_cols, exp_rows, 8), "got": table(got_cols, got_rows, 8),
           "warnings": []}
    if len(got_cols) != len(exp_cols):
        out["reason"] = (f"{prefix}o resultado tem {len(got_cols)} coluna(s), o esperado tem {len(exp_cols)} "
                         f"({', '.join(exp_cols)}).")
        return out
    if len(got_rows) != len(exp_rows):
        out["reason"] = f"{prefix}o resultado tem {len(got_rows)} linha(s), o esperado tem {len(exp_rows)}."
        return out
    g = [[key_value(v) for v in r] for r in got_rows]
    e = [[key_value(v) for v in r] for r in exp_rows]
    if not ordered:
        g.sort(key=_sort_key)
        e.sort(key=_sort_key)
    for i, (a, b) in enumerate(zip(g, e)):
        for j, (x, y) in enumerate(zip(a, b)):
            if not _cell_eq(x, y):
                where = f"linha {i + 1}" + ("" if ordered else " (depois de ordenar)")
                out["reason"] = (f"{prefix}diferenca na {where}, coluna {j + 1} ({exp_cols[j]}): "
                                 f"esperado {json.dumps(y, default=str)}, veio {json.dumps(x, default=str)}.")
                out["diff"] = {"row": i, "col": j, "expected": b, "got": a}
                return out
    out["passed"] = True
    lower = [c.lower() for c in got_cols]
    if lower != [c.lower() for c in exp_cols]:
        out["warnings"].append("Os nomes das colunas diferem do enunciado (" + ", ".join(exp_cols) +
                               "). Nao reprova, mas numa entrevista use os nomes pedidos.")
    return out
