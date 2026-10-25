"""Garante que cada solucao de referencia passa no check() e que respostas erradas falham.

    pytest tests -x            (tudo; ~5-10 min por causa do modulo de performance/streaming)
    pytest tests -k m03        (so um modulo)
"""
import importlib
import os
import tempfile

import pytest

# progresso dos testes vai para um banco temporario, nao para o do aluno
os.environ["SPARKLAB_PROGRESS_DB"] = os.path.join(tempfile.mkdtemp(), "progress.db")

from sparklab.session import get_spark  # noqa: E402

# o pacote sparklab exporta a funcao check, que esconde o modulo sparklab.check em `from sparklab import check`
chk = importlib.import_module("sparklab.check")


@pytest.fixture(scope="session")
def spark():
    s = get_spark("tests")
    yield s
    s.stop()


def reference_answer(spark, ex):
    if ex.kind == "validate":
        module = importlib.import_module(ex.fn.__module__)
        ref = getattr(module, "reference_" + ex.id.replace(".", "_"))
        return ref(spark)
    if ex.id == "m05.ex3":  # time travel: precisa da tabela criada no m05.ex1
        from sparklab.solutions.m05 import CUSTOMERS_DELTA
        return spark.read.format("delta").option("versionAsOf", 0).load(str(CUSTOMERS_DELTA))
    if ex.id == "m06.ex1":
        from sparklab.solutions.m06 import reference_m06_ex1
        return reference_m06_ex1(spark)
    return ex.fn(spark)


@pytest.mark.parametrize("ex_id", chk.all_ids())
def test_reference_passes(spark, ex_id):
    ex = chk.get(ex_id)
    assert chk.check(ex_id, reference_answer(spark, ex), spark=spark)


@pytest.mark.parametrize("ex_id", [i for i in chk.all_ids() if chk.get(i).kind == "df"])
def test_wrong_df_fails(spark, ex_id):
    expected = chk.get(ex_id).fn(spark)
    assert not chk.check(ex_id, expected.limit(1), spark=spark)
    assert not chk.check(ex_id, expected.drop(expected.columns[-1]), spark=spark)


def test_wrong_value_fails(spark):
    assert not chk.check("m01.ex1", 1, spark=spark)
    assert not chk.check("m04.ex1", spark.range(10), spark=spark)
    assert not chk.check("m05.ex1", "caminho/que/nao/existe", spark=spark)


def test_m08_slow_versions_fail(spark):
    """No laboratorio de shuffle o resultado certo nao basta: a versao que shuffla demais tem que reprovar."""
    from sparklab.shuffle.experiments import EXPERIMENTS, tables
    from sparklab.solutions.m08 import naive_revenue_by_state, slow_m08_ex3

    separate_metrics = next(e for e in EXPERIMENTS if e.num == 7).before(tables(spark))
    assert not chk.check("m08.ex1", naive_revenue_by_state(spark), spark=spark)
    assert not chk.check("m08.ex2", separate_metrics, spark=spark)
    assert not chk.check("m08.ex3", slow_m08_ex3(spark), spark=spark)
