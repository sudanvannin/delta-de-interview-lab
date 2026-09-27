"""Rotas de sistema: pagina inicial, bootstrap da interface, status dos motores, recarga de conteudo, dados e
configuracoes."""
from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Body, HTTPException
from fastapi.responses import FileResponse, JSONResponse

from studio import content, engines, planner, store
from studio.api.deps import STATE, catalog, index_entry, port_open, render, schema
from studio.paths import STATIC
from studio.runners import sql_runner

router = APIRouter()


@router.get("/")
def index():
    """Pagina unica da interface."""
    return FileResponse(STATIC / "index.html")


@router.get("/api/bootstrap")
def bootstrap(lang: str = "en"):
    """Tudo o que a interface precisa ao abrir: trilhas, indice de exercicios, decks, schema, simulados, estudo."""
    cat, st = catalog(), store.status()
    tracks = []
    for t in content.TRACKS:
        exs = cat.by_track(t["id"])
        tracks.append({**t, "total": len(exs), "done": sum(1 for e in exs if st.get(e["id"], {}).get("passed"))})
    return {
        "tracks": tracks,
        "exercises": [index_entry(e, st, lang) for t in content.TRACK_IDS for e in cat.by_track(t)],
        "i18n": {"pt_exercises": len(cat.pt_exercises), "pt_questions": len(cat.pt_questions)},
        "decks": [{"id": d["id"], "title": d["title"], "count": len(d.get("questions") or [])} for d in cat.theory],
        "schema": schema(),
        "mocks": cat.mocks,
        "content_errors": cat.errors,
        "study": {"read": len(set(store.guide_reads()) & set(cat.guides)), "total": len(cat.guides)},
        "settings": {"start_date": planner.start_date().isoformat(),
                     "auto_spark": store.get_setting("auto_spark", "1") == "1"},
    }


@router.get("/api/status")
def status():
    """Estado dos runtimes para a barra de status (Spark, JupyterLab, DuckDB)."""
    return {"spark": engines.get("spark").status(), "jupyter": port_open(8888), "duckdb": True}


@router.post("/api/spark/start")
def spark_start():
    """Liga o worker Spark sob demanda (quando ``auto_spark`` esta desligado ou o worker caiu)."""
    spark = engines.get("spark")
    spark.start()
    return spark.status()


@router.post("/api/reload")
def reload_content():
    """Recarrega o conteudo do disco sem reiniciar o servidor."""
    STATE["catalog"] = content.load()
    render.cache_clear()
    return {"errors": catalog().errors, "exercises": len(catalog().exercises)}


@router.put("/api/settings")
def settings(body: dict = Body(...)):
    """Altera a data de inicio do plano (regera o plano de hoje) e o auto-start do Spark."""
    if "start_date" in body:
        date.fromisoformat(body["start_date"])
        store.set_setting("start_date", body["start_date"])
        store.reset_plan(store.today())
    if "auto_spark" in body:
        store.set_setting("auto_spark", "1" if body["auto_spark"] else "0")
    return {"ok": True}


# ------------------------------------------------------------------ progresso do aluno (backup, exportacao)
@router.get("/api/storage")
def storage():
    """Onde o progresso fica, versao do schema e backups diarios existentes."""
    backups = sorted(p.name for p in store.backup_dir().glob("onsite-*.db")) if store.backup_dir().exists() else []
    return {"path": str(store.STORE_DB), "schema_version": store.schema_version(), "backups": backups,
            "backup_dir": str(store.backup_dir())}


@router.get("/api/export")
def export_progress():
    """Baixa todo o progresso em JSON (``delta-progresso-AAAA-MM-DD.json``)."""
    return JSONResponse(store.export_data(), headers={
        "Content-Disposition": f'attachment; filename="delta-progresso-{store.today()}.json"'})


@router.post("/api/import")
def import_progress(body: dict = Body(...)):
    """Substitui o progresso pelo de uma exportacao (o banco atual vai antes para ``backups/``)."""
    try:
        counts = store.import_data(body)
    except ValueError as e:
        raise HTTPException(400, str(e)) from None
    return {"ok": True, "tables": counts}


# ------------------------------------------------------------------ dados mockados
@router.get("/api/schema")
def get_schema():
    """Schema das tabelas mockadas."""
    return schema()


@router.get("/api/table/{name}")
def table(name: str, limit: int = 50):
    """Amostra de uma tabela mockada (ate 500 linhas)."""
    try:
        return sql_runner.sample(name, min(limit, 500))
    except KeyError:
        raise HTTPException(404, "tabela desconhecida") from None
