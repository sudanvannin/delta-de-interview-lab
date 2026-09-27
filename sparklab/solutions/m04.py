"""Modulo 04 - Performance e tuning.

Usa a tabela grande e com skew gerada por sparklab.datagen.generate_large (data/raw/sales_large).
"""
from pyspark.sql import DataFrame
from pyspark.sql import functions as F

from sparklab import plan_checks as pc
from sparklab.check import exercise
from sparklab.datagen import generate_large
from sparklab.paths import LAKE
from sparklab.tables import read

SALES_BY_MONTH = LAKE / "m04_sales_by_month"


def sales(spark) -> DataFrame:
    return spark.read.parquet(generate_large(spark))


def _is_df(answer) -> list[str]:
    return [] if isinstance(answer, DataFrame) else [f"Esperava um DataFrame, recebi {type(answer).__name__}."]


# ex1 - repartition por coluna
@exercise("m04.ex1", kind="validate", hint="sales.repartition(16, 'customer_id')")
def _(spark, answer):
    if errs := _is_df(answer):
        return errs
    errors = []
    if (n := pc.num_partitions(answer)) != 16:
        errors.append(f"Esperava 16 particoes, o DataFrame tem {n}.")
    if "hashpartitioning(customer_id" not in pc.physical_plan(answer, final=False):
        errors.append("O particionamento deveria ser por hash de customer_id.")
    return errors


def reference_m04_ex1(spark):
    return sales(spark).repartition(16, "customer_id")


# ex2 - broadcast join
@exercise("m04.ex2", kind="validate",
          hint="sales.join(F.broadcast(products), 'product_id') - o hint funciona mesmo com "
               "autoBroadcastJoinThreshold = -1")
def _(spark, answer):
    if errs := _is_df(answer):
        return errs
    errors = pc.require(answer, "BroadcastHashJoin")
    if "category" not in answer.columns:
        errors.append("O resultado deveria ter a coluna category (vinda de products).")
    return errors


def reference_m04_ex2(spark):
    return sales(spark).join(F.broadcast(read(spark, "products")), "product_id")


# ex3 - salting para agregacao com skew
def _expected_totals(spark):
    return sales(spark).groupBy("product_id").agg(F.round(F.sum("amount"), 2).alias("total_amount"))


@exercise("m04.ex3", kind="validate",
          hint="Adicione salt = (rand()*N).cast('int'), agregue por (product_id, salt), "
               "depois agregue de novo so por product_id")
def _(spark, answer):
    if errs := _is_df(answer):
        return errs
    errors = []
    if set(c.lower() for c in answer.columns) != {"product_id", "total_amount"}:
        return [f"Colunas esperadas: product_id, total_amount. Vieram: {answer.columns}"]
    if pc.count_op(answer, "HashAggregate") < 4:
        errors.append("Esperava agregacao em duas etapas (salt): o plano deveria ter 4+ HashAggregate.")
    exp = {r.product_id: r.total_amount for r in _expected_totals(spark).collect()}
    got = {r.product_id: r.total_amount for r in answer.collect()}
    if exp.keys() != got.keys():
        errors.append(f"Produtos diferentes: esperado {len(exp)}, veio {len(got)}.")
    else:
        bad = [k for k in exp if abs(exp[k] - (got[k] or 0)) > 0.05]
        if bad:
            errors.append(f"Totais errados para product_id {bad[:5]}")
    return errors


def reference_m04_ex3(spark):
    n = 16
    return (
        sales(spark)
        .withColumn("salt", (F.rand() * n).cast("int"))
        .groupBy("product_id", "salt").agg(F.sum("amount").alias("partial"))
        .groupBy("product_id").agg(F.round(F.sum("partial"), 2).alias("total_amount"))
    )


# ex4 - cache
@exercise("m04.ex4", kind="validate", hint="df.cache() e depois uma acao (ex.: count()) para materializar")
def _(spark, answer):
    if errs := _is_df(answer):
        return errs
    if not answer.is_cached:
        return ["O DataFrame nao esta em cache (use .cache() ou .persist())."]
    cached = spark.sparkContext._jsc.sc().getRDDStorageInfo()
    if not any(info.numCachedPartitions() > 0 for info in cached):
        return ["O cache foi marcado mas nao materializado: execute uma acao (ex.: count())."]
    return []


def reference_m04_ex4(spark):
    df = sales(spark).filter("product_id = 1").cache()
    df.count()
    return df


# ex5 - partition pruning
def write_sales_by_month(spark) -> str:
    """Escreve sales_large particionado por month (yyyy-MM) em data/lake/m04_sales_by_month."""
    if not (SALES_BY_MONTH / "_SUCCESS").exists():
        (sales(spark)
         .withColumn("month", F.date_format("sale_date", "yyyy-MM"))
         .write.mode("overwrite").partitionBy("month").parquet(str(SALES_BY_MONTH)))
    return str(SALES_BY_MONTH)


@exercise("m04.ex5", kind="validate",
          hint="spark.read.parquet(caminho).filter(F.col('month') == '2025-03') - filtre pela coluna de particao")
def _(spark, answer):
    if errs := _is_df(answer):
        return errs
    plan = pc.physical_plan(answer, final=False)
    if "PartitionFilters: [" not in plan or "PartitionFilters: []" in plan:
        return ["O scan nao usou partition pruning: filtre pela coluna de particao 'month'."]
    expected = sales(spark).filter(F.date_format("sale_date", "yyyy-MM") == "2025-03").count()
    if (n := answer.count()) != expected:
        return [f"Esperava {expected} linhas de marco/2025, vieram {n}."]
    return []


def reference_m04_ex5(spark):
    return spark.read.parquet(write_sales_by_month(spark)).filter(F.col("month") == "2025-03")
