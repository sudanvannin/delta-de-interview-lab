"""Os experimentos do laboratorio de shuffle: a mesma pergunta respondida de dois jeitos (antes x depois).

Cada experimento mede as duas versoes com sparklab.shuffle.meter e confere se o resultado e o mesmo.
Organizados pelos 4 jeitos de evitar (ou encolher) um shuffle:

  A. nao mova o lado grande         broadcast join, bucketing
  B. mova menos dados               pre-agregacao, agregacao que combina no mapa, reduceByKey, aproximado
  C. faca um shuffle so             agregacao condicional, reaproveitar o particionamento
  D. nao peca um shuffle a toa      ID sem janela global, sortWithinPartitions, coalesce

Uso: python -m sparklab.shuffle [--only 1,7] [--repeat 3] [--plans] [--orders 20000000]
"""
from __future__ import annotations

import argparse
import operator
import shutil
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Callable

from pyspark.sql import DataFrame, Window
from pyspark.sql import functions as F

from sparklab.shuffle import data
from sparklab.shuffle.meter import Measure, best_of, described, fmt_bytes, measure, same_result, side_by_side

BUCKETS = 8
BUCKETED = data.LAB / "bucketed"


@dataclass
class Experiment:
    num: int
    title: str
    principle: str
    question: str
    before: Callable  # (t) -> DataFrame ou funcao sem argumentos
    after: Callable
    why: str
    keys: list[str] | None = None        # chaves para conferir se antes e depois dao o mesmo resultado
    check: Callable | None = None        # conferencia propria: (t, antes, depois) -> mensagem
    setup: Callable | None = None        # preparo feito uma vez (ex.: gravar as tabelas com bucket)


def lab_session(**conf):
    """SparkSession do laboratorio: a do sparklab (local[*], AQE ligado, 8 particoes de shuffle) com o
    broadcast automatico desligado, para simular dimensoes grandes demais para broadcast."""
    from sparklab.session import get_spark
    spark = get_spark("shuffle-lab", **conf)
    spark.conf.set("spark.sql.autoBroadcastJoinThreshold", -1)
    return spark


def tables(spark, n_orders: int | None = None) -> SimpleNamespace:
    """orders, customers e products (e a sessao) num objeto so. n_orders=None usa a base que ja existe."""
    return SimpleNamespace(spark=spark, **data.load(spark, n_orders))


# ---------------------------------------------------------------- A. nao mova o lado grande
def _revenue_by_category(orders, products):
    return orders.join(products, "product_id").groupBy("category").agg(F.round(F.sum("amount"), 2).alias("receita"))


def write_bucketed(spark, df: DataFrame, name: str, buckets: int = BUCKETS) -> str:
    """Grava df como tabela com bucket por customer_id. O repartition antes faz cada bucket virar 1 arquivo."""
    table, path = f"lab_{name}_bucketed", BUCKETED / name
    spark.sql(f"DROP TABLE IF EXISTS {table}")
    shutil.rmtree(path, ignore_errors=True)
    (df.repartition(buckets, "customer_id")
       .write.bucketBy(buckets, "customer_id")
       .option("path", path.as_uri())
       .saveAsTable(table))
    return table


def _setup_bucketing(t) -> list[Measure]:
    return [measure(lambda: write_bucketed(t.spark, t.orders, "orders"), "bucketing - gravar orders"),
            measure(lambda: write_bucketed(t.spark, t.customers, "customers"), "bucketing - gravar customers")]


ENRICHED = ["order_id", "customer_id", "order_ts", "amount", "state", "segment"]

# ---------------------------------------------------------------- B. mova menos dados
_RDD_ROWS = 1_000_000  # RDD roda Python linha a linha: usamos so o primeiro milhao de pedidos


def _pairs(t):
    return t.orders.filter(F.col("order_id") <= _RDD_ROWS).select("product_id", "amount").rdd.map(tuple)


def _rdd_group_by_key(t):
    pairs = _pairs(t)
    return lambda: pairs.groupByKey().mapValues(sum).collectAsMap()


