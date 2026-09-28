"""Processo worker: mantem uma SparkSession quente (com Delta) e executa os jobs enviados pelo servidor.

Conversa com o servidor por ``multiprocessing.connection`` (stdout/stderr ficam livres para os logs da JVM).
Cada tabela mockada existe como variavel (``orders``, ``trips``, ...) e como temp view para ``spark.sql``.

Dois niveis de Strategy:

- o campo ``mode`` do job escolhe um :class:`JobMode` (:class:`RunJob` executa e mostra; :class:`CheckJob` corrige);
- na correcao, ``check.mode`` do exercicio escolhe um :class:`SparkCheck` (:class:`ResultCheck`,
  :class:`StateCheck` ou :class:`AssertCheck`), e as regras de plano fisico (:class:`PlanRule`) rodam por cima.
"""
from __future__ import annotations

import contextlib
import io
import os
import shutil
import time
import traceback
import uuid
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from dataclasses import dataclass
from multiprocessing.connection import Client
from pathlib import Path
from typing import ClassVar

DISPLAY_LIMIT = 500
MAX_ROWS = 200_000
RESTORE_CONF = ["spark.sql.autoBroadcastJoinThreshold", "spark.sql.shuffle.partitions",
                "spark.sql.adaptive.enabled", "spark.sql.adaptive.skewJoin.enabled",
                "spark.sql.adaptive.coalescePartitions.enabled", "spark.sql.ansi.enabled"]


class UserCodeError(Exception):
    """Erro no codigo do aluno (ou da referencia), ja formatado.

    :param message: mensagem para o aluno.
    :param stdout: o que o codigo imprimiu antes de falhar.
    """

    def __init__(self, message: str, stdout: str = ""):
        super().__init__(message)
        self.stdout = stdout


def short_error(e: BaseException, sources: dict | None = None) -> str:
    """Resume uma excecao: tipo, mensagem sem o stacktrace da JVM e as linhas do codigo do aluno envolvidas.

    :param e: excecao capturada.
    :param sources: codigo-fonte por nome de arquivo virtual (``solution.py``, ``setup.py``).
    :returns: mensagem curta.
    """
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


def _as_utc(value):
    """Timestamp coletado de volta para UTC, o fuso da sessao Spark.

    O ``collect()`` do PySpark converte ``TimestampType`` para o fuso local da maquina (ex.: UTC-3), o que mostraria
    horarios diferentes dos do DuckDB e dos enunciados. Datas, textos e numeros passam intactos.

    :param value: valor de uma celula.
    :returns: o valor, com datetimes ingenuos convertidos de local para UTC (tambem dentro de listas).
    """
    if isinstance(value, datetime) and value.tzinfo is None:
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    if isinstance(value, list):
        return [_as_utc(v) for v in value]
    return value


def failure(message: str, **extra) -> dict:
    """Resposta de falha no formato que o servidor espera.

    :param message: motivo.
    :param extra: campos adicionais (ex.: ``stdout``).
    :returns: dicionario com ``ok``/``passed`` falsos e ``error``/``reason``.
    """
    return {"ok": False, "passed": False, "error": message, "reason": message, **extra}


@dataclass
class JobContext:
    """Estado de um job depois que o codigo do aluno rodou.

    :ivar job: job recebido (``code``, ``solution``, ``setup``, ``conf``, ``check``, ``cache_key``).
    :ivar ns: namespace em que o codigo do aluno rodou.
    :ivar out: resposta parcial (``stdout``).
    :ivar ref_work: diretorio de trabalho separado para a solucao de referencia.
    """

    job: dict
    ns: dict
    out: dict
    ref_work: Path

    @property
    def cfg(self) -> dict:
        """Bloco ``check`` do exercicio (vazio no Playground)."""
        return self.job.get("check") or {}


