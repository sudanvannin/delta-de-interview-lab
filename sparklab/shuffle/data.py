"""Base do laboratorio de shuffle: um e-commerce grande o bastante para o shuffle aparecer.

Gerada pelo proprio Spark (sem download) e deterministica: os valores saem de um hash do id
(xxhash64), nao de rand(), entao a base e sempre a mesma em qualquer maquina e com qualquer numero de nucleos.

  orders     fato, 1 linha por pedido          padrao 5 milhoes
  customers  dimensao "grande"                 orders / 25 (200 mil no padrao)
  products   dimensao pequena                  5 mil

Arquivos em data/shuffle_lab/<tabela>/ (Parquet).

Uso: python -m sparklab.shuffle.data [--orders 20000000] [--force]
     (sem --orders usa a base que ja existe, ou cria a de 5 milhoes)
"""
from __future__ import annotations

import argparse
import json
import shutil

from pyspark.sql import Column, DataFrame
from pyspark.sql import functions as F

from sparklab.datagen import CATEGORIES, FIRST, LAST, STATES
from sparklab.paths import DATA

LAB = DATA / "shuffle_lab"
N_ORDERS = 5_000_000
ORDERS_PER_CUSTOMER = 25
N_PRODUCTS = 5_000
ROWS_PER_FILE = 500_000

CITIES = [(city, state) for state, cities in STATES.items() for city in cities]
CITY_WEIGHTS = [.20, .08, .05, .14, .05, .09, .03, .07, .03, .07, .03, .08, .08]  # mesma ordem de CITIES


def _u(col: str, salt: int) -> Column:
    """Numero 'aleatorio' uniforme em [0, 1), mas deterministico: depende so de (col, salt)."""
    return F.pmod(F.xxhash64(F.col(col), F.lit(salt)), F.lit(1_000_003)) / F.lit(1_000_003.0)


def _idx(col: str, salt: int, n: int) -> Column:
    """Inteiro deterministico em [0, n)."""
    return F.floor(_u(col, salt) * n).cast("int")


def _pick(u: Column, options: dict[str, float]) -> Column:
    """Escolhe uma opcao de acordo com os pesos, usando o uniforme u."""
    acc, expr = 0.0, None
    items = list(options.items())
    for value, weight in items[:-1]:
        acc += weight
        expr = (F.when(u < acc, F.lit(value)) if expr is None else expr.when(u < acc, F.lit(value)))
    return expr.otherwise(F.lit(items[-1][0]))


def _arr(values) -> Column:
    return F.array(*[F.lit(v) for v in values])


def product_category(col: str = "product_id") -> Column:
    return F.element_at(_arr(CATEGORIES), _idx(col, 11, len(CATEGORIES)) + 1)


def product_price(col: str = "product_id") -> Column:
    """Preco de tabela do produto, derivado do id (orders usa a mesma formula, sem precisar de join)."""
    lo = F.element_at(_arr([lo for lo, _ in CATEGORIES.values()]), _idx(col, 11, len(CATEGORIES)) + 1)
    hi = F.element_at(_arr([hi for _, hi in CATEGORIES.values()]), _idx(col, 11, len(CATEGORIES)) + 1)
    return F.round(lo + (hi - lo) * _u(col, 12), 2)