def _rdd_reduce_by_key(t):
    pairs = _pairs(t)
    return lambda: pairs.reduceByKey(operator.add).collectAsMap()


def _check_rdd(t, before: Measure, after: Measure) -> str:
    a, b = before.result, after.result
    bad = [k for k in a if abs(a[k] - b.get(k, float("inf"))) > 0.011] + [k for k in b if k not in a]
    return f"mesmo resultado ({len(b):,} produtos)" if not bad else f"DIFERENTE em {len(bad)} produtos"


def _check_approx(t, before: DataFrame, after: DataFrame) -> str:
    err = (before.withColumnRenamed("clientes", "exato")
           .join(after.withColumnRenamed("clientes", "aprox"), "product_id")
           .select((F.abs(F.col("aprox") - F.col("exato")) / F.col("exato")).alias("erro")))
    with described(t.spark, "conferindo o erro do aproximado"):
        avg, mx = err.agg(F.avg("erro"), F.max("erro")).first()
    return f"aproximado: erro medio {100 * avg:.1f}%, maximo {100 * mx:.1f}% (rsd padrao = 5%)"


# ---------------------------------------------------------------- C. faca um shuffle so
def _metrics_separate(o):
    receita = (o.filter(F.col("status") != "canceled").groupBy("customer_id")
               .agg(F.round(F.sum("amount"), 2).alias("receita")))
    cancelados = o.filter(F.col("status") == "canceled").groupBy("customer_id").agg(F.count("*").alias("cancelados"))
    app = o.filter(F.col("channel") == "app").groupBy("customer_id").agg(F.count("*").alias("pedidos_app"))
    ultima = o.groupBy("customer_id").agg(F.max("order_ts").alias("ultima_compra"))
    return (ultima.join(receita, "customer_id", "left")
            .join(cancelados, "customer_id", "left")
            .join(app, "customer_id", "left")
            .fillna(0, subset=["cancelados", "pedidos_app"]))


def _metrics_one_pass(o):
    return o.groupBy("customer_id").agg(
        F.max("order_ts").alias("ultima_compra"),
        F.round(F.sum(F.when(F.col("status") != "canceled", F.col("amount"))), 2).alias("receita"),
        F.count_if(F.col("status") == "canceled").alias("cancelados"),
        F.count_if(F.col("channel") == "app").alias("pedidos_app"),
    )


def by_channel():  # funcao: um Window so pode ser criado com a SparkSession ja ligada
    return Window.partitionBy("customer_id", "channel").orderBy("order_ts", "order_id")

# ---------------------------------------------------------------- D. nao peca um shuffle a toa
def global_order():
    return Window.orderBy("order_ts", "order_id")


def _check_ids(t, before: DataFrame, after: DataFrame) -> str:
    with described(t.spark, "conferindo os ids"):
        b = before.agg(F.min("seq"), F.max("seq"), F.count_distinct("seq")).first()
        a = after.agg(F.min("seq"), F.max("seq"), F.count_distinct("seq")).first()
    return (f"antes: {b[2]:,} ids unicos de {b[0]} a {b[1]:,} (sem buracos) | "
            f"depois: {a[2]:,} ids unicos de {a[0]} a {a[1]:,} (com buracos)")


