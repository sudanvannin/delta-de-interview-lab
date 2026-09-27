"""Modulo 02 - DataFrame API x Spark SQL."""
from pyspark.sql import functions as F

from sparklab.check import exercise
from sparklab.tables import read, register_views


@exercise("m02.ex1",
          hint="Junte order_items com products por product_id; revenue = round(sum(quantity * unit_price), 2)")
def _(spark):
    items, products = read(spark, "order_items"), read(spark, "products")
    return (
        items.join(products, "product_id")
        .groupBy("category")
        .agg(F.round(F.sum(F.col("quantity") * F.col("unit_price")), 2).alias("revenue"))
    )


@exercise("m02.ex2", hint="spark.sql('SELECT channel, status, COUNT(*) AS n_orders FROM orders GROUP BY ...')")
def _(spark):
    register_views(spark)
    return spark.sql("""
        SELECT channel, status, COUNT(*) AS n_orders
        FROM orders
        GROUP BY channel, status
    """)


@exercise("m02.ex3", ordered=True,
          hint="date_format(order_ts, 'yyyy-MM') AS month; filtre status = 'delivered'; ORDER BY month")
def _(spark):
    register_views(spark)
    return spark.sql("""
        SELECT date_format(o.order_ts, 'yyyy-MM') AS month,
               ROUND(SUM(i.quantity * i.unit_price), 2) AS revenue
        FROM orders o
        JOIN order_items i ON i.order_id = o.order_id
        WHERE o.status = 'delivered'
        GROUP BY 1
        ORDER BY month
    """)


@exercise("m02.ex4", hint="filter(F.col('email').isNull()) e groupBy('state').agg(F.count('*').alias(...))")
def _(spark):
    return (
        read(spark, "customers")
        .filter(F.col("email").isNull())
        .groupBy("state")
        .agg(F.count("*").alias("missing_emails"))
    )


@exercise("m02.ex5", hint="F.when(cond, 'baixo').when(cond2, 'medio').otherwise('alto') - sem UDF!",
          also=[lambda spark, df: ["Nao use UDF Python aqui: use F.when (built-in)."]
                if "BatchEvalPython" in df._jdf.queryExecution().executedPlan().toString()
                or "ArrowEvalPython" in df._jdf.queryExecution().executedPlan().toString() else []])
def _(spark):
    return read(spark, "products").select(
        "product_id",
        F.when(F.col("price") < 100, "baixo")
        .when(F.col("price") < 1000, "medio")
        .otherwise("alto")
        .alias("tier"),
    )