def _customers(spark, n: int) -> DataFrame:
    city = _pick(_u("id", 21), dict(enumerate(CITY_WEIGHTS, 1)))
    first = F.element_at(_arr(FIRST), _idx("id", 22, len(FIRST)) + 1)
    last = F.element_at(_arr(LAST), _idx("id", 23, len(LAST)) + 1)
    return (
        spark.range(1, n + 1, numPartitions=max(1, n // ROWS_PER_FILE))
        .select(
            F.col("id").cast("int").alias("customer_id"),
            F.concat_ws(" ", first, last).alias("name"),
            F.concat(F.lower(first), F.lit("."), F.lower(last), F.col("id").cast("string"),
                     F.lit("@mail.com")).alias("email"),
            F.element_at(_arr([c for c, _ in CITIES]), city).alias("city"),
            F.element_at(_arr([s for _, s in CITIES]), city).alias("state"),
            _pick(_u("id", 24), {"bronze": .6, "silver": .3, "gold": .1}).alias("segment"),
            F.date_add(F.lit("2022-01-01").cast("date"), _idx("id", 25, 1095)).alias("signup_date"),
        )
    )


def _products(spark, n: int) -> DataFrame:
    return spark.range(1, n + 1, numPartitions=1).select(
        F.col("id").cast("int").alias("product_id"),
        F.concat(product_category("id"), F.lit(" item "), F.col("id").cast("string")).alias("name"),
        product_category("id").alias("category"),
        F.concat(F.lit("Marca "), (_idx("id", 13, 200) + 1).cast("string")).alias("brand"),
        product_price("id").alias("price"),
    )


def _orders(spark, n: int, n_customers: int) -> DataFrame:
    start = 1_735_689_600  # 2025-01-01 00:00:00 UTC
    df = spark.range(1, n + 1, numPartitions=max(1, n // ROWS_PER_FILE)).select(
        F.col("id").alias("order_id"),
        (_idx("id", 31, n_customers) + 1).alias("customer_id"),
        (_idx("id", 32, N_PRODUCTS) + 1).alias("product_id"),
        F.timestamp_seconds(F.lit(start) + _idx("id", 33, 365 * 24 * 3600)).alias("order_ts"),
        _pick(_u("id", 34), {"delivered": .8, "shipped": .1, "canceled": .07, "returned": .03}).alias("status"),
        _pick(_u("id", 35), {"web": .5, "app": .35, "marketplace": .15}).alias("channel"),
        (_idx("id", 36, 3) + 1).alias("quantity"),
        _pick(_u("id", 37), {1.0: .7, 0.95: .15, 0.9: .1, 0.8: .05}).alias("discount"),
    )
    return (
        df.withColumn("unit_price", F.round(product_price("product_id") * F.col("discount"), 2))
        .withColumn("amount", F.round(F.col("quantity") * F.col("unit_price"), 2))
        .drop("discount")
    )


def generate(spark, n_orders: int | None = None, force: bool = False) -> dict:
    """Gera (se preciso) as 3 tabelas e devolve {tabela: caminho}.

    n_orders=None usa a base que ja existe, qualquer que seja o tamanho (ou cria a padrao). Com um numero, refaz
    a base so se o tamanho for outro."""
    paths = {name: str(LAB / name) for name in ("orders", "customers", "products")}
    meta_file = LAB / "_meta.json"
    current = json.loads(meta_file.read_text()) if meta_file.exists() else None
    if n_orders is None:
        n_orders = current["orders"] if current else N_ORDERS
    n_customers = max(1, n_orders // ORDERS_PER_CUSTOMER)
    meta = {"orders": n_orders, "customers": n_customers, "products": N_PRODUCTS}
    if not force and current == meta:
        return paths
    shutil.rmtree(LAB, ignore_errors=True)
    LAB.mkdir(parents=True)
    _customers(spark, n_customers).write.parquet(paths["customers"])
    _products(spark, N_PRODUCTS).write.parquet(paths["products"])
    _orders(spark, n_orders, n_customers).write.parquet(paths["orders"])
    meta_file.write_text(json.dumps(meta))
    return paths


def load(spark, n_orders: int | None = None) -> dict[str, DataFrame]:
    """Le as tabelas do laboratorio (gerando na primeira vez; veja generate)."""
    return {name: spark.read.parquet(path) for name, path in generate(spark, n_orders).items()}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--orders", type=int, help="linhas de orders (padrao: a base atual, ou 5 milhoes)")
    ap.add_argument("--force", action="store_true", help="gera de novo mesmo se ja existir")
    args = ap.parse_args()

    from sparklab.session import get_spark
    spark = get_spark("shuffle-lab")
    for name, path in generate(spark, args.orders, args.force).items():
        files = [f for f in (LAB / name).glob("*.parquet")]
        mb = sum(f.stat().st_size for f in files) / 2**20
        print(f"{name:<10} {spark.read.parquet(path).count():>12,} linhas  {len(files):>3} arquivos  {mb:8.1f} MB")


if __name__ == "__main__":
    main()
