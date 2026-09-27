"""Processo worker: mantem uma SparkSession quente (com Delta) e executa os jobs enviados pelo servidor.

Conversa com o servidor por multiprocessing.connection (stdout/stderr ficam livres para os logs da JVM).
Cada tabela mockada existe como variavel (orders, trips, ...) e como temp view para spark.sql.
"""
from __future__ import annotations

import contextlib
import io
import os
import shutil
import time
import traceback
import uuid
from multiprocessing.connection import Client

DISPLAY_LIMIT = 500
MAX_ROWS = 200_000
RESTORE_CONF = ["spark.sql.autoBroadcastJoinThreshold", "spark.sql.shuffle.partitions",
                "spark.sql.adaptive.enabled", "spark.sql.adaptive.skewJoin.enabled",
                "spark.sql.adaptive.coalescePartitions.enabled", "spark.sql.ansi.enabled"]


class UserCodeError(Exception):
    def __init__(self, message: str, stdout: str = ""):
        super().__init__(message)
        self.stdout = stdout


def short_error(e: BaseException, sources: dict | None = None) -> str:
    sources = sources or {}
    frames = [f for f in traceback.extract_tb(e.__traceback__) if f.filename in ("solution.py", "setup.py")]
    msg = str(e).strip()
    cut = msg.find("\n\nJVM stacktrace")
    if cut > 0:
        msg = msg[:cut]
    if len(msg) > 1500:
        msg = msg[:1500] + " ..."
    def line(f) -> str:
        src = sources.get(f.filename, "").splitlines()
        return src[f.lineno - 1].strip() if 0 < (f.lineno or 0) <= len(src) else (f.line or "")

    where = "".join(f"\n  {'seu codigo' if f.filename == 'solution.py' else 'setup'}, linha {f.lineno}: {line(f)}"
                    for f in frames[-3:])
    return f"{type(e).__name__}: {msg}{where}"


