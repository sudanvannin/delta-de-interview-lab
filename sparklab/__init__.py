"""Spark Lab - plataforma pessoal de aprendizado de Spark."""
from sparklab.paths import ROOT, DATA, RAW, LAKE, CHECKPOINTS, STREAM_IN
from sparklab.session import get_spark
from sparklab.check import check, hint, solution

__all__ = [
    "ROOT", "DATA", "RAW", "LAKE", "CHECKPOINTS", "STREAM_IN",
    "get_spark", "check", "hint", "solution",
]
