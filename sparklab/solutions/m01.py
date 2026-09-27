"""Modulo 00 (setup) e 01 - Fundamentos."""
from pyspark.sql import functions as F

from sparklab.check import exercise
from sparklab.paths import LAKE
from sparklab.tables import read


# ---------------------------------------------------------------- 00 Setup

@exercise("m00.ex1", kind="value", hint="read(spark, 'customers').count()")
def _(spark):
    return read(spark, "customers").count()


# ---------------------------------------------------------------- 01 Fundamentos

@exercise("m01.ex1", kind="value",
          hint="sc = spark.sparkContext; sc.parallelize(range(1, 101)).map(...).reduce(...)")
def _(spark):
    sc = spark.sparkContext
    return sc.parallelize(range(1, 101)).map(lambda x: x * x).reduce(lambda a, b: a + b)


@exercise("m01.ex2", hint="filter(F.col('price') > 1000).select('product_id', 'name', 'price')")
def _(spark):
    return read(spark, "products").filter(F.col("price") > 1000).select("product_id", "name", "price")


@exercise("m01.ex3", kind="value", hint="select('state').distinct().count()")
def _(spark):
    return read(spark, "customers").select("state").distinct().count()


@exercise("m01.ex4", hint="F.to_date('order_ts') cria uma coluna DATE a partir do timestamp")
def _(spark):
    return (
        read(spark, "orders")
        .filter(F.col("status") == "canceled")
        .select("order_id", "customer_id", F.to_date("order_ts").alias("order_date"))
    )


def _check_partitioned_parquet(spark, path):
    from pathlib import Path

    errors = []
    p = Path(str(path))
    if not (p / "_SUCCESS").exists():
        return [f"Nao encontrei um Parquet escrito em {p}"]
    if not (p / "state=SP").exists():
        errors.append("O Parquet deveria estar particionado por state (pastas state=SP, state=RJ, ...).")
    n = spark.read.parquet(str(p)).count()
    if n != 5000:
        errors.append(f"Esperava 5000 clientes (sem duplicatas), o Parquet tem {n}.")
    return errors


@exercise("m01.ex5", kind="validate",
          hint="df.dropDuplicates().write.mode('overwrite').partitionBy('state').parquet(caminho)")
def _(spark, answer):
    # Solucao de referencia:
    #   path = str(LAKE / "m01_customers_parquet")
    #   read(spark, "customers").dropDuplicates().write.mode("overwrite").partitionBy("state").parquet(path)
    return _check_partitioned_parquet(spark, answer)


def reference_m01_ex5(spark) -> str:
    path = str(LAKE / "m01_customers_parquet")
    read(spark, "customers").dropDuplicates().write.mode("overwrite").partitionBy("state").parquet(path)
    return path
