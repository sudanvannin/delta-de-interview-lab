"""Web app do Spark Lab: trilha, progresso e cheatsheet."""
from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import yaml
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi import Request

from sparklab import progress

ROOT = Path(__file__).resolve().parent.parent
HERE = Path(__file__).resolve().parent
JUPYTER = "http://localhost:8888/lab/tree/"
SPARK_UI = "http://localhost:4040"

app = FastAPI(title="Spark Lab")
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
templates = Jinja2Templates(directory=HERE / "templates")


def load_curriculum() -> list[dict]:
    return yaml.safe_load((ROOT / "curriculum.yaml").read_text(encoding="utf-8"))["modules"]


def streak(days: list[str]) -> int:
    active = set(days)
    d, n = date.today(), 0
    if d.isoformat() not in active:
        d -= timedelta(days=1)  # a sequencia continua se hoje ainda nao praticou
    while d.isoformat() in active:
        n += 1
        d -= timedelta(days=1)
    return n


def build_state() -> dict:
    st = progress.status()
    modules = load_curriculum()
    total = done = 0
    next_ex = None
    for m in modules:
        m["jupyter_url"] = JUPYTER + m["notebook"]
        for e in m["exercises"]:
            s = st.get(e["id"], {})
            e["passed"] = s.get("passed", False)
            e["attempts"] = s.get("attempts", 0)
            e["solution_seen"] = s.get("solution_seen", False)
            e["state"] = "done" if e["passed"] else ("tried" if e["attempts"] else "todo")
            if not e["passed"] and next_ex is None:
                next_ex = {**e, "module": m}
        m["done"] = sum(e["passed"] for e in m["exercises"])
        m["total"] = len(m["exercises"])
        m["pct"] = round(100 * m["done"] / m["total"]) if m["total"] else 0
        total += m["total"]
        done += m["done"]
    attempts = sum(s["attempts"] for s in st.values())
    return {
        "modules": modules,
        "total": total,
        "done": done,
        "pct": round(100 * done / total) if total else 0,
        "attempts": attempts,
        "streak": streak(progress.active_days()),
        "next": next_ex,
        "spark_ui": SPARK_UI,
    }


@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request):
    return templates.TemplateResponse(request, "dashboard.html", build_state())


@app.get("/module/{module_id}", response_class=HTMLResponse)
def module_page(request: Request, module_id: str):
    state = build_state()
    mod = next((m for m in state["modules"] if m["id"] == module_id), None)
    if mod is None:
        raise HTTPException(404, "Modulo nao encontrado")
    return templates.TemplateResponse(request, "module.html", {**state, "m": mod})


@app.get("/cheatsheet", response_class=HTMLResponse)
def cheatsheet(request: Request):
    return templates.TemplateResponse(request, "cheatsheet.html", build_state())


@app.get("/api/progress")
def api_progress():
    s = build_state()
    return {
        "done": s["done"], "total": s["total"], "pct": s["pct"], "streak": s["streak"],
        "exercises": {e["id"]: e["state"] for m in s["modules"] for e in m["exercises"]},
    }


@app.post("/module/{module_id}/reset")
def reset_module(module_id: str):
    for m in load_curriculum():
        if m["id"] == module_id:
            for e in m["exercises"]:
                progress.reset(e["id"])
    return RedirectResponse(f"/module/{module_id}", status_code=303)