# ------------------------------------------------------------------ regras de plano fisico
@dataclass(frozen=True)
class PlanRule:
    """Exige (ou proibe) um operador no plano fisico executado.

    :ivar operator: nome do operador, ex.: ``BroadcastHashJoin``.
    :ivar present: ``True`` exige o operador; ``False`` proibe.
    """

    operator: str
    present: bool

    @classmethod
    def from_config(cls, cfg: dict) -> list["PlanRule"]:
        """Regras declaradas em ``plan_contains`` e ``plan_excludes``.

        :param cfg: bloco ``check``.
        :returns: lista de regras.
        """
        return ([cls(op, True) for op in cfg.get("plan_contains", [])]
                + [cls(op, False) for op in cfg.get("plan_excludes", [])])

    def violation(self, plan: str) -> str | None:
        """Motivo da reprovacao, se o plano violar a regra.

        :param plan: plano fisico em texto.
        :returns: mensagem, ou ``None`` se a regra foi cumprida.
        """
        if (self.operator in plan) == self.present:
            return None
        if self.present:
            return f"Resultado correto, mas o plano fisico deveria conter `{self.operator}`. Veja a aba Plano (Executar)."
        return f"Resultado correto, mas o plano fisico nao deveria conter `{self.operator}`."


# ------------------------------------------------------------------ estrategias de correcao
class SparkCheck(ABC):
    """Estrategia de correcao de um exercicio Spark.

    :cvar name: valor de ``check.mode`` no conteudo.
    """

    name: ClassVar[str]

    @abstractmethod
    def evaluate(self, worker: "Worker", ctx: JobContext) -> dict:
        """Corrige o job.

        :param worker: worker, para executar a referencia e coletar DataFrames.
        :param ctx: estado do job.
        :returns: campos de resultado (``passed``, ``reason`` e detalhes).
        """


class AssertCheck(SparkCheck):
    """Roda asserts do exercicio no namespace do aluno (arquivos escritos, particoes, schema)."""

    name = "assert"

    def evaluate(self, worker: "Worker", ctx: JobContext) -> dict:
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                exec(compile(ctx.cfg["assert"], "<verificacao>", "exec"), ctx.ns)
        except AssertionError as e:
            return {"passed": False, "reason": str(e) or "Verificacao falhou."}
        except Exception as e:  # noqa: BLE001
            return {"passed": False, "reason": short_error(e)}
        return {"passed": True}


class DataFrameCheck(SparkCheck):
    """Base das correcoes que comparam um DataFrame do aluno com o da referencia (Template Method).

    As subclasses dizem qual DataFrame comparar (:meth:`target`); a coleta, o cache da referencia, a comparacao e
    as regras de plano ficam aqui.
    """

    @abstractmethod
    def target(self, ns: dict, cfg: dict):
        """DataFrame a comparar num namespace.

        :param ns: namespace do aluno ou da referencia.
        :param cfg: bloco ``check``.
        :returns: o DataFrame.
        :raises UserCodeError: se o namespace nao tem o que corrigir.
        """

    def evaluate(self, worker: "Worker", ctx: JobContext) -> dict:
        from studio.runners.common import compare

        got_df = self.target(ctx.ns, ctx.cfg)
        got_cols, got_rows = worker.collect(got_df)
        exp_cols, exp_rows = worker.reference(ctx, self)
        res = compare(got_cols, got_rows, exp_cols, exp_rows, ordered=bool(ctx.cfg.get("ordered")))
        rules = PlanRule.from_config(ctx.cfg)
        if res["passed"] and rules:
            plan = got_df._jdf.queryExecution().executedPlan().toString()
            for rule in rules:
                reason = rule.violation(plan)
                if reason:
                    res.update(passed=False, plan_failed=True, reason=reason)
        return res


class ResultCheck(DataFrameCheck):
    """Compara a variavel ``result`` do aluno com a da referencia."""

    name = "result"

    def target(self, ns: dict, cfg: dict):
        from pyspark.sql import DataFrame

        result = ns.get("result")
        if not isinstance(result, DataFrame):
            raise UserCodeError("Atribua o DataFrame final a uma variavel chamada `result`.")
        return result


