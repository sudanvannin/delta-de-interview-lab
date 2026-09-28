"""Roda o codigo do aluno num processo separado. Uso: python py_harness.py job.json out.json

job = {"mode": "run" | "check", "code": str, "tests": [{"name": str, "code": str}]}
Os testes sao trechos Python com assert / eq(recebido, esperado) executados no namespace do aluno.
"""
import contextlib
import io
import json
import sys
import time
import traceback
import types

LIMIT = 20_000


def eq(got, expected, msg=""):
    """Assert de igualdade com mensagem de diff para o aluno.

    :param got: valor recebido.
    :param expected: valor esperado.
    :param msg: contexto opcional.
    :raises AssertionError: se forem diferentes.
    """
    if got != expected:
        head = f"{msg}\n" if msg else ""
        raise AssertionError(f"{head}esperado: {expected!r}\nrecebido: {got!r}")


def approx(got, expected, tol=1e-6, msg=""):
    """Assert numerico com tolerancia (``None`` so casa com ``None``).

    :param got: valor recebido.
    :param expected: valor esperado.
    :param tol: tolerancia absoluta.
    :param msg: contexto opcional.
    :raises AssertionError: se estiver fora da tolerancia.
    """
    ok = (got is None and expected is None) or (
        got is not None and expected is not None and abs(got - expected) <= tol)
    if not ok:
        head = f"{msg}\n" if msg else ""
        raise AssertionError(f"{head}esperado: {expected!r} (+-{tol})\nrecebido: {got!r}")


def format_exc(exc: BaseException, test_src: str | None = None) -> str:
    """Resume uma excecao com as linhas do codigo do aluno e do teste envolvidas.

    :param exc: excecao.
    :param test_src: codigo do teste, para mostrar a linha que falhou.
    :returns: mensagem curta.
    """
    frames = [f for f in traceback.extract_tb(exc.__traceback__) if f.filename in ("solution.py", "<teste>")]
    lines = []
    for f in frames[-4:]:
        where = "seu codigo" if f.filename == "solution.py" else "teste"
        text = f.line
        if f.filename == "<teste>" and test_src:
            src = test_src.splitlines()
            text = src[f.lineno - 1].strip() if 0 < f.lineno <= len(src) else text
        lines.append(f"  {where}, linha {f.lineno}: {text}")
    name = type(exc).__name__
    msg = str(exc)
    body = f"{name}: {msg}" if msg and name != "AssertionError" else (msg or "assert falhou")
    return (body + ("\n" + "\n".join(lines) if lines else "")).strip()


def main() -> None:
    """Le ``job.json``, executa o codigo (e os testes, em ``check``) e grava ``out.json``."""
    job = json.load(open(sys.argv[1], encoding="utf-8"))
    out = {"ok": True, "stdout": "", "tests": [], "error": None}
    buf = io.StringIO()
    mod = types.ModuleType("solution")
    mod.__dict__["__name__"] = "__main__" if job["mode"] == "run" else "solution"
    sys.modules["solution"] = mod
    t0 = time.perf_counter()
    try:
        with contextlib.redirect_stdout(buf):
            exec(compile(job["code"], "solution.py", "exec"), mod.__dict__)
    except SyntaxError as e:
        out["ok"] = False
        out["error"] = f"SyntaxError: {e.msg} (linha {e.lineno})\n  {(e.text or '').rstrip()}"
    except BaseException as e:  # noqa: BLE001
        out["ok"] = False
        out["error"] = format_exc(e)
    if out["ok"] and job["mode"] == "check":
        for t in job.get("tests", []):
            ns = dict(mod.__dict__)
            ns.update(eq=eq, approx=approx)
            start = time.perf_counter()
            try:
                with contextlib.redirect_stdout(buf):
                    exec(compile(t["code"], "<teste>", "exec"), ns)
                out["tests"].append({"name": t["name"], "passed": True,
                                     "ms": int((time.perf_counter() - start) * 1000)})
            except BaseException as e:  # noqa: BLE001
                out["tests"].append({"name": t["name"], "passed": False, "message": format_exc(e, t["code"]),
                                     "ms": int((time.perf_counter() - start) * 1000)})
    out["ms"] = int((time.perf_counter() - t0) * 1000)
    text = buf.getvalue()
    out["stdout"] = text[:LIMIT] + ("\n... (saida truncada)" if len(text) > LIMIT else "")
    with open(sys.argv[2], "w", encoding="utf-8") as f:
        json.dump(out, f, default=repr)


if __name__ == "__main__":
    main()
