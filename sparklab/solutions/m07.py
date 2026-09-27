"""Modulo 07 - Projeto final: pipeline medallion (bronze -> silver -> gold)."""
from pyspark.sql import functions as F

from sparklab.check import exercise
from sparklab.paths import LAKE
from sparklab.tables import read

BRONZE = LAKE / "bronze_orders"
SILVER = LAKE / "silver_order_items"
SILVER_COLS = ["order_id", "item_seq", "order_date", "customer_id", "category", "status",
               "channel", "quantity", "unit_price", "line_total"]


def _delta(spark, path):
    from delta.tables import DeltaTable
    if not DeltaTable.isDeltaTable(spark, str(path)):
        raise ValueError(f"{path} nao e uma tabela Delta.")
    return spark.read.format("delta").load(str(path))


# ex1 - bronze
@exercise("m07.ex1", kind="validate",
          hint="read(spark, 'orders').withColumn('_ingested_at', F.current_timestamp())"
               ".withColumn('_source_file', F.col('_metadata.file_path'))")
def _(spark, answer):
    df = _delta(spark, answer)
    errors = []
    if missing := {"_ingested_at", "_source_file"} - set(df.columns):
        errors.append(f"Colunas de auditoria faltando: {sorted(missing)}")
    if (n := df.count()) != 50_000:
        errors.append(f"Esperava 50000 pedidos no bronze, vieram {n}.")
    return errors


def reference_m07_ex1(spark):
    (read(spark, "orders")
     .withColumn("_ingested_at", F.current_timestamp())
     .withColumn("_source_file", F.col("_metadata.file_path"))
     .write.format("delta").mode("overwrite").save(str(BRONZE)))
    return str(BRONZE)


# ex2 - silver
@exercise("m07.ex2", kind="validate",
          hint="Junte bronze (orders) + order_items + products; order_date = to_date(order_ts); "
               "line_total = round(quantity * unit_price, 2)")
def _(spark, answer):
    df = _delta(spark, answer)
    if missing := set(SILVER_COLS) - set(df.columns):
        return [f"Colunas faltando: {sorted(missing)}"]
    errors = []
    n_items = read(spark, "order_items").count()
    if (n := df.count()) != n_items:
        errors.append(f"Esperava {n_items} linhas (uma por item de pedido), vieram {n}.")
    exp_total = read(spark, "order_items").select(F.sum(F.round(F.col("quantity") * F.col("unit_price"), 2))).first()[0]
    got_total = df.select(F.sum("line_total")).first()[0] or 0
    if abs(exp_total - got_total) > 1:
        errors.append(f"Soma de line_total: esperado {exp_total:.2f}, veio {got_total:.2f}.")
    if df.filter(F.col("category").isNull()).count():
        errors.append("Ha itens sem category: confira o join com products.")
    return errors


def reference_m07_ex2(spark):
    orders = spark.read.format("delta").load(str(BRONZE))
    (orders.join(read(spark, "order_items"), "order_id")
     .join(read(spark, "products").select("product_id", "category"), "product_id")
     .select("order_id", "item_seq", F.to_date("order_ts").alias("order_date"), "customer_id", "category",
             "status", "channel", "quantity", "unit_price",
             F.round(F.col("quantity") * F.col("unit_price"), 2).alias("line_total"))
     .write.format("delta").mode("overwrite").option("overwriteSchema", "true").save(str(SILVER)))
    return str(SILVER)


# ex3 - gold
@exercise("m07.ex3",
          hint="A partir do silver: filtre delivered, month = date_format(order_date, 'yyyy-MM'), "
               "revenue = round(sum(line_total), 2) por month e category")
def _(spark):
    return (
        read(spark, "orders").filter("status = 'delivered'")
        .join(read(spark, "order_items"), "order_id")
        .join(read(spark, "products"), "product_id")
        .groupBy(F.date_format("order_ts", "yyyy-MM").alias("month"), "category")
        .agg(F.round(F.sum(F.round(F.col("quantity") * F.col("unit_price"), 2)), 2).alias("revenue"))
    )
