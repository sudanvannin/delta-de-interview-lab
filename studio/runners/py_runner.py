"""Executa codigo Python do aluno em um subprocesso com timeout."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HARNESS = Path(__file__).with_name("py_harness.py")


def _run(mode: str, code: str, tests: list[dict] | None, timeout: float) -> dict:
    """Roda o harness num subprocesso isolado (``-I``) com timeout.

    :param mode: ``run`` ou ``check``.
    :param code: codigo do aluno.
    :param tests: testes (so em ``check``).
    :param timeout: segundos.
    :returns: resposta do harness com ``ms``; em falha do processo, ``ok`` falso e ``error``.
    """
    t0 = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="onsite_py_") as tmp:
        job, out = Path(tmp) / "job.json", Path(tmp) / "out.json"
        job.write_text(json.dumps({"mode": mode, "code": code, "tests": tests or []}), encoding="utf-8")
        try:
            proc = subprocess.run([sys.executable, "-X", "utf8", "-I", str(HARNESS), str(job), str(out)],
                                  cwd=tmp, capture_output=True, text=True, timeout=timeout,
                                  encoding="utf-8", errors="replace")
        except subprocess.TimeoutExpired:
            return {"ok": False, "error": f"Tempo esgotado ({timeout:.0f}s). Loop infinito ou algoritmo lento demais?",
                    "tests": [], "stdout": "", "ms": int((time.perf_counter() - t0) * 1000)}
        if not out.exists():
            err = (proc.stderr or "").strip().splitlines()[-5:]
            return {"ok": False, "error": "O processo Python terminou sem resposta.\n" + "\n".join(err),
                    "tests": [], "stdout": proc.stdout[-5000:], "ms": int((time.perf_counter() - t0) * 1000)}
        res = json.loads(out.read_text(encoding="utf-8"))
    res["ms"] = int((time.perf_counter() - t0) * 1000)
    return res


def run(code: str, timeout: float = 15) -> dict:
    """Executa o codigo do aluno (com ``__name__ == '__main__'``).

    :param code: codigo.
    :param timeout: segundos.
    :returns: ``ok``, ``stdout``, ``error`` e ``ms``.
    """
    return _run("run", code, None, timeout)


def check(code: str, tests: list[dict], timeout: float = 20) -> dict:
    """Corrige o codigo do aluno com os testes escondidos.

    :param code: codigo.
    :param tests: testes ``{name, code}`` executados no namespace do aluno.
    :param timeout: segundos.
    :returns: ``passed``, ``reason``, ``tests`` (resultado de cada um), ``stdout`` e ``ms``.
    """
    res = _run("check", code, tests, timeout)
    if not res["ok"]:
        return {"passed": False, "reason": res["error"], "tests": [], "stdout": res.get("stdout", ""),
                "ms": res["ms"]}
    failed = [t for t in res["tests"] if not t["passed"]]
    passed = not failed and bool(res["tests"])
    reason = "" if passed else f"{len(failed)} de {len(res['tests'])} teste(s) falharam."
    return {"passed": passed, "reason": reason, "tests": res["tests"], "stdout": res["stdout"], "ms": res["ms"]}
