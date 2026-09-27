"""Modulo 05 - Lakehouse com Delta Lake."""
from pyspark.sql import functions as F

from sparklab.check import exercise
from sparklab.paths import LAKE
from sparklab.tables import read

CUSTOMERS_DELTA = LAKE / "m05_customers"
EVENTS_DELTA = LAKE / "m05_events"
DIM_CUSTOMERS = LAKE / "m05_dim_customers"


def _is_delta(spark, path) -> bool:
    from delta.tables import DeltaTable
    return DeltaTable.isDeltaTable(spark, str(path))


def _history_ops(spark, path) -> list[str]:
    from delta.tables import DeltaTable
    return [r.operation for r in DeltaTable.forPath(spark, str(path)).history().collect()]


# ex1 - criar tabela Delta
@exercise("m05.ex1", kind="validate",
          hint="read(spark, 'customers').dropDuplicates().write.format('delta').mode('overwrite').save(caminho)")
def _(spark, answer):
    if not _is_delta(spark, answer):
        return [f"{answer} nao e uma tabela Delta."]
    n = spark.read.format("delta").load(str(answer)).count()
    return [] if n == 5000 else [f"Esperava 5000 clientes (sem duplicatas), a tabela tem {n}."]


def reference_m05_ex1(spark):
    read(spark, "customers").dropDuplicates().write.format("delta").mode("overwrite").save(str(CUSTOMERS_DELTA))
    return str(CUSTOMERS_DELTA)


# ex2 - MERGE (upsert)
@exercise("m05.ex2", kind="validate",
          hint="DeltaTable.forPath(spark, caminho).alias('t').merge(updates.alias('s'), 't.customer_id = "
               "s.customer_id').whenMatchedUpdate(set={...}).whenNotMatchedInsert(values={...}).execute()")
def _(spark, answer):
    if not _is_delta(spark, answer):
        return [f"{answer} nao e uma tabela Delta."]
    errors = []
    t = spark.read.format("delta").load(str(answer))
    if (n := t.count()) != 5050:
        errors.append(f"Esperava 5050 clientes apos o MERGE (5000 + 50 novos), a tabela tem {n}.")
    upd = read(spark, "customer_updates").select("customer_id", "segment", "city")
    diff = upd.join(t.select("customer_id", "segment", "city"), ["customer_id", "segment", "city"], "left_anti")
    if (d := diff.count()) > 0:
        errors.append(f"{d} clientes de customer_updates nao estao com segment/city atualizados.")
    if "MERGE" not in _history_ops(spark, answer):
        errors.append("O historico da tabela nao tem uma operacao MERGE.")
    return errors


def reference_m05_ex2(spark):
    from delta.tables import DeltaTable

    path = reference_m05_ex1(spark)
    updates = read(spark, "customer_updates").drop("updated_at")
    (DeltaTable.forPath(spark, path).alias("t")
     .merge(updates.alias("s"), "t.customer_id = s.customer_id")
     .whenMatchedUpdateAll()
     .whenNotMatchedInsertAll()
     .execute())
    return path


# ex3 - time travel
@exercise("m05.ex3",
          hint="spark.read.format('delta').option('versionAsOf', 0).load(caminho)")
def _(spark):
    return read(spark, "customers").dropDuplicates()


# ex4 - schema evolution
@exercise("m05.ex4", kind="validate",
          hint="novo_df.write.format('delta').mode('append').option('mergeSchema', 'true').save(caminho)")
def _(spark, answer):
    if not _is_delta(spark, answer):
        return [f"{answer} nao e uma tabela Delta."]
    df = spark.read.format("delta").load(str(answer))
    errors = []
    if "is_mobile" not in df.columns:
        errors.append("A tabela deveria ter a nova coluna is_mobile.")
    elif df.filter("is_mobile IS NULL").count() == 0:
        errors.append("As linhas antigas deveriam ter is_mobile = NULL (o append so traz linhas novas).")
    if len(_history_ops(spark, answer)) < 2:
        errors.append("Esperava pelo menos 2 versoes (escrita inicial + append com schema novo).")
    return errors