EXPERIMENTS = [
    Experiment(
        1, "Broadcast join", "A. nao mova o lado grande",
        "Receita por categoria (orders x products, 5 mil produtos).",
        before=lambda t: _revenue_by_category(t.orders, t.products),
        after=lambda t: _revenue_by_category(t.orders, F.broadcast(t.products)),
        why="Sort-merge join shuffla os DOIS lados pela chave. Com broadcast, products (pequena) e copiada "
            "inteira para cada executor e cada particao de orders faz o join no lugar: o lado grande nao se mexe. "
            "Sobra so o shuffle minusculo do groupBy(category), ja pre-agregado.",
        keys=["category"],
    ),
    Experiment(
        2, "Bucketing", "A. nao mova o lado grande",
        "Pedidos enriquecidos com estado e segmento do cliente (orders x customers, as duas 'grandes').",
        before=lambda t: t.orders.join(t.customers, "customer_id").select(ENRICHED),
        after=lambda t: (t.spark.table("lab_orders_bucketed")
                         .join(t.spark.table("lab_customers_bucketed"), "customer_id").select(ENRICHED)),
        why="As duas tabelas foram gravadas com bucketBy(8, 'customer_id'): os arquivos ja estao divididos pelo "
            "mesmo hash que o join usaria. O Spark le o bucket i de cada lado na mesma task, sem Exchange. "
            "O shuffle e pago uma vez, na escrita, e todo join seguinte por customer_id sai de graca.",
        keys=["order_id"],
        setup=_setup_bucketing,
    ),
    Experiment(
        3, "Agregar antes do join", "B. mova menos dados",
        "Receita por estado do cliente.",
        before=lambda t: (t.orders.join(t.customers, "customer_id")
                          .groupBy("state").agg(F.round(F.sum("amount"), 2).alias("receita"))),
        after=lambda t: (t.orders.groupBy("customer_id").agg(F.sum("amount").alias("receita"))
                         .join(t.customers, "customer_id")
                         .groupBy("state").agg(F.round(F.sum("receita"), 2).alias("receita"))),
        why="Antes, os 5 milhoes de pedidos atravessam o shuffle do join. Depois, cada particao soma os pedidos "
            "por cliente ANTES do shuffle (agregacao parcial): no maximo 1 linha por cliente por particao. "
            "E o join reaproveita o particionamento do groupBy(customer_id): orders nao e shufflado de novo.",
        keys=["state"],
    ),
    Experiment(
        4, "Agregacao que combina no mapa", "B. mova menos dados",
        "Receita por produto.",
        before=lambda t: t.orders.groupBy("product_id").agg(
            F.round(F.aggregate(F.collect_list("amount"), F.lit(0.0), lambda acc, x: acc + x), 2).alias("receita")),
        after=lambda t: t.orders.groupBy("product_id").agg(F.round(F.sum("amount"), 2).alias("receita")),
        why="sum/count/min/max combinam valores parciais: cada particao manda 1 linha por produto para o shuffle "
            "(HashAggregate partial -> Exchange -> HashAggregate final). collect_list precisa de TODOS os valores "
            "do outro lado, entao todos os 5 milhoes viajam.",
        keys=["product_id"],
    ),
    Experiment(
        5, "RDD: reduceByKey x groupByKey", "B. mova menos dados",
        f"Receita por produto em RDD (primeiro {_RDD_ROWS:,} pedidos).",
        before=_rdd_group_by_key,
        after=_rdd_reduce_by_key,
        why="O classico de entrevista. groupByKey manda cada par (produto, valor) para o shuffle; reduceByKey soma "
            "dentro de cada particao primeiro (map-side combine). E o mesmo mecanismo do experimento 4.",
        check=_check_rdd,
    ),
    Experiment(
        6, "count distinct exato x aproximado", "B. mova menos dados",
        "Clientes distintos por produto.",
        before=lambda t: t.orders.groupBy("product_id").agg(F.count_distinct("customer_id").alias("clientes")),
        after=lambda t: t.orders.groupBy("product_id").agg(F.approx_count_distinct("customer_id").alias("clientes")),
        why="O distinct exato precisa de 2 shuffles: primeiro por (product_id, customer_id) para deduplicar, depois "
            "por product_id para contar. O aproximado (HyperLogLog++) resume cada grupo num sketch de poucos "
            "bytes antes do shuffle: 1 Exchange so, em troca de ~5% de erro.",
        check=_check_approx,
    ),
    Experiment(
        7, "Uma passada so: agregacao condicional", "C. faca um shuffle so",
        "Metricas por cliente: ultima compra, receita, cancelados e pedidos no app.",
        before=lambda t: _metrics_separate(t.orders),
        after=lambda t: _metrics_one_pass(t.orders),
        why="Um DataFrame por metrica = 4 leituras, 4 shuffles e 3 joins (com Sort). Um groupBy com "
            "sum(when(...)) e count_if calcula tudo numa passada: 1 leitura, 1 shuffle, nenhum join.",
        keys=["customer_id"],
    ),
    Experiment(
        8, "Reaproveitar o particionamento", "C. faca um shuffle so",
        "Numerar as compras de cada cliente por canal e juntar os dados do cliente.",
        before=lambda t: (t.orders
                          .withColumn("n_no_canal", F.row_number().over(by_channel()))
                          .join(t.customers, "customer_id")),
        after=lambda t: (t.orders.repartition("customer_id")
                         .withColumn("n_no_canal", F.row_number().over(by_channel()))
                         .join(t.customers, "customer_id")),
        why="A janela exige os dados agrupados por (customer_id, channel) e o join por customer_id. Antes o Spark "
            "shuffla orders duas vezes. Particionar por customer_id satisfaz as DUAS exigencias (todas as linhas de "
            "um cliente, de qualquer canal, ficam na mesma particao): orders e shufflado uma vez so.",
        keys=["order_id"],
    ),
    Experiment(
        9, "ID sequencial sem janela global", "D. nao peca um shuffle a toa",
        "Dar um id unico para cada pedido.",
        before=lambda t: t.orders.withColumn("seq", F.row_number().over(global_order())),
        after=lambda t: t.orders.withColumn("seq", F.monotonically_increasing_id()),
        why="Window sem partitionBy manda TODAS as linhas para uma unica particao (o Spark ate avisa: 'No Partition "
            "Defined for Window operation!'). monotonically_increasing_id e unico sem shuffle (id da particao nos "
            "bits altos), mas com buracos. Precisa de 1..N sem buracos? rdd.zipWithIndex() tambem nao shuffla.",
        check=_check_ids,
    ),
    Experiment(
        10, "Ordenar so dentro da particao", "D. nao peca um shuffle a toa",
        "Gravar os pedidos ordenados por data (para compressao e data skipping por min/max).",
        before=lambda t: t.orders.orderBy("order_ts"),
        after=lambda t: t.orders.sortWithinPartitions("order_ts"),
        why="orderBy e uma ordenacao GLOBAL: amostra os dados, faz um shuffle por faixas (rangepartitioning) e "
            "ordena. Para gravar arquivos ordenados basta cada arquivo estar ordenado: sortWithinPartitions "
            "ordena cada particao no lugar, sem shuffle.",
        keys=["order_id"],
    ),
    Experiment(
        11, "Menos arquivos: coalesce x repartition", "D. nao peca um shuffle a toa",
        "Juntar a saida em 2 arquivos.",
        before=lambda t: t.orders.repartition(2),
        after=lambda t: t.orders.coalesce(2),
        why="repartition(n) redistribui tudo (round-robin) com shuffle. coalesce(n) so junta particoes vizinhas, "
            "sem shuffle. Cuidado: o coalesce reduz o paralelismo do stage inteiro; se ha muito trabalho antes, "
            "repartition pode sair mais rapido mesmo shufflando.",
        keys=["order_id"],
    ),
]


