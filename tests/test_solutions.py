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

from sparklab import check as chk  # noqa: E402
from sparklab.session import get_spark  # noqa: E402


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
