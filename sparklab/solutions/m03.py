"""Modulo 03 - Joins e Window functions."""
from pyspark.sql import Window
from pyspark.sql import functions as F

from sparklab.check import exercise
from sparklab.tables import read


@exercise("m03.ex1", hint="customers.join(orders, 'customer_id', 'left_anti')")
def _(spark):
    customers = read(spark, "customers").dropDuplicates()
    return customers.join(read(spark, "orders"), "customer_id", "left_anti").select("customer_id")


@exercise("m03.ex2",
          hint="Receita por (category, product_id), depois row_number() over "
               "(partition by category order by revenue desc, product_id) e filtre rank <= 3")
def _(spark):
    items, products = read(spark, "order_items"), read(spark, "products")
    rev = (
        items.join(products, "product_id")
        .groupBy("category", "product_id")
        .agg(F.round(F.sum(F.col("quantity") * F.col("unit_price")), 2).alias("revenue"))
    )
    w = Window.partitionBy("category").orderBy(F.desc("revenue"), "product_id")
    return rev.withColumn("rank", F.row_number().over(w)).filter("rank <= 3")


@exercise("m03.ex3",
          hint="F.lag('order_ts').over(Window.partitionBy('customer_id').orderBy('order_ts', 'order_id')) "
               "e F.datediff(atual, anterior)")
def _(spark):
    w = Window.partitionBy("customer_id").orderBy("order_ts", "order_id")
    return read(spark, "orders").select(
        "order_id",
        "customer_id",
        F.datediff(F.col("order_ts"), F.lag("order_ts").over(w)).alias("days_since_prev"),
    )


@exercise("m03.ex4", ordered=True,
          hint="Receita diaria (delivered, janeiro/2025), depois F.sum('revenue').over(Window.orderBy('date')"
               ".rowsBetween(Window.unboundedPreceding, Window.currentRow))")
def _(spark):
    orders, items = read(spark, "orders"), read(spark, "order_items")
    daily = (
        orders.filter((F.col("status") == "delivered")
                      & (F.col("order_ts") >= "2025-01-01") & (F.col("order_ts") < "2025-02-01"))
        .join(items, "order_id")
        .groupBy(F.to_date("order_ts").alias("date"))
        .agg(F.round(F.sum(F.col("quantity") * F.col("unit_price")), 2).alias("revenue"))
    )
    w = Window.orderBy("date").rowsBetween(Window.unboundedPreceding, Window.currentRow)
    return daily.withColumn("cumulative_revenue", F.round(F.sum("revenue").over(w), 2)).orderBy("date")


@exercise("m03.ex5",
          hint="row_number() over (partition by session_id order by event_ts desc, event_id desc) = 1")
def _(spark):
    w = Window.partitionBy("session_id").orderBy(F.desc("event_ts"), F.desc("event_id"))
    return (
        read(spark, "events")
        .withColumn("rn", F.row_number().over(w))
        .filter("rn = 1")
        .select("session_id", "event_id", "event_type")
    )