@dataclass
class Result:
    exp: Experiment
    before: Measure
    after: Measure
    check: str = ""
    setup: list[Measure] | None = None


def run(exp: Experiment, t, repeat: int = 1, verify: bool = True, plans: bool = False) -> Result:
    setup = exp.setup(t) if exp.setup else None
    before_q, after_q = exp.before(t), exp.after(t)
    mb = best_of(before_q, f"{exp.num}. {exp.title} - antes", repeat)
    ma = best_of(after_q, f"{exp.num}. {exp.title} - depois", repeat)
    msg = ""
    if verify and exp.check:
        # DataFrames sao conferidos no Spark; funcoes (RDD) pelo que devolveram
        msg = exp.check(t, before_q, after_q) if isinstance(before_q, DataFrame) else exp.check(t, mb, ma)
    elif verify and exp.keys:
        msg = same_result(before_q, after_q, exp.keys)
    res = Result(exp, mb, ma, msg, setup)
    print(report(res, plans))
    return res


def report(r: Result, plans: bool = False) -> str:
    e = r.exp
    out = [f"\n{'=' * 78}", f"{e.num}. {e.title}   [{e.principle}]", f"pergunta: {e.question}", ""]
    if r.setup:
        out += [f"preparo (uma vez): {m.label.split(' - ')[-1]}: {m.seconds:.1f} s, "
                f"shuffle {fmt_bytes(m.shuffle_write)}" for m in r.setup] + [""]
    if plans:
        out += ["plano final ANTES:", r.before.plan, "", "plano final DEPOIS:", r.after.plan, ""]
    out += [side_by_side(r.before, r.after)]
    if r.check:
        out += [f"conferencia: {r.check}"]
    out += ["", "por que: " + e.why]
    return "\n".join(out)


