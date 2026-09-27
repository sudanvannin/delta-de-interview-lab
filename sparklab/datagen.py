"""Gera datasets sinteticos deterministicos de um e-commerce.

Arquivos gerados em data/raw/:
  customers.csv        ~5k clientes (com alguns e-mails nulos e linhas duplicadas de proposito)
  products.csv         500 produtos
  orders.json          50k pedidos (JSON lines)
  order_items/         ~150k itens (Parquet)
  events.json          100k eventos de clickstream (JSON lines)
  customer_updates.csv atualizacoes de clientes para exercicios de MERGE / SCD2
Em data/stream_in/ ficam 10 lotes de eventos (com eventos atrasados) para o modulo de streaming.

Uso: python -m sparklab.datagen
"""
from __future__ import annotations

import json
import shutil

import numpy as np
import pandas as pd

from sparklab.paths import RAW, STREAM_IN

SEED = 42
N_CUSTOMERS = 5_000
N_PRODUCTS = 500
N_ORDERS = 50_000
N_EVENTS = 100_000

STATES = {
    "SP": ["Sao Paulo", "Campinas", "Santos"],
    "RJ": ["Rio de Janeiro", "Niteroi"],
    "MG": ["Belo Horizonte", "Uberlandia"],
    "PR": ["Curitiba", "Londrina"],
    "RS": ["Porto Alegre", "Caxias do Sul"],
    "BA": ["Salvador"],
    "PE": ["Recife"],
}
CATEGORIES = {
    "Eletronicos": (150, 5000),
    "Livros": (20, 150),
    "Casa": (30, 800),
    "Esporte": (40, 1200),
    "Moda": (30, 600),
    "Beleza": (15, 300),
}
FIRST = ["Ana", "Bruno", "Carla", "Diego", "Eduarda", "Felipe", "Gabriela", "Hugo", "Isabela",
         "Joao", "Karina", "Lucas", "Mariana", "Nicolas", "Olivia", "Pedro", "Rafaela", "Thiago"]
LAST = ["Silva", "Santos", "Oliveira", "Souza", "Lima", "Pereira", "Costa", "Almeida", "Ferreira"]


def _customers(rng) -> pd.DataFrame:
    ids = np.arange(1, N_CUSTOMERS + 1)
    states = rng.choice(list(STATES), N_CUSTOMERS, p=[.35, .2, .15, .1, .1, .05, .05])
    cities = [rng.choice(STATES[s]) for s in states]
    first = rng.choice(FIRST, N_CUSTOMERS)
    last = rng.choice(LAST, N_CUSTOMERS)
    emails = [f"{f.lower()}.{l.lower()}{i}@mail.com" for f, l, i in zip(first, last, ids)]
    emails = [None if rng.random() < 0.03 else e for e in emails]
    signup = pd.Timestamp("2023-01-01") + pd.to_timedelta(rng.integers(0, 730, N_CUSTOMERS), unit="D")
    df = pd.DataFrame({
        "customer_id": ids,
        "name": [f"{f} {l}" for f, l in zip(first, last)],
        "email": emails,
        "city": cities,
        "state": states,
        "signup_date": signup.strftime("%Y-%m-%d"),
        "segment": rng.choice(["bronze", "silver", "gold"], N_CUSTOMERS, p=[.6, .3, .1]),
    })
    dups = df.sample(50, random_state=SEED)  # duplicatas exatas para exercicios de dedup
    return pd.concat([df, dups]).reset_index(drop=True)


def _products(rng) -> pd.DataFrame:
    cats = rng.choice(list(CATEGORIES), N_PRODUCTS)
    prices = [round(float(rng.uniform(*CATEGORIES[c])), 2) for c in cats]
    return pd.DataFrame({
        "product_id": np.arange(1, N_PRODUCTS + 1),
        "name": [f"{c} item {i}" for i, c in enumerate(cats, 1)],
        "category": cats,
        "price": prices,
    })


