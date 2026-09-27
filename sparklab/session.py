"""SparkSession do laboratorio: local, com Delta Lake e configuracoes didaticas."""
from __future__ import annotations

from sparklab.paths import DATA, TOOLS, ensure_env

_spark = None


def get_spark(app_name: str = "spark-lab", shuffle_partitions: int = 8, **conf):
    """Retorna (ou cria) a SparkSession compartilhada.

    - local[*]: usa todos os nucleos da maquina
    - shuffle_partitions baixo (8): o default 200 e exagerado para dados locais
    - Spark UI em http://localhost:4040
    """
    global _spark
    if _spark is not None and not _spark.sparkContext._jsc.sc().isStopped():
        return _spark

    ensure_env()
    from pyspark.sql import SparkSession
    from delta import configure_spark_with_delta_pip

    builder = (
        SparkSession.builder.appName(app_name)
        .master("local[*]")
        .config("spark.driver.host", "127.0.0.1")
        .config("spark.driver.bindAddress", "127.0.0.1")
        .config("spark.driver.memory", "4g")
        .config("spark.sql.shuffle.partitions", str(shuffle_partitions))
        .config("spark.sql.adaptive.enabled", "true")
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.sql.warehouse.dir", (DATA / "warehouse").as_uri())
        .config("spark.jars.ivy", str(TOOLS / "ivy"))
        .config("spark.ui.showConsoleProgress", "false")
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
        .config("spark.databricks.delta.retentionDurationCheck.enabled", "false")
    )
    for k, v in conf.items():
        builder = builder.config(k.replace("__", "."), str(v))

    _spark = configure_spark_with_delta_pip(builder).getOrCreate()
    _spark.sparkContext.setLogLevel("WARN")
    return _spark


def _smoke_test() -> None:
    import shutil

    spark = get_spark("smoke-test")
    print("Spark", spark.version, "| Java", spark.sparkContext._jvm.System.getProperty("java.version"))
    tmp = DATA / "_smoke"
    shutil.rmtree(tmp, ignore_errors=True)
    df = spark.range(1000).selectExpr("id", "id % 7 AS grupo")
    df.write.parquet(str(tmp / "parquet"))
    assert spark.read.parquet(str(tmp / "parquet")).count() == 1000
    df.write.format("delta").save(str(tmp / "delta"))
    assert spark.read.format("delta").load(str(tmp / "delta")).count() == 1000
    shutil.rmtree(tmp, ignore_errors=True)
    print("OK: Parquet e Delta funcionando. Spark UI: http://localhost:4040")
    spark.stop()


if __name__ == "__main__":
    _smoke_test()
