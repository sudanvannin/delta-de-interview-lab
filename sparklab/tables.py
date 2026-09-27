"""Leitura padronizada dos datasets do laboratorio (usada pelos notebooks e pelas solucoes)."""
from __future__ import annotations

from sparklab.paths import RAW

SCHEMAS = {
    "customers": "customer_id INT, name STRING, email STRING, city STRING, state STRING, "
                 "signup_date DATE, segment STRING",
    "products": "product_id INT, name STRING, category STRING, price DOUBLE",
    "orders": "order_id INT, customer_id INT, order_ts TIMESTAMP, status STRING, channel STRING",
    "events": "event_id INT, customer_id INT, session_id INT, event_type STRING, product_id INT, "
              "event_ts TIMESTAMP",
    "customer_updates": "customer_id INT, name STRING, email STRING, city STRING, state STRING, "
                        "signup_date DATE, segment STRING, updated_at DATE",
}


def read(spark, name: str):
    """Le um dataset bruto com schema explicito. Nomes: customers, products, orders,
    order_items, events, customer_updates."""
    if name in ("customers", "products", "customer_updates"):
        return spark.read.csv(str(RAW / f"{name}.csv"), header=True, schema=SCHEMAS[name])
    if name in ("orders", "events"):
        return spark.read.json(str(RAW / f"{name}.json"), schema=SCHEMAS[name])
    if name == "order_items":
        return spark.read.parquet(str(RAW / "order_items"))
    raise ValueError(f"dataset desconhecido: {name}")


def register_views(spark) -> None:
    """Cria temp views com o mesmo nome dos datasets, para praticar Spark SQL."""
    for name in ("customers", "products", "orders", "order_items", "events"):
        read(spark, name).createOrReplaceTempView(name)