class Worker:
    def __init__(self, spark, dfs: dict, work_root):
        self.spark = spark
        self.dfs = dfs
        self.work_root = work_root
        self.ref_cache: dict = {}

    def namespace(self, work: str) -> dict:
        from pyspark.sql import Window
        from pyspark.sql import functions as F
        from pyspark.sql import types as T
        ns = {"spark": self.spark, "F": F, "T": T, "W": Window, "Window": Window, "WORK": work,
              "__name__": "__main__"}
        ns.update(self.dfs)
        return ns

    def execute(self, code: str, setup: str | None, work: str) -> tuple[dict, str]:
        for name, df in self.dfs.items():
            df.createOrReplaceTempView(name)
        ns = self.namespace(work)
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                if setup:
                    exec(compile(setup, "setup.py", "exec"), ns)
                exec(compile(code, "solution.py", "exec"), ns)
        except SyntaxError as e:
            raise UserCodeError(f"SyntaxError: {e.msg} (linha {e.lineno})\n  {(e.text or '').rstrip()}",
                                buf.getvalue()) from None
        except BaseException as e:  # noqa: BLE001
            sources = {"solution.py": code, "setup.py": setup or ""}
            raise UserCodeError(short_error(e, sources), buf.getvalue()) from None
        return ns, buf.getvalue()

    @staticmethod
    def collect(df) -> tuple[list[str], list]:
        rows = df.limit(MAX_ROWS + 1).collect()
        if len(rows) > MAX_ROWS:
            raise UserCodeError(f"O resultado tem mais de {MAX_ROWS:,} linhas.")
        return list(df.columns), [tuple(r) for r in rows]

    @staticmethod
    def plan(df) -> str:
        try:
            return df._sc._jvm.PythonSQLUtils.explainString(df._jdf.queryExecution(), "formatted")
        except Exception:  # noqa: BLE001
            return df._jdf.queryExecution().toString()

    def handle(self, job: dict) -> dict:
        from pyspark.sql import DataFrame

        from studio.runners.common import compare, table

        conf = job.get("conf") or {}
        saved = {k: self.spark.conf.get(k, None) for k in set(RESTORE_CONF) | set(conf)}
        work = self.work_root / uuid.uuid4().hex[:10]
        ref_work = self.work_root / uuid.uuid4().hex[:10]
        out: dict = {}
        try:
            for k, v in conf.items():
                self.spark.conf.set(k, str(v))
            try:
                ns, stdout = self.execute(job["code"], job.get("setup"), work.as_posix())
            except UserCodeError as e:
                return {"ok": False, "passed": False, "error": str(e), "reason": str(e), "stdout": e.stdout}
            out["stdout"] = stdout
            result = ns.get("result")
            cfg = job.get("check") or {}

            if job["mode"] == "run":
                out["ok"] = True
                if isinstance(result, DataFrame):
                    cols, rows = self.collect(result)
                    out["result"] = table(cols, rows, DISPLAY_LIMIT)
                    out["plan"] = self.plan(result)
                elif result is not None:
                    out["text"] = repr(result)[:5000]
                else:
                    out["notice"] = "Defina `result = <DataFrame>` para ver a tabela (ou use print / df.show())."
                return out

            mode = cfg.get("mode", "result")
            if mode == "assert":
                try:
                    with contextlib.redirect_stdout(io.StringIO()):
                        exec(compile(cfg["assert"], "<verificacao>", "exec"), ns)
                except AssertionError as e:
                    return {**out, "passed": False, "reason": str(e) or "Verificacao falhou."}
                except Exception as e:  # noqa: BLE001
                    return {**out, "passed": False, "reason": short_error(e)}
                return {**out, "passed": True}

            if mode == "state":
                got_df = eval(cfg["state"], ns)  # noqa: S307
            else:
                if not isinstance(result, DataFrame):
                    return {**out, "passed": False,
                            "reason": "Atribua o DataFrame final a uma variavel chamada `result`."}
                got_df = result
            got_cols, got_rows = self.collect(got_df)

            key = (job.get("cache_key"), job["solution"], job.get("setup"), repr(cfg), repr(conf))
            if key not in self.ref_cache:
                ref_ns, _ = self.execute(job["solution"], job.get("setup"), ref_work.as_posix())
                ref_df = eval(cfg["state"], ref_ns) if mode == "state" else ref_ns["result"]  # noqa: S307
                self.ref_cache[key] = self.collect(ref_df)
            exp_cols, exp_rows = self.ref_cache[key]
            res = compare(got_cols, got_rows, exp_cols, exp_rows, ordered=bool(cfg.get("ordered")))
            if res["passed"] and (cfg.get("plan_contains") or cfg.get("plan_excludes")):
                plan = got_df._jdf.queryExecution().executedPlan().toString()
                for op in cfg.get("plan_contains", []):
                    if op not in plan:
                        res.update(passed=False, plan_failed=True, reason=f"Resultado correto, mas o plano fisico deveria conter "
                                                        f"`{op}`. Veja a aba Plano (Executar).")
                for op in cfg.get("plan_excludes", []):
                    if op in plan:
                        res.update(passed=False, plan_failed=True, reason=f"Resultado correto, mas o plano fisico nao deveria conter "
                                                        f"`{op}`.")
            return {**out, **res}
        except UserCodeError as e:
            return {**out, "ok": False, "passed": False, "error": str(e), "reason": str(e)}
        except Exception as e:  # noqa: BLE001
            return {**out, "ok": False, "passed": False, "error": short_error(e), "reason": short_error(e)}
        finally:
            for k, v in saved.items():
                if v is None:
                    self.spark.conf.unset(k)
                else:
                    self.spark.conf.set(k, v)
            self.spark.catalog.clearCache()
            for d in (work, ref_work):
                shutil.rmtree(d, ignore_errors=True)


def main() -> None:
    conn = Client(("127.0.0.1", int(os.environ["ONSITE_SPARK_PORT"])),
                  authkey=bytes.fromhex(os.environ["ONSITE_SPARK_KEY"]))
    conn.send({"event": "starting"})
    try:
        from sparklab.session import get_spark
        from studio.datagen import TABLES
        from studio.paths import PARQUET, WORK

        spark = get_spark("onsite", shuffle_partitions=4)
        dfs = {name: spark.read.parquet(str(PARQUET / f"{name}.parquet")) for name in TABLES}
        root = WORK / "spark"
        shutil.rmtree(root, ignore_errors=True)
        root.mkdir(parents=True, exist_ok=True)
        worker = Worker(spark, dfs, root)
        worker.handle({"mode": "run", "code": "result = orders.groupBy('status').count()"})  # aquece a JVM
    except BaseException:  # noqa: BLE001
        conn.send({"event": "error", "error": traceback.format_exc()[-3000:]})
        return
    conn.send({"event": "ready", "version": spark.version, "ui": spark.sparkContext.uiWebUrl})
    while True:
        try:
            job = conn.recv()
        except (EOFError, OSError):
            break
        if job.get("type") == "stop":
            break
        t0 = time.perf_counter()
        res = worker.handle(job)
        res["ms"] = int((time.perf_counter() - t0) * 1000)
        conn.send(res)
    spark.stop()


if __name__ == "__main__":
    main()
