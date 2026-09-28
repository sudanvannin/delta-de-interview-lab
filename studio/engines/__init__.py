"""Motores de execucao do delta (padrao Strategy).

Uso::

    from studio import engines

    engine = engines.get(exercise["engine"])
    result = engine.check(code, exercise)

Motores registrados: :class:`SqlEngine`, :class:`PythonEngine`, :class:`SparkEngine` e :class:`TextEngine`.
"""
from __future__ import annotations

from studio.engines.base import EngineError, ExecutionEngine
from studio.engines.python import PythonEngine
from studio.engines.registry import all_engines, get, names, register, runnable_names
from studio.engines.spark import SparkEngine
from studio.engines.sql import SqlEngine
from studio.engines.text import TextEngine

for _engine in (SqlEngine(), PythonEngine(), SparkEngine(), TextEngine()):
    register(_engine)

__all__ = ["EngineError", "ExecutionEngine", "PythonEngine", "SparkEngine", "SqlEngine", "TextEngine",
           "all_engines", "get", "names", "register", "runnable_names"]
