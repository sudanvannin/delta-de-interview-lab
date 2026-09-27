"""Helpers para o modulo de Structured Streaming."""
from __future__ import annotations

import shutil
import threading
import time

from sparklab.paths import CHECKPOINTS, DATA, LAKE, STREAM_IN
from sparklab.tables import SCHEMAS

LIVE_IN = DATA / "stream_live"


def reset(name: str) -> tuple[str, str]:
    """Apaga checkpoint e saida Delta de um exercicio. Retorna (checkpoint, output_path)."""
    ckpt, out = CHECKPOINTS / name, LAKE / name
    shutil.rmtree(ckpt, ignore_errors=True)
    shutil.rmtree(out, ignore_errors=True)
    return str(ckpt), str(out)


def read_events_stream(spark, path=STREAM_IN, max_files_per_trigger: int = 1):
    """Stream de eventos JSON (schema explicito e obrigatorio em streaming de arquivos)."""
    return (
        spark.readStream.schema(SCHEMAS["events"])
        .option("maxFilesPerTrigger", max_files_per_trigger)
        .json(str(path))
    )


def start_live_feed(interval_s: float = 5.0) -> threading.Thread:
    """Copia os lotes de data/stream_in para data/stream_live um a um, simulando dados chegando.

    Use read_events_stream(spark, LIVE_IN) para consumir e acompanhe na Spark UI (aba Structured Streaming).
    """
    shutil.rmtree(LIVE_IN, ignore_errors=True)
    LIVE_IN.mkdir(parents=True)

    def run():
        for f in sorted(STREAM_IN.glob("*.json")):
            shutil.copy(f, LIVE_IN / f.name)
            time.sleep(interval_s)

    t = threading.Thread(target=run, daemon=True)
    t.start()
    return t