def _arrow(before, after) -> str:
    return "-" if before is None else f"{before} -> {after}"


def summary(results: list[Result], markdown: bool = False) -> str:
    if markdown:
        lines = ["| # | Experimento | Shuffle antes | Shuffle depois | Exchange | Tempo antes | Tempo depois |",
                 "|---|---|---:|---:|:---:|---:|---:|"]
        for r in results:
            b, a = r.before, r.after
            lines.append(f"| {r.exp.num} | {r.exp.title} | {fmt_bytes(b.shuffle_write)} | "
                         f"{fmt_bytes(a.shuffle_write)} | {_arrow(b.exchanges, a.exchanges)} | "
                         f"{b.seconds:.1f} s | {a.seconds:.1f} s |")
        return "\n".join(lines)
    lines = [f"\n{'=' * 78}", "RESUMO", f"{'#':>2}  {'experimento':<40}{'shuffle antes -> depois':>24}"
             f"{'Exchange':>10}{'tempo':>16}"]
    for r in results:
        b, a = r.before, r.after
        lines.append(f"{r.exp.num:>2}  {r.exp.title:<40}"
                     f"{fmt_bytes(b.shuffle_write) + ' -> ' + fmt_bytes(a.shuffle_write):>24}"
                     f"{_arrow(b.exchanges, a.exchanges):>10}"
                     f"{f'{b.seconds:.1f}s -> {a.seconds:.1f}s':>16}")
    return "\n".join(lines)


def _warmup(t) -> None:
    """Aquece a JVM (JIT, codegen) para o primeiro experimento nao pagar sozinho esse custo."""
    o = t.orders
    with described(t.spark, "aquecimento"):
        (o.join(t.customers, "customer_id").groupBy("state").count()
         .union(o.withColumn("n", F.row_number().over(by_channel())).groupBy("channel").count())
         .write.format("noop").mode("overwrite").save())


def main(argv: list[str] | None = None) -> list[Result]:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", help="numeros dos experimentos, ex.: 1,3,8")
    ap.add_argument("--repeat", type=int, default=1, help="executa cada versao N vezes e usa a mais rapida")
    ap.add_argument("--plans", action="store_true", help="mostra o plano fisico final de cada versao")
    ap.add_argument("--no-verify", action="store_true", help="nao confere se antes e depois dao o mesmo resultado")
    ap.add_argument("--markdown", action="store_true", help="imprime o resumo final como tabela Markdown")
    ap.add_argument("--orders", type=int, help="tamanho da base (padrao: a base atual, ou 5 milhoes)")
    args = ap.parse_args(argv)

    only = {int(x) for x in args.only.split(",")} if args.only else None
    spark = lab_session()
    t = tables(spark, args.orders)
    print(f"Spark {spark.version} | {spark.sparkContext.defaultParallelism} nucleos | "
          f"orders={t.orders.count():,} customers={t.customers.count():,} products={t.products.count():,}")
    print(f"Spark UI: {spark.sparkContext.uiWebUrl} (na aba SQL / DataFrame cada query tem o nome do experimento)")
    _warmup(t)
    results = [run(e, t, args.repeat, not args.no_verify, args.plans)
               for e in EXPERIMENTS if only is None or e.num in only]
    print(summary(results, args.markdown))
    return results


if __name__ == "__main__":
    main()