def reference_m05_ex4(spark):
    path = str(EVENTS_DELTA)
    events = read(spark, "events")
    events.filter("event_ts < '2025-06-15'").write.format("delta").mode("overwrite") \
        .option("overwriteSchema", "true").save(path)
    (events.filter("event_ts >= '2025-06-15'")
     .withColumn("is_mobile", F.col("event_id") % 2 == 0)
     .write.format("delta").mode("append").option("mergeSchema", "true").save(path))
    return path


# ex5 - SCD tipo 2
def _initial_dim(spark):
    return read(spark, "customers").dropDuplicates().select(
        "customer_id", "segment", "city",
        F.lit("2024-12-31").cast("date").alias("valid_from"),
        F.lit(None).cast("date").alias("valid_to"),
        F.lit(True).alias("is_current"),
    )


@exercise("m05.ex5", kind="validate",
          hint="1) MERGE fechando as versoes atuais que mudaram (valid_to = updated_at, is_current = false); "
               "2) append das versoes novas (mudadas + clientes novos) com is_current = true")
def _(spark, answer):
    if not _is_delta(spark, answer):
        return [f"{answer} nao e uma tabela Delta."]
    dim = spark.read.format("delta").load(str(answer))
    need = {"customer_id", "segment", "city", "valid_from", "valid_to", "is_current"}
    if missing := need - set(dim.columns):
        return [f"Colunas faltando: {sorted(missing)}"]
    errors = []
    base = read(spark, "customers").dropDuplicates().select("customer_id", "segment", "city")
    upd = read(spark, "customer_updates").select("customer_id", "segment", "city")
    changed = (upd.alias("u").join(base.alias("b"), "customer_id")
               .filter("u.segment <> b.segment OR u.city <> b.city").count())

    current = dim.filter("is_current")
    if (n := current.count()) != 5050:
        errors.append(f"Esperava 5050 linhas atuais (is_current = true), vieram {n}.")
    if (d := current.groupBy("customer_id").count().filter("count > 1").count()) > 0:
        errors.append(f"{d} clientes tem mais de uma versao atual.")
    closed = dim.filter("NOT is_current")
    if (c := closed.count()) != changed:
        errors.append(f"Esperava {changed} versoes fechadas (clientes que realmente mudaram), vieram {c}.")
    if closed.filter("valid_to IS NULL").count() > 0:
        errors.append("Versoes fechadas precisam de valid_to preenchido.")
    stale = upd.join(current, ["customer_id", "segment", "city"], "left_anti").count()
    if stale:
        errors.append(f"{stale} clientes nao estao com a versao atual igual a customer_updates.")
    return errors


def reference_m05_ex5(spark):
    from delta.tables import DeltaTable

    path = str(DIM_CUSTOMERS)
    _initial_dim(spark).write.format("delta").mode("overwrite").option("overwriteSchema", "true").save(path)
    dim = DeltaTable.forPath(spark, path)
    upd = read(spark, "customer_updates")
    current = spark.read.format("delta").load(path).filter("is_current")

    # linhas que realmente mudaram ou sao novas
    changes = (upd.alias("u")
               .join(current.alias("c"), "customer_id", "left")
               .filter("c.customer_id IS NULL OR u.segment <> c.segment OR u.city <> c.city")
               .select("customer_id", "u.segment", "u.city", "u.updated_at")
               .localCheckpoint())  # materializa antes do MERGE alterar a tabela lida acima

    (dim.alias("t")
     .merge(changes.alias("s"), "t.customer_id = s.customer_id AND t.is_current")
     .whenMatchedUpdate(set={"valid_to": "s.updated_at", "is_current": "false"})
     .execute())

    (changes.select("customer_id", "segment", "city",
                    F.col("updated_at").alias("valid_from"),
                    F.lit(None).cast("date").alias("valid_to"),
                    F.lit(True).alias("is_current"))
     .write.format("delta").mode("append").save(path))
    return path