def _orders(rng, products: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    ts = pd.Timestamp("2025-01-01") + pd.to_timedelta(rng.integers(0, 365 * 24 * 3600, N_ORDERS), unit="s")
    # clientes com distribuicao de cauda longa (alguns compram muito)
    cust = np.minimum((rng.pareto(1.2, N_ORDERS) * 300).astype(int) + 1, N_CUSTOMERS)
    orders = pd.DataFrame({
        "order_id": np.arange(1, N_ORDERS + 1),
        "customer_id": cust,
        "order_ts": ts.strftime("%Y-%m-%dT%H:%M:%S"),
        "status": rng.choice(["delivered", "shipped", "canceled", "returned"], N_ORDERS, p=[.8, .1, .07, .03]),
        "channel": rng.choice(["web", "app", "marketplace"], N_ORDERS, p=[.5, .35, .15]),
    }).sort_values("order_ts").reset_index(drop=True)

    n_items = rng.integers(1, 6, N_ORDERS)
    order_ids = np.repeat(orders["order_id"].to_numpy(), n_items)
    prod = rng.integers(1, N_PRODUCTS + 1, len(order_ids))
    base_price = products.set_index("product_id")["price"].reindex(prod).to_numpy()
    discount = rng.choice([1.0, 0.95, 0.9, 0.8], len(order_ids), p=[.7, .15, .1, .05])
    items = pd.DataFrame({
        "order_id": order_ids,
        "item_seq": np.concatenate([np.arange(1, n + 1) for n in n_items]),
        "product_id": prod,
        "quantity": rng.integers(1, 4, len(order_ids)),
        "unit_price": np.round(base_price * discount, 2),
    })
    return orders, items


def _events(rng, n: int, start: str, span_s: int, id_offset: int = 0) -> pd.DataFrame:
    ts = pd.Timestamp(start) + pd.to_timedelta(np.sort(rng.integers(0, span_s, n)), unit="s")
    return pd.DataFrame({
        "event_id": np.arange(id_offset + 1, id_offset + n + 1),
        "customer_id": rng.integers(1, N_CUSTOMERS + 1, n),
        "session_id": rng.integers(1, n // 5 + 2, n),
        "event_type": rng.choice(["page_view", "add_to_cart", "checkout", "purchase"], n, p=[.7, .18, .07, .05]),
        "product_id": rng.integers(1, N_PRODUCTS + 1, n),
        "event_ts": ts.strftime("%Y-%m-%dT%H:%M:%S"),
    })


def _customer_updates(customers: pd.DataFrame, rng) -> pd.DataFrame:
    base = customers.drop_duplicates("customer_id")
    changed = base.sample(200, random_state=SEED).copy()
    changed["segment"] = rng.choice(["bronze", "silver", "gold"], len(changed))
    changed["city"] = [rng.choice(STATES[s]) for s in changed["state"]]
    new_ids = np.arange(N_CUSTOMERS + 1, N_CUSTOMERS + 51)
    new = pd.DataFrame({
        "customer_id": new_ids,
        "name": [f"Novo Cliente {i}" for i in new_ids],
        "email": [f"novo{i}@mail.com" for i in new_ids],
        "city": "Sao Paulo", "state": "SP",
        "signup_date": "2025-01-15",
        "segment": "bronze",
    })
    out = pd.concat([changed, new]).reset_index(drop=True)
    out["updated_at"] = "2025-01-15"
    return out


def _write_jsonl(df: pd.DataFrame, path) -> None:
    with open(path, "w", encoding="utf-8") as f:
        for rec in df.to_dict(orient="records"):
            f.write(json.dumps({k: (v.item() if hasattr(v, "item") else v) for k, v in rec.items()}) + "\n")


def _stream_batches(rng) -> None:
    """10 lotes de ~1000 eventos cada, cobrindo 10 minutos cada; alguns atrasados."""
    shutil.rmtree(STREAM_IN, ignore_errors=True)
    STREAM_IN.mkdir(parents=True)
    offset = 0
    for b in range(10):
        start = pd.Timestamp("2025-06-01T10:00:00") + pd.Timedelta(minutes=10 * b)
        df = _events(rng, 1000, str(start), 600, id_offset=offset)
        offset += 1000
        if b >= 2:  # 2% dos eventos chegam com timestamp de ~25 min atras (dados atrasados)
            late = rng.random(len(df)) < 0.02
            late_ts = pd.to_datetime(df.loc[late, "event_ts"]) - pd.Timedelta(minutes=25)
            df.loc[late, "event_ts"] = late_ts.dt.strftime("%Y-%m-%dT%H:%M:%S")
        _write_jsonl(df, STREAM_IN / f"batch_{b:02d}.json")


def generate() -> None:
    rng = np.random.default_rng(SEED)
    RAW.mkdir(parents=True, exist_ok=True)

    customers = _customers(rng)
    customers.to_csv(RAW / "customers.csv", index=False)

    products = _products(rng)
    products.to_csv(RAW / "products.csv", index=False)

    orders, items = _orders(rng, products)
    _write_jsonl(orders, RAW / "orders.json")
    shutil.rmtree(RAW / "order_items", ignore_errors=True)
    (RAW / "order_items").mkdir()
    for i, idx in enumerate(np.array_split(np.arange(len(items)), 4)):
        items.iloc[idx].to_parquet(RAW / "order_items" / f"part-{i:05d}.parquet", index=False)

    _write_jsonl(_events(rng, N_EVENTS, "2025-06-01", 30 * 24 * 3600), RAW / "events.json")
    _customer_updates(customers, rng).to_csv(RAW / "customer_updates.csv", index=False)
    _stream_batches(rng)

    print(f"Datasets gerados em {RAW}")
    print(f"  customers={len(customers)} products={len(products)} orders={len(orders)} items={len(items)}")


def generate_large(spark, rows: int = 5_000_000, hot_share: float = 0.4):
    """Tabela grande e com skew (hot_share das linhas em product_id=1) para o modulo de performance.

    Gerada com o proprio Spark, em data/raw/sales_large (Parquet). Retorna o caminho.
    """
    from pyspark.sql import functions as F

    path = RAW / "sales_large"
    if (path / "_SUCCESS").exists():
        return str(path)
    df = (
        spark.range(rows)
        .withColumn("r", F.rand(SEED))
        .withColumn(
            "product_id",
            F.when(F.col("r") < hot_share, F.lit(1)).otherwise((F.rand(SEED + 1) * N_PRODUCTS).cast("int") + 1),
        )
        .withColumn("customer_id", (F.rand(SEED + 2) * N_CUSTOMERS).cast("int") + 1)
        .withColumn("quantity", (F.rand(SEED + 3) * 3).cast("int") + 1)
        .withColumn("amount", F.round(F.rand(SEED + 4) * 500, 2))
        .withColumn("sale_date", F.date_add(F.lit("2025-01-01"), (F.rand(SEED + 5) * 365).cast("int")))
        .drop("r")
        .withColumnRenamed("id", "sale_id")
    )
    df.write.mode("overwrite").parquet(str(path))
    return str(path)


if __name__ == "__main__":
    generate()
