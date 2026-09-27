"""Valida o conteudo: schema de cada exercicio, solucao de referencia passa, codigo inicial NAO passa.

    python -m studio.validate_content                 (todas as trilhas, sem Spark)
    python -m studio.validate_content etl modeling    (so essas trilhas)
    python -m studio.validate_content --spark spark   (inclui exercicios Spark; sobe um Spark local)
    python -m studio.validate_content -v sql          (mostra as primeiras linhas de cada resultado)
"""
from __future__ import annotations

import sys

from studio import content
from studio.runners import py_runner, sql_runner


def check_exercise(ex: dict, spark: bool, verbose: bool) -> list[str]:
    errs = content.validate_exercise(ex, ex["track"])
    if errs:
        return errs
    eng = ex["engine"]
    eid = ex["id"]
    if eng == "sql":
        run = sql_runner.run(ex["solution"], ex.get("setup"))
        if not run["ok"]:
            return [f"{eid}: solucao falhou: {run['error']}"]
        res = sql_runner.check(ex["solution"], ex["solution"], ex.get("setup"), ex.get("check"))
        if not res["passed"]:
            return [f"{eid}: solucao nao passa no proprio check: {res.get('reason')}"]
        bad = sql_runner.check(ex["starter"], ex["solution"], ex.get("setup"), ex.get("check"))
        if bad["passed"]:
            errs.append(f"{eid}: o codigo inicial (starter) ja passa no check; deixe-o incompleto")
        if verbose:
            r = run.get("result")
            if r:
                print(f"    {r['row_count']} linhas | {r['columns']}")
                for row in r["rows"][:3]:
                    print("     ", row)
            else:
                print("    ", run.get("notice"))
            if (ex.get("check") or {}).get("mode") == "state":
                print("    (state) esperado:", res.get("expected", {}).get("rows", [])[:3])
        rows = (run.get("result") or {}).get("row_count")
        if (ex.get("check") or {}).get("mode") != "state" and not rows:
            errs.append(f"{eid}: a solucao retorna 0 linhas; o exercicio nao testa nada")
    elif eng == "python":
        res = py_runner.check(ex["solution"], ex["tests"])
        if not res["passed"]:
            fails = [f"{t['name']}: {t.get('message')}" for t in res.get("tests", []) if not t["passed"]]
            return [f"{eid}: solucao falhou: {res.get('reason')} {fails}"]
        bad = py_runner.check(ex["starter"], ex["tests"])
        if bad["passed"]:
            errs.append(f"{eid}: o codigo inicial (starter) ja passa nos testes")
    elif eng == "spark" and spark:
        from studio.runners.spark_runner import manager
        job = {k: ex.get(k) for k in ("setup", "conf", "check", "solution")}
        res = manager.request({**job, "mode": "check", "code": ex["solution"], "cache_key": eid})
        if not res.get("passed"):
            return [f"{eid}: solucao Spark falhou: {res.get('reason')}"]
        bad = manager.request({**job, "mode": "check", "code": ex["starter"], "cache_key": eid})
        if bad.get("passed"):
            errs.append(f"{eid}: o codigo inicial (starter) ja passa")
        if verbose:
            run = manager.request({**job, "mode": "run", "code": ex["solution"]})
            r = run.get("result")
            if r:
                print(f"    {r['row_count']} linhas | {r['columns']}")
                for row in r["rows"][:3]:
                    print("     ", row)
    return errs


def main_i18n(tracks: list[str]) -> int:
    cat = content.load()
    tracks = tracks or [*content.TRACK_IDS, "theory"]
    errs = content.validate_translations(cat, tracks)
    scoped = errs
    done = sum(1 for e in cat.exercises.values() if e["track"] in tracks and e["id"] in cat.pt_exercises)
    total = sum(1 for e in cat.exercises.values() if e["track"] in tracks)
    print(f"traducoes pt: {done}/{total} exercicios", end="")
    if "theory" in tracks:
        print(f", {len(cat.pt_questions)}/{len(cat.questions)} perguntas", end="")
    print(f"\n{len(scoped)} problema(s).")
    for e in scoped:
        print(" -", e)
    return 1 if scoped else 0


def main_guides(files: list[str], spark: bool) -> int:
    """Valida guias (schema + roda cada exemplo) e a biblioteca."""
    cat = content.load()
    guides = [g for g in cat.guides.values() if not files or g["_file"] in files or g["_file"][:-5] in files]
    problems = [e for e in cat.errors if e.startswith(("guia", "biblioteca"))
                and (not files or any(g["id"] in e for g in guides) or e.startswith("biblioteca"))]
    for g in guides:
        errs = content.validate_guide(g, cat)
        for i, ex in enumerate(g["examples"], 1):
            if ex.get("engine") == "sql":
                r = sql_runner.run(ex["code"])
                ok, msg = r["ok"], r.get("error")
                if ok and not r.get("result") and not r.get("text"):
                    ok, msg = False, "o exemplo SQL deve terminar com um SELECT que retorna linhas"
            elif ex.get("engine") == "python":
                r = py_runner.run(ex["code"])
                ok, msg = r["ok"], r.get("error")
            elif ex.get("engine") == "spark" and spark:
                from studio.runners.spark_runner import manager
                r = manager.request({"mode": "run", "code": ex["code"]})
                ok, msg = r.get("ok", False), r.get("error")
            else:
                continue
            if not ok:
                errs.append(f"guia {g['id']}: exemplo {i} ({ex.get('title')}) falhou: {msg}")
        print(("FAIL " if errs else "ok   ") + g["id"] + f"  [{g['track']}, {len(g['examples'])} exemplos]")
        for e in errs:
            print("     ->", e)
        problems += [e for e in errs if e not in problems]
    if spark:
        from studio.runners.spark_runner import manager
        manager.stop()
    print()
    print(f"{len(guides)} guia(s), {len(cat.library)} item(ns) na biblioteca, {len(problems)} problema(s).")
    for p in problems:
        print(" -", p)
    return 1 if problems else 0


def main(argv: list[str]) -> int:
    if "--guides" in argv:
        return main_guides([a for a in argv if not a.startswith("-")], "--spark" in argv)
    if "--i18n" in argv:
        return main_i18n([a for a in argv if not a.startswith("-")])
    spark = "--spark" in argv
    verbose = "-v" in argv
    tracks = [a for a in argv if not a.startswith("-")] or content.TRACK_IDS
    cat = content.load()
    problems: list[str] = []
    total = 0
    for t in tracks:
        exs = cat.by_track(t) if t in content.TRACK_IDS else []
        if t == "theory":
            print(f"theory: {len(cat.questions)} perguntas em {len(cat.theory)} decks")
            continue
        for ex in exs:
            total += 1
            errs = check_exercise(ex, spark, verbose)
            print(("FAIL " if errs else "ok   ") + ex["id"] + (f"  [{ex['engine']}]"))
            for e in errs:
                print("     ->", e)
            problems += errs
    for e in cat.errors:
        if e not in problems:
            problems.append(e)
    if spark:
        from studio.runners.spark_runner import manager
        manager.stop()
    print(f"\n{total} exercicio(s) verificados, {len(problems)} problema(s).")
    for p in problems:
        print(" -", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