class StateCheck(DataFrameCheck):
    """Compara o estado final de uma tabela (ex.: Delta depois de um MERGE), lido pela expressao ``check.state``."""

    name = "state"

    def target(self, ns: dict, cfg: dict):
        return eval(cfg["state"], ns)  # noqa: S307  (expressao vem do conteudo, nao do aluno)


CHECKS: dict[str, SparkCheck] = {c.name: c for c in (ResultCheck(), StateCheck(), AssertCheck())}


# ------------------------------------------------------------------ estrategias de job
class JobMode(ABC):
    """O que fazer depois que o codigo do aluno rodou.

    :cvar name: valor de ``mode`` no job.
    """

    name: ClassVar[str]

    @abstractmethod
    def respond(self, worker: "Worker", ctx: JobContext) -> dict:
        """Monta a resposta do job.

        :param worker: worker.
        :param ctx: estado do job.
        :returns: resposta completa para o servidor.
        """


class RunJob(JobMode):
    """Executar: mostra ``result`` como tabela (com o plano), outro valor como texto, ou uma dica."""

    name = "run"

    def respond(self, worker: "Worker", ctx: JobContext) -> dict:
        from pyspark.sql import DataFrame

        from studio.runners.common import table

        out = {**ctx.out, "ok": True}
        result = ctx.ns.get("result")
        if isinstance(result, DataFrame):
            cols, rows = worker.collect(result)
            out["result"] = table(cols, rows, DISPLAY_LIMIT)
            out["plan"] = worker.plan(result)
        elif result is not None:
            out["text"] = repr(result)[:5000]
        else:
            out["notice"] = "Defina `result = <DataFrame>` para ver a tabela (ou use print / df.show())."
        return out


class CheckJob(JobMode):
    """Verificar: delega para a estrategia de ``check.mode``."""

    name = "check"

    def respond(self, worker: "Worker", ctx: JobContext) -> dict:
        strategy = CHECKS[ctx.cfg.get("mode", "result")]
        try:
            return {**ctx.out, **strategy.evaluate(worker, ctx)}
        except UserCodeError as e:
            return {**ctx.out, "passed": False, "reason": str(e)}


JOB_MODES: dict[str, JobMode] = {m.name: m for m in (RunJob(), CheckJob())}


