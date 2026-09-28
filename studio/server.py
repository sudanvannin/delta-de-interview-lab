"""App web do delta: monta o FastAPI com os routers de :mod:`studio.api`.

Rode com::

    .venv\\Scripts\\python.exe -m uvicorn studio.server:app --port 8000
"""
from __future__ import annotations

import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from studio import content, datagen, engines, store
from studio.api import ROUTERS
from studio.api.deps import STATE, catalog
from studio.engines import EngineError
from studio.paths import STATIC
from studio.runners import sql_runner


def _warm_engines(stop: threading.Event) -> None:
    """Aquece em segundo plano os caches de correcao dos motores leves (a primeira verificacao fica instantanea).

    :param stop: sinal de desligamento; o aquecimento para no proximo exercicio para o servidor encerrar sem deixar
        uma consulta do DuckDB rodando enquanto o Python finaliza (isso aborta o processo).
    """
    for ex in list(catalog().exercises.values()):
        if stop.is_set():
            return
        engine = engines.get(ex["engine"])
        if not engine.heavy:
            engine.warm(ex)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Gera os dados mockados, faz o backup diario do progresso, carrega o conteudo e liga os motores; desliga os
    motores ao sair.

    Motores ``heavy`` (Spark) so ligam sozinhos com a configuracao ``auto_spark`` ativa.
    """
    datagen.build()
    store.backup()
    STATE["catalog"] = content.load()
    STATE["schema"] = sql_runner.schema()
    auto_heavy = store.get_setting("auto_spark", "1") == "1"
    for engine in engines.all_engines():
        if auto_heavy or not engine.heavy:
            engine.start()
    stop = threading.Event()
    warm = threading.Thread(target=_warm_engines, args=(stop,), daemon=True, name="warm-engines")
    warm.start()
    yield
    stop.set()
    warm.join(timeout=30)
    for engine in engines.all_engines():
        engine.stop()


def create_app() -> FastAPI:
    """Cria o app: arquivos estaticos, tratamento de :class:`~studio.engines.EngineError`, cache e routers.

    :returns: app FastAPI pronto para o uvicorn.
    """
    application = FastAPI(title="delta", lifespan=lifespan)
    application.mount("/static", StaticFiles(directory=STATIC), name="static")

    @application.exception_handler(EngineError)
    async def engine_error(_request, exc: EngineError):
        """Operacao nao suportada pelo motor (ex.: executar texto) vira HTTP 400 com a mensagem."""
        return JSONResponse({"detail": str(exc)}, status_code=400)

    @application.middleware("http")
    async def no_stale_assets(request, call_next):
        """Sempre revalida HTML/JS/CSS: depois de uma atualizacao o navegador nao fica com versao velha."""
        response = await call_next(request)
        if request.url.path == "/" or request.url.path.startswith("/static/"):
            response.headers["Cache-Control"] = "no-cache"
        return response

    for router in ROUTERS:
        application.include_router(router)
    return application


app = create_app()
