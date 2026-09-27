"""Modulo 06 - Structured Streaming."""
from pyspark.sql import Window
from pyspark.sql import functions as F

from sparklab.check import exercise
from sparklab.paths import STREAM_IN
from sparklab.streaming import read_events_stream, reset
from sparklab.tables import SCHEMAS


def _batch_events(spark):
    return spark.read.schema(SCHEMAS["events"]).json(str(STREAM_IN))


# ex1 - agregacao simples, memory sink, complete mode
@exercise("m06.ex1",
          hint="stream.groupBy('event_type').count().writeStream.format('memory').queryName('m06_counts')"
               ".outputMode('complete').trigger(availableNow=True).start(); q.awaitTermination()")
def _(spark):
    return _batch_events(spark).groupBy("event_type").count()


def reference_m06_ex1(spark):
    q = (read_events_stream(spark).groupBy("event_type").count()
         .writeStream.format("memory").queryName("m06_counts")
         .outputMode("complete").trigger(availableNow=True).start())
    q.awaitTermination()
    return spark.table("m06_counts")


# ex2 - janelas + watermark, append para Delta
@exercise("m06.ex2", kind="validate",
          hint="withWatermark('event_ts', '15 minutes').groupBy(F.window('event_ts', '10 minutes'), 'event_type')"
               ".count(), outputMode('append'), format('delta'), checkpointLocation")
def _(spark, answer):
    from delta.tables import DeltaTable

    if not DeltaTable.isDeltaTable(spark, str(answer)):
        return [f"{answer} nao e uma tabela Delta."]
    got = spark.read.format("delta").load(str(answer))
    need = {"window_start", "event_type", "count"}
    if missing := need - set(got.columns):
        return [f"Colunas faltando: {sorted(missing)} (use window.start AS window_start)"]
    errors = []
    if got.count() == 0:
        return ["A tabela esta vazia: o stream rodou?"]
    if got.filter(F.minute("window_start") % 10 != 0).count():
        errors.append("window_start deveria estar alinhado a janelas de 10 minutos.")
    if got.groupBy("window_start", "event_type").count().filter("count > 1").count():
        errors.append("Ha (window_start, event_type) duplicados: em append mode cada janela sai uma vez so.")
    full = (_batch_events(spark).groupBy(F.window("event_ts", "10 minutes").start.alias("window_start"))
            .count())
    emitted = got.select("window_start").distinct().count()
    if emitted >= full.count():
        errors.append("Todas as janelas foram emitidas; com watermark em append mode as ultimas janelas "
                      "ainda deveriam estar abertas. Voce usou withWatermark + outputMode('append')?")
    return errors


def reference_m06_ex2(spark):
    ckpt, out = reset("m06_windows")
    q = (read_events_stream(spark)
         .withWatermark("event_ts", "15 minutes")
         .groupBy(F.window("event_ts", "10 minutes"), "event_type").count()
         .select(F.col("window.start").alias("window_start"), "event_type", "count")
         .writeStream.format("delta").outputMode("append")
         .option("checkpointLocation", ckpt)
         .trigger(availableNow=True).start(out))
    q.awaitTermination()
    return out


# ex3 - foreachBatch + MERGE (ultimo evento por cliente)
@exercise("m06.ex3", kind="validate",
          hint="Em foreachBatch: dedup do micro-batch (row_number por customer_id), depois MERGE com condicao "
               "de update so quando (s.event_ts, s.event_id) for mais novo que o da tabela")
def _(spark, answer):
    from delta.tables import DeltaTable

    if not DeltaTable.isDeltaTable(spark, str(answer)):
        return [f"{answer} nao e uma tabela Delta."]
    got = spark.read.format("delta").load(str(answer))
    if missing := {"customer_id", "event_id", "event_type", "event_ts"} - set(got.columns):
        return [f"Colunas faltando: {sorted(missing)}"]
    w = Window.partitionBy("customer_id").orderBy(F.desc("event_ts"), F.desc("event_id"))
    exp = (_batch_events(spark).withColumn("rn", F.row_number().over(w)).filter("rn = 1")
           .select("customer_id", "event_id"))
    errors = []
    if (n := got.count()) != (e := exp.count()):
        errors.append(f"Esperava {e} clientes (1 linha por cliente), vieram {n}.")
    wrong = exp.join(got.select("customer_id", "event_id"), ["customer_id", "event_id"], "left_anti").count()
    if wrong:
        errors.append(f"{wrong} clientes nao estao com o evento mais recente. Eventos atrasados nao podem "
                      "sobrescrever eventos mais novos!")
    return errors


def reference_m06_ex3(spark):
    from delta.tables import DeltaTable

    ckpt, out = reset("m06_last_event")
    (spark.createDataFrame([], "customer_id INT, event_id INT, event_type STRING, event_ts TIMESTAMP")
     .write.format("delta").save(out))

    def upsert(batch, batch_id):
        w = Window.partitionBy("customer_id").orderBy(F.desc("event_ts"), F.desc("event_id"))
        latest = (batch.withColumn("rn", F.row_number().over(w)).filter("rn = 1")
                  .select("customer_id", "event_id", "event_type", "event_ts"))
        (DeltaTable.forPath(spark, out).alias("t")
         .merge(latest.alias("s"), "t.customer_id = s.customer_id")
         .whenMatchedUpdateAll(condition="s.event_ts > t.event_ts OR "
                                         "(s.event_ts = t.event_ts AND s.event_id > t.event_id)")
         .whenNotMatchedInsertAll()
         .execute())

    q = (read_events_stream(spark).writeStream.foreachBatch(upsert)
         .option("checkpointLocation", ckpt).trigger(availableNow=True).start())
    q.awaitTermination()
    return out