# ------------------------------------------------------------------ worker
class Worker:
    """Executa jobs numa SparkSession ja aquecida.

    :param spark: SparkSession com Delta.
    :param dfs: DataFrames das tabelas mockadas, por nome.
    :param work_root: raiz dos diretorios de trabalho temporarios.
    """

    def __init__(self, spark, dfs: dict, work_root: Path):
        self.spark = spark
        self.dfs = dfs
        self.work_root = work_root
        self.ref_cache: dict = {}

    def namespace(self, work: str) -> dict:
        """Namespace inicial do codigo: ``spark``, ``F``, ``T``, ``W``/``Window``, ``WORK`` e as tabelas.

        :param work: diretorio de trabalho do job.
        :returns: dicionario de globais.
        """
        from pyspark.sql import Window
        from pyspark.sql import functions as F
        from pyspark.sql import types as T
        ns = {"spark": self.spark, "F": F, "T": T, "W": Window, "Window": Window, "WORK": work,
              "__name__": "__main__"}
        ns.update(self.dfs)
        return ns

    def execute(self, code: str, setup: str | None, work: str) -> tuple[dict, str]:
        """Roda setup e codigo num namespace novo, capturando o stdout.

        :param code: codigo (aluno ou referencia).
        :param setup: setup do exercicio.
        :param work: diretorio de trabalho.
        :returns: ``(namespace, stdout)``.
        :raises UserCodeError: se o codigo falhar.
        """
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
        """Coleta um DataFrame com limite de seguranca.

        :param df: DataFrame.
        :returns: ``(colunas, linhas)``.
        :raises UserCodeError: se passar de :data:`MAX_ROWS` linhas.
        """
        rows = df.limit(MAX_ROWS + 1).collect()
        if len(rows) > MAX_ROWS:
            raise UserCodeError(f"O resultado tem mais de {MAX_ROWS:,} linhas.")
        return list(df.columns), [tuple(_as_utc(v) for v in r) for r in rows]

    @staticmethod
    def plan(df) -> str:
        """Plano fisico formatado (``explain("formatted")``), com fallback para o texto bruto.

        :param df: DataFrame.
        :returns: plano em texto.
        """
        try:
            return df._sc._jvm.PythonSQLUtils.explainString(df._jdf.queryExecution(), "formatted")
        except Exception:  # noqa: BLE001
            return df._jdf.queryExecution().toString()

    def reference(self, ctx: JobContext, check: DataFrameCheck) -> tuple[list[str], list]:
        """Saida da solucao de referencia, calculada uma vez por exercicio e configuracao.

        :param ctx: estado do job (solucao, setup, conf).
        :param check: estrategia que sabe qual DataFrame comparar.
        :returns: ``(colunas, linhas)`` esperadas.
        """
        job = ctx.job
        key = (job.get("cache_key"), job["solution"], job.get("setup"), repr(ctx.cfg), repr(job.get("conf") or {}))
        if key not in self.ref_cache:
            ref_ns, _ = self.execute(job["solution"], job.get("setup"), ctx.ref_work.as_posix())
            self.ref_cache[key] = self.collect(check.target(ref_ns, ctx.cfg))
        return self.ref_cache[key]

    @contextlib.contextmanager
    def sandbox(self, conf: dict):
        """Aplica as configuracoes do exercicio e cria diretorios de trabalho; desfaz tudo na saida.

        :param conf: configuracoes Spark do exercicio.
        :returns: gerenciador de contexto que produz ``(work, ref_work)``.
        """
        saved = {k: self.spark.conf.get(k, None) for k in set(RESTORE_CONF) | set(conf)}
        work = self.work_root / uuid.uuid4().hex[:10]
        ref_work = self.work_root / uuid.uuid4().hex[:10]
        try:
            for k, v in conf.items():
                self.spark.conf.set(k, str(v))
            yield work, ref_work
        finally:
            for query in self.spark.streams.active:  # stream esquecido rodando nao pode vazar para o proximo job
                with contextlib.suppress(Exception):
                    query.stop()
            for k, v in saved.items():
                if v is None:
                    self.spark.conf.unset(k)
                else:
                    self.spark.conf.set(k, v)
            self.spark.catalog.clearCache()
            for d in (work, ref_work):
                shutil.rmtree(d, ignore_errors=True)

    def handle(self, job: dict) -> dict:
        """Executa um job e devolve a resposta; nunca levanta excecao.

        :param job: ``mode`` (``run`` ou ``check``), ``code`` e, conforme o caso, ``solution``, ``setup``,
            ``conf``, ``check`` e ``cache_key``.
        :returns: resposta para o servidor.
        """
        try:
            with self.sandbox(job.get("conf") or {}) as (work, ref_work):
                try:
                    ns, stdout = self.execute(job["code"], job.get("setup"), work.as_posix())
                except UserCodeError as e:
                    return failure(str(e), stdout=e.stdout)
                ctx = JobContext(job, ns, {"stdout": stdout}, ref_work)
                try:
                    return JOB_MODES[job["mode"]].respond(self, ctx)
                except UserCodeError as e:
                    return failure(str(e), **ctx.out)
                except Exception as e:  # noqa: BLE001
                    return failure(short_error(e), **ctx.out)
        except Exception as e:  # noqa: BLE001  (falha ao aplicar conf ou restaurar a sessao)
            return failure(short_error(e))


def main() -> None:
    """Sobe a SparkSession, avisa o servidor e atende jobs ate receber ``stop``."""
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
