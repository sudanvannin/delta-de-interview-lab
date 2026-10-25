"""Modulo 08 - Laboratorio de shuffle.

Usa a base do laboratorio (sparklab.shuffle.data: orders 5 mi, customers 200 mil, products 5 mil) com o
broadcast automatico desligado, como em sparklab.shuffle.experiments.lab_session. Os exercicios conferem o
resultado E o shuffle: quantos Exchange o plano tem ou quantos bytes a query shuffla.
"""
from contextlib import contextmanager

from pyspark.sql import DataFrame
from pyspark.sql import functions as F

from sparklab.check import exercise
from sparklab.shuffle.experiments import by_channel, tables
from sparklab.shuffle.meter import count_exchanges, diff_rows, fmt_bytes, measure


@contextmanager
def _lab_conf(spark):
    """Corrige com a configuracao do laboratorio (sem broadcast automatico), qualquer que seja a da sessao."""
    key = "spark.sql.autoBroadcastJoinThreshold"
    old = spark.conf.get(key)
    spark.conf.set(key, -1)
    try:
        yield
    finally:
        spark.conf.set(key, old)


def _is_df(answer) -> list[str]:
    return [] if isinstance(answer, DataFrame) else [f"Esperava um DataFrame, recebi {type(answer).__name__}."]


# ex1 - agregar antes do join
_NAIVE_BYTES: dict[str, int] = {}


def naive_revenue_by_state(spark) -> DataFrame:
    t = tables(spark)
    return (t.orders.join(t.customers, "customer_id")
            .groupBy("state").agg(F.round(F.sum("amount"), 2).alias("receita")))


def _half_the_shuffle(spark, answer) -> list[str]:
    if _is_df(answer):
        return []
    with _lab_conf(spark):
        app = spark.sparkContext.applicationId
        if app not in _NAIVE_BYTES:
            _NAIVE_BYTES[app] = measure(naive_revenue_by_state(spark), "m08.ex1 - versao ingenua").shuffle_write
        naive, got = _NAIVE_BYTES[app], measure(answer, "m08.ex1 - sua resposta").shuffle_write
    print(f"    shuffle: sua resposta {fmt_bytes(got)} x versao ingenua {fmt_bytes(naive)}")
    if got > naive / 2:
        return [f"Sua query shufflou {fmt_bytes(got)}, mais da metade da versao ingenua ({fmt_bytes(naive)}). "
                "Diminua orders ANTES do join."]
    return []


@exercise("m08.ex1", also=[_half_the_shuffle],
          hint="orders.groupBy('customer_id').agg(F.sum('amount').alias('receita')) primeiro (200 mil linhas), "
               "depois join com customers e groupBy('state') somando 'receita'")
def _(spark):
    t = tables(spark)
    por_cliente = t.orders.groupBy("customer_id").agg(F.sum("amount").alias("receita"))
    return (por_cliente.join(t.customers, "customer_id")
            .groupBy("state").agg(F.round(F.sum("receita"), 2).alias("receita")))


# ex2 - agregacao condicional: uma passada so
def _one_exchange(spark, answer) -> list[str]:
    if _is_df(answer):
        return []
    with _lab_conf(spark):
        n = count_exchanges(answer)["Exchange"]
    if n != 1:
        return [f"O plano tem {n} Exchange; o objetivo e 1 so (um unico groupBy, sem joins)."]
    return []


@exercise("m08.ex2", also=[_one_exchange],
          hint="Um unico groupBy('customer_id') com F.max('order_ts'), "
               "F.sum(F.when(F.col('status') != 'canceled', F.col('amount'))) e F.count_if(...)")
def _(spark):
    o = tables(spark).orders
    return o.groupBy("customer_id").agg(
        F.max("order_ts").alias("ultima_compra"),
        F.round(F.sum(F.when(F.col("status") != "canceled", F.col("amount"))), 2).alias("receita"),
        F.count_if(F.col("status") == "canceled").alias("cancelados"),
        F.count_if(F.col("channel") == "app").alias("pedidos_app"),
    )


# ex3 - reaproveitar o particionamento
def reference_m08_ex3(spark):
    t = tables(spark)
    return (t.orders.repartition("customer_id")
            .withColumn("n_no_canal", F.row_number().over(by_channel()))
            .join(t.customers, "customer_id"))


def slow_m08_ex3(spark):
    t = tables(spark)
    return t.orders.withColumn("n_no_canal", F.row_number().over(by_channel())).join(t.customers, "customer_id")


@exercise("m08.ex3", kind="validate",
          hint="orders.repartition('customer_id') antes da janela: hash(customer_id) ja agrupa por "
               "(customer_id, channel) E serve para o join por customer_id")
def _(spark, answer):
    """Solucao (a mesma de reference_m08_ex3):

        resposta = (orders.repartition("customer_id")
                    .withColumn("n_no_canal", F.row_number().over(w))
                    .join(customers, "customer_id"))
    """
    if errs := _is_df(answer):
        return errs
    errors = []
    with _lab_conf(spark):
        n = count_exchanges(answer)["Exchange"]
    if n > 2:
        errors.append(f"O plano tem {n} Exchange; o objetivo e no maximo 2 (orders shufflado uma vez so).")
    expected = slow_m08_ex3(spark)
    if sorted(answer.columns) != sorted(expected.columns):
        return errors + [f"Colunas esperadas: {expected.columns}. Vieram: {answer.columns}"]
    if bad := diff_rows(answer, expected, ["order_id"]):
        errors.append(f"{bad:,} linhas diferentes da query original: o resultado tem que ser o mesmo.")
    return errors
