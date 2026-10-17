# Curso de Spark, bem mastigado

Um curso do zero ao nível de entrevista, em português, escrito para ser feito **junto com o Spark Lab** (os notebooks
em `notebooks/`) e com os exercícios do app. Cada módulo tem a mesma estrutura:

1. **A ideia em uma frase**
2. **Analogia** para fixar
3. **Mão na massa** (código que você roda)
4. **O que acontece por dentro**
5. **Erros clássicos**
6. **Teste-se** (perguntas de entrevista)

> Versão de referência: Spark 4.x com PySpark. Tudo roda em `local[*]`, sem cluster.

| Módulo | Tema | Notebook do Lab |
|---|---|---|
| 0 | Como estudar e preparar o ambiente | `00_setup` |
| 1 | O que é Spark e como ele se organiza | `00_setup`, `01_fundamentos` |
| 2 | Execução preguiçosa: transformações e ações | `01_fundamentos` |
| 3 | DataFrames: ler, selecionar, transformar | `01_fundamentos`, `02_dataframe_sql` |
| 4 | Spark SQL e funções | `02_dataframe_sql` |
| 5 | Agregações e joins | `03_joins_window` |
| 6 | Window functions | `03_joins_window` |
| 7 | Shuffle, partições, cache e AQE | `04_performance` |
| 8 | Delta Lake | `05_lakehouse` |
| 9 | Structured Streaming | `06_streaming` |
| 10 | Projeto final e roteiro de entrevista | `07_projeto_final` |

---

## Módulo 0: Como estudar

**Ritmo sugerido:** 1 módulo por dia (60 a 90 min), 11 dias. Em cada um: leia, rode o código **digitando** (não cole),
quebre de propósito, depois faça o notebook correspondente.

**Regra de ouro do Spark:** sempre que escrever uma transformação, pergunte-se três coisas:
*isso gera shuffle? quantas partições sobram? o que o `explain()` mostra?*

Ambiente mínimo:

```python
from pyspark.sql import SparkSession, functions as F, Window

spark = (SparkSession.builder
         .master("local[*]")
         .appName("curso")
         .config("spark.sql.shuffle.partitions", "8")   # local: 200 é exagero
         .getOrCreate())
```

---

## Módulo 1: O que é Spark e como ele se organiza

### A ideia em uma frase
Spark pega um trabalho grande sobre dados, **divide em pedaços** (partições), e executa os pedaços **em paralelo** em
várias máquinas (ou núcleos), juntando o resultado.

### Analogia
Uma cozinha com um **chef** e vários **cozinheiros**. O chef (driver) lê o pedido, monta o plano e distribui tarefas.
Cada cozinheiro (executor) trabalha numa bancada com uma parte dos ingredientes. Quando o prato precisa de ingredientes
de bancadas diferentes (um join, um group by), os cozinheiros têm que **trocar ingredientes entre si**. Essa troca é o
**shuffle**, e é a parte cara.

### Peças

| Peça | Papel |
|---|---|
| **Driver** | Roda seu programa, constrói o plano, agenda as tarefas, junta resultados pequenos. |
| **Executor** | Processo que executa tarefas e guarda dados em memória/disco. |
| **Cluster manager** | Entrega máquinas ao Spark (YARN, Kubernetes, standalone; no Databricks já vem pronto). |
| **Partição** | Pedaço dos dados. **Uma tarefa processa uma partição.** |
| **Task** | Unidade de trabalho: uma partição, um estágio. |
| **Stage** | Conjunto de tarefas que roda sem precisar de shuffle no meio. |
| **Job** | O que uma **ação** dispara; é composto por stages. |

Hierarquia para decorar: **Job → Stages → Tasks**. Um stage termina onde há um shuffle.

### Mão na massa

```python
df = spark.range(0, 10_000_000)            # 1 coluna "id"
print(df.rdd.getNumPartitions())            # quantas partições?
df.groupBy((F.col("id") % 10).alias("k")).count().show()
```

Abra a Spark UI (`http://localhost:4040`) e veja: 1 job, 2 stages (antes e depois do shuffle do `groupBy`).

### O que acontece por dentro
1. Você escreve código na API de DataFrame ou SQL.
2. O **Catalyst** (otimizador) transforma em plano lógico, otimiza e escolhe o plano físico.
3. O **Tungsten** gera código eficiente e gerencia memória fora do heap.
4. O driver quebra o plano físico em stages e tasks e manda para os executors.

### Erros clássicos
- Achar que Spark é "pandas grande". Ele é **distribuído e preguiçoso**; pensar linha a linha vira UDF lenta.
- Usar `collect()` em tabela grande: traz tudo para o driver e estoura memória.
- Deixar `spark.sql.shuffle.partitions` no padrão (200) em dados pequenos: 200 tarefas minúsculas.

### Teste-se
1. Qual a diferença entre driver e executor?
2. O que define o fim de um stage?
3. Quantas tasks tem um stage com 12 partições?
4. Por que o Catalyst consegue otimizar DataFrame mas não uma função Python opaca?

---

## Módulo 2: Execução preguiçosa (lazy)

### A ideia em uma frase
**Transformações** só descrevem o que fazer; **ações** é que mandam executar de verdade.

### Analogia
Uma lista de compras vs. ir ao mercado. Escrever a lista (transformações) é instantâneo. Só quando você sai de casa
(ação) o trabalho acontece, e sabendo a lista inteira você escolhe o melhor trajeto (otimização).

### Tabela de referência

| Transformações (preguiçosas) | Ações (executam) |
|---|---|
| `select`, `filter`/`where`, `withColumn`, `drop` | `show`, `collect`, `take`, `first` |
| `groupBy().agg`, `join`, `orderBy`, `distinct` | `count`, `write.*` |
| `union`, `repartition`, `coalesce` | `foreach`, `toPandas` |

### Narrow vs wide
- **Narrow** (estreita): cada partição de saída depende de **uma** partição de entrada. Ex.: `filter`, `select`,
  `withColumn`. Sem shuffle, barata.
- **Wide** (larga): a saída depende de **várias** partições. Ex.: `groupBy`, `join`, `distinct`, `orderBy`,
  `repartition`. Exige shuffle, cria novo stage.

### Mão na massa

```python
df = spark.range(1_000_000).withColumn("par", F.col("id") % 2 == 0)

filtrado = df.filter("par")               # nada executou ainda
agrupado = filtrado.groupBy("par").count()  # nada executou ainda
agrupado.explain()                        # mostra o plano, sem rodar
agrupado.show()                           # AGORA executa
```

### O que acontece por dentro
Cada transformação adiciona um nó ao **plano lógico** (um grafo/linhagem). Nada é calculado. Na ação, o Catalyst
otimiza o plano inteiro, por exemplo empurrando o `filter` para perto da leitura (*predicate pushdown*) e lendo só as
colunas necessárias (*column pruning*).

Consequência prática: **cada ação recalcula tudo desde o início**, a menos que você use `cache()` (módulo 7).

### Erros clássicos
- Chamar `count()` e depois `show()` no mesmo DataFrame sem cache: duas execuções completas.
- Achar que `df.filter(...)` "falhou" por não ter erro de dados na hora. Erros de dados só aparecem na ação.
- Usar `df.show()` para "debugar" no meio de um pipeline longo e pagar o custo todas as vezes.

### Teste-se
1. `df.select("a").filter("a > 1")` executa alguma coisa? Por quê?
2. Por que `orderBy` é wide e `filter` é narrow?
3. O que é predicate pushdown?

---

## Módulo 3: DataFrames, o dia a dia

### A ideia em uma frase
Um DataFrame é uma **tabela distribuída com esquema** (colunas nomeadas e tipadas), imutável: toda operação devolve um
DataFrame novo.

### Leitura com esquema explícito

```python
from pyspark.sql import types as T

schema = T.StructType([
    T.StructField("pedido_id", T.LongType(), False),
    T.StructField("cliente_id", T.LongType(), True),
    T.StructField("valor", T.DecimalType(12, 2), True),
    T.StructField("criado_em", T.TimestampType(), True),
    T.StructField("status", T.StringType(), True),
])

pedidos = (spark.read
           .schema(schema)                   # evita varrer o arquivo para inferir
           .option("header", True)
           .csv("dados/pedidos.csv"))
```

**Por que esquema explícito?** `inferSchema` lê o arquivo duas vezes e adivinha tipos (um `0123` vira inteiro e perde
o zero). Em produção, sempre declare.

### Operações essenciais

```python
pedidos.select("pedido_id", "valor")                      # escolher colunas
pedidos.filter((F.col("status") == "PAGO") & (F.col("valor") > 100))
pedidos.withColumn("valor_com_taxa", F.col("valor") * 1.05)
pedidos.withColumnRenamed("criado_em", "data_pedido")
pedidos.drop("status")
pedidos.dropDuplicates(["pedido_id"])
pedidos.orderBy(F.col("valor").desc())
```

Atenção ao **parêntese** em condições compostas: `&` e `|` têm precedência maior que `==` e `>` em Python.

### Condicional e nulos

```python
pedidos.withColumn(
    "faixa",
    F.when(F.col("valor") >= 500, "alto")
     .when(F.col("valor") >= 100, "medio")
     .otherwise("baixo"))

pedidos.na.fill({"status": "DESCONHECIDO"})
pedidos.filter(F.col("cliente_id").isNull())
F.coalesce(F.col("a"), F.col("b"), F.lit(0))              # primeiro não nulo
```

**Nulo em Spark é "desconhecido"**, não valor: `NULL = NULL` dá `NULL` (não verdadeiro). Use `isNull()`,
`eqNullSafe` ou `<=>` no SQL.

### Escrita

```python
(pedidos.write
    .mode("overwrite")                   # append | overwrite | ignore | error
    .partitionBy("status")               # pasta por valor: use coluna de BAIXA cardinalidade
    .parquet("saida/pedidos"))
```

### O que acontece por dentro
- **Parquet** é colunar e comprimido: lê só as colunas pedidas e usa estatísticas por bloco para pular dados.
  É o formato padrão do ecossistema (e base do Delta).
- `partitionBy` cria diretórios `status=PAGO/`. Filtrar por `status` lê só aquela pasta (*partition pruning*).

### Erros clássicos
- `partitionBy` em coluna de alta cardinalidade (ex.: `cliente_id`): milhões de pastas minúsculas.
- Usar `==` com `None` em vez de `isNull()`.
- Esquecer que `mode("overwrite")` apaga o destino inteiro (no Delta, use `replaceWhere` ou `MERGE`).

### Teste-se
1. Por que declarar o schema na leitura?
2. Qual o resultado de `NULL = NULL` e `NULL AND false`?
3. Quando `partitionBy` ajuda e quando atrapalha?
4. Por que Parquet é melhor que CSV para análise?

---

## Módulo 4: Spark SQL e funções

### A ideia em uma frase
SQL e DataFrame API são **duas formas de escrever o mesmo plano**; escolha a mais legível para cada trecho.

### Mão na massa

```python
pedidos.createOrReplaceTempView("pedidos")

spark.sql("""
    SELECT status,
           COUNT(*)            AS qtd,
           ROUND(SUM(valor),2) AS total
    FROM pedidos
    WHERE criado_em >= '2025-01-01'
    GROUP BY status
    HAVING COUNT(*) > 10
    ORDER BY total DESC
""").show()
```

O mesmo em DataFrame:

```python
(pedidos.filter("criado_em >= '2025-01-01'")
        .groupBy("status")
        .agg(F.count("*").alias("qtd"), F.round(F.sum("valor"), 2).alias("total"))
        .filter("qtd > 10")
        .orderBy(F.desc("total")))
```

Os dois geram **o mesmo plano físico**. Confirme com `.explain()`.

### Funções que você vai usar toda semana

| Categoria | Funções |
|---|---|
| Texto | `lower`, `trim`, `regexp_extract`, `regexp_replace`, `split`, `concat_ws`, `substring` |
| Data | `to_date`, `to_timestamp`, `date_trunc`, `datediff`, `date_add`, `year`, `month` |
| Coleção | `array`, `explode`, `collect_list`, `collect_set`, `array_contains`, `size` |
| Struct/JSON | `struct`, `from_json`, `to_json`, `get_json_object` |
| Condicional | `when/otherwise`, `coalesce`, `nullif`, `greatest`, `least` |

### UDF: último recurso

```python
# Ruim: Python opaco, o Catalyst não enxerga
@F.udf("string")
def mascara(cpf): return cpf[:3] + ".***.***-**"

# Bom: função nativa, otimizável e vetorizada
F.concat(F.substring("cpf", 1, 3), F.lit(".***.***-**"))
```

Ordem de preferência: **função nativa > expressão SQL > pandas UDF (Arrow) > UDF Python comum**.

### Erros clássicos
- UDF para algo que já existe em `pyspark.sql.functions`.
- Comparar datas como string sem converter (funciona por acaso no formato ISO, quebra em outros).
- `explode` sem perceber que **multiplica linhas** e distorce somas depois.

### Teste-se
1. Por que SQL e DataFrame têm a mesma performance?
2. Por que UDF Python comum é lenta? (serialização linha a linha entre JVM e Python, plano opaco)
3. O que `explode` faz com contagens e somas posteriores?

---

## Módulo 5: Agregações e joins

### Agregações

```python
(pedidos.groupBy("cliente_id")
   .agg(F.count("*").alias("n_pedidos"),
        F.sum("valor").alias("total"),
        F.avg("valor").alias("ticket_medio"),
        F.countDistinct("status").alias("n_status"),
        F.max("criado_em").alias("ultimo_pedido")))
```

`groupBy` é wide: o Spark primeiro agrega **dentro de cada partição** (*partial aggregation*), depois embaralha só os
resultados parciais. Por isso agregações associativas (`sum`, `count`) são baratas. `collect_list` e
`countDistinct` exato são mais pesados.

### Tipos de join

| Join | Retorna |
|---|---|
| `inner` | só as chaves que existem nos dois lados |
| `left` / `right` | tudo de um lado, `NULL` quando não casa |
| `full` | tudo dos dois lados |
| `left_semi` | linhas da esquerda que **têm** par (sem trazer colunas da direita) |
| `left_anti` | linhas da esquerda que **não têm** par |
| `cross` | produto cartesiano (cuidado) |

`left_semi` e `left_anti` substituem `IN`/`EXISTS` e `NOT IN`/`NOT EXISTS` de forma eficiente.

```python
clientes_sem_pedido = clientes.join(pedidos, "cliente_id", "left_anti")
```

### Como o Spark executa um join

| Estratégia | Quando | Custo |
|---|---|---|
| **Broadcast hash join** | um lado é pequeno (< `spark.sql.autoBroadcastJoinThreshold`, 10 MB por padrão) | Sem shuffle do lado grande. A mais rápida. |
| **Sort-merge join** | os dois lados são grandes | Shuffle dos dois lados + ordenação. O padrão. |
| **Shuffle hash join** | um lado bem menor que o outro, mas grande demais para broadcast | Shuffle + hash em memória. |

Forçar broadcast:

```python
from pyspark.sql.functions import broadcast
pedidos.join(broadcast(dim_cliente), "cliente_id")
```

Confira no `explain()`: procure `BroadcastHashJoin` ou `SortMergeJoin`.

### Data skew (chave desbalanceada)
Se 40% dos pedidos são do `cliente_id = NULL` ou de um "cliente gigante", **uma partição recebe 40% do trabalho** e
todo mundo espera por ela. Sintoma na UI: uma task muito mais lenta que as outras no mesmo stage.

Defesas, em ordem:
1. **AQE** com `spark.sql.adaptive.skewJoin.enabled` (ligado por padrão) divide partições gigantes sozinho.
2. Filtrar/tratar chaves nulas antes do join.
3. **Salting**: adicionar um sufixo aleatório à chave nos dois lados.

```python
N = 8
grande  = grande.withColumn("salt", (F.rand() * N).cast("int"))
pequena = pequena.withColumn("salt", F.explode(F.array([F.lit(i) for i in range(N)])))
grande.join(pequena, ["chave", "salt"])
```

### Erros clássicos
- **Fan-out**: join 1-N e depois `SUM` da coluna do lado "1" duplica o valor. Confira a granularidade.
- Join por coluna com nomes iguais sem usar lista de colunas: gera coluna duplicada e erro de ambiguidade.
- Join em chave `NULL`: nunca casa (`NULL = NULL` não é verdadeiro).

### Teste-se
1. Quando o Spark escolhe broadcast join? Como forçar?
2. O que é `left_anti` e quando usar?
3. Você vê uma task 50x mais lenta que as outras. Qual a hipótese e como investiga?
4. Por que somar depois de um join 1-N pode dar errado?

---

## Módulo 6: Window functions

### A ideia em uma frase
Window function calcula algo **para cada linha olhando para um grupo de linhas relacionadas**, sem colapsar as linhas
(diferente do `groupBy`).

### Analogia
`groupBy` é tirar a média da turma e jogar os alunos fora. Window é **escrever ao lado de cada aluno** a média da
turma dele, a posição no ranking e a nota do aluno anterior.

### Anatomia

```python
w = Window.partitionBy("cliente_id").orderBy("criado_em")
#           └ grupo                    └ ordem dentro do grupo
```

### Receitas

```python
# Numerar pedidos de cada cliente
pedidos.withColumn("n", F.row_number().over(w))

# Valor do pedido anterior e variação
pedidos.withColumn("anterior", F.lag("valor").over(w)) \
       .withColumn("variacao", F.col("valor") - F.col("anterior"))

# Acumulado
w_acum = w.rowsBetween(Window.unboundedPreceding, Window.currentRow)
pedidos.withColumn("acumulado", F.sum("valor").over(w_acum))

# Média móvel de 7 linhas
w7 = w.rowsBetween(-6, 0)
pedidos.withColumn("media_7", F.avg("valor").over(w7))

# Top 3 pedidos por cliente (padrão MUITO cobrado)
w_top = Window.partitionBy("cliente_id").orderBy(F.desc("valor"))
(pedidos.withColumn("r", F.row_number().over(w_top))
        .filter("r <= 3"))
```

### `row_number` vs `rank` vs `dense_rank`
Para valores 100, 100, 90:

| Função | Resultado |
|---|---|
| `row_number` | 1, 2, 3 (desempata arbitrariamente) |
| `rank` | 1, 1, 3 (pula números) |
| `dense_rank` | 1, 1, 2 (não pula) |

### `rowsBetween` vs `rangeBetween`
- `rowsBetween`: conta **linhas** (as 3 anteriores).
- `rangeBetween`: conta **valores** da coluna de ordenação (os últimos 7 dias, se ordenar por data em dias).

Sem frame explícito e com `orderBy`, o padrão é `RANGE UNBOUNDED PRECEDING AND CURRENT ROW`, o que faz **empates
somarem juntos** no acumulado. Quase sempre você quer `rowsBetween` explícito.

### Sessões (gaps and islands)

```python
w = Window.partitionBy("user").orderBy("ts")
sessoes = (eventos
  .withColumn("gap", F.col("ts").cast("long") - F.lag("ts").over(w).cast("long"))
  .withColumn("nova", (F.col("gap").isNull() | (F.col("gap") > 1800)).cast("int"))
  .withColumn("sessao", F.sum("nova").over(w)))      # soma acumulada de "nova" = id da sessão
```

### O que acontece por dentro
Window com `partitionBy` faz shuffle por essa chave e ordena dentro de cada partição. **Sem `partitionBy`**, tudo vai
para **uma única partição** (o Spark avisa). É o equivalente a um gargalo de 1 núcleo.

### Erros clássicos
- Window sem `partitionBy` em tabela grande.
- Usar `row_number` quando empates importam (use `rank`/`dense_rank`).
- Esquecer o frame e obter acumulado "estranho" com empates.

### Teste-se
1. Como pegar o último pedido de cada cliente?
2. Diferença entre `rank` e `dense_rank`?
3. Por que window sem `partitionBy` é perigosa?
4. Como detectar sessões de 30 min de inatividade?

---

## Módulo 7: Shuffle, partições, cache e AQE

Este é o módulo que **separa júnior de sênior** em entrevista.

### Shuffle
Redistribuir dados entre executors por chave. Custa **rede + disco + serialização**. Todo wide transformation
provoca um.

Como reduzir:
1. Filtrar e selecionar colunas **antes** do shuffle.
2. Broadcast da tabela pequena.
3. Agregar parcialmente antes de juntar.
4. Escolher bem o número de partições.

### Partições

```python
df.rdd.getNumPartitions()
df.repartition(16)                 # shuffle completo; aumenta ou redistribui
df.repartition(16, "cliente_id")   # por chave (bom antes de gravar particionado)
df.coalesce(4)                     # SEM shuffle; só diminui
```

| Sintoma | Causa provável | Ação |
|---|---|---|
| Milhares de tasks de milissegundos | partições demais | reduzir `shuffle.partitions` / `coalesce` |
| Poucas tasks gigantes, spill em disco | partições de menos | aumentar |
| Uma task muito lenta | skew | AQE, salting |
| Muitos arquivos pequenos no destino | escrita com partições demais | `coalesce`/`repartition` antes de gravar, ou `OPTIMIZE` no Delta |

Regra prática: partições de **~100 a 200 MB** processados.

### Cache

```python
base = pedidos.filter("status = 'PAGO'").cache()   # preguiçoso: marca
base.count()                                        # materializa
# ... várias ações reutilizando "base" ...
base.unpersist()
```

Use cache **só quando o DataFrame é reutilizado em várias ações** e é custoso de recomputar. Cache de algo usado uma
vez só gasta memória.

### AQE (Adaptive Query Execution)
Ligado por padrão no Spark 3.2+ e no 4. Ele **reotimiza o plano durante a execução**, com estatísticas reais:
- junta partições pequenas depois do shuffle (*coalesce*);
- troca sort-merge por broadcast quando descobre que um lado ficou pequeno;
- divide partições com skew em joins.

Por isso `spark.sql.shuffle.partitions` hoje importa menos, mas ainda importa.

### Como ler o `explain()`

```python
df.explain("formatted")
```

Procure: `Exchange` (= shuffle), `BroadcastHashJoin` vs `SortMergeJoin`, `PushedFilters` (filtros empurrados para a
leitura), `PartitionFilters` (poda de partições), `ReadSchema` (colunas realmente lidas).

### Checklist de diagnóstico (decore)
1. Abra a **Spark UI → Stages**. Algum stage domina o tempo?
2. Dentro dele, a distribuição de tasks é uniforme? (skew)
3. Há **spill** de memória/disco? (partições grandes demais)
4. Há tasks demais e minúsculas? (partições demais)
5. O `explain` mostra `Exchange` que dava para evitar?
6. Os filtros foram empurrados? Está lendo colunas demais?

### Erros clássicos
- `repartition(1)` "para gerar um arquivo só" em dado grande: tudo em uma task.
- `cache()` em tudo.
- Aumentar memória do executor antes de entender o gargalo.

### Teste-se
1. `repartition` vs `coalesce`?
2. O que é AQE e o que ele corrige sozinho?
3. Seu job tem 10.000 tasks de 50 ms cada. O que está errado?
4. Quando cache ajuda e quando atrapalha?

---

## Módulo 8: Delta Lake

### A ideia em uma frase
Delta Lake é uma camada sobre arquivos Parquet que adiciona um **log de transações**, dando ao data lake o
comportamento de um banco: ACID, `UPDATE`/`DELETE`/`MERGE`, viagem no tempo e esquema controlado.

### Analogia
Parquet puro é uma pasta de folhas soltas: quem escreve e quem lê pode se atropelar. Delta é a mesma pasta com um
**caderno de registro** (`_delta_log/`) dizendo exatamente quais folhas valem em cada versão.

### Mão na massa

```python
pedidos.write.format("delta").mode("overwrite").save("lake/silver/pedidos")

from delta.tables import DeltaTable
t = DeltaTable.forPath(spark, "lake/silver/pedidos")

# Upsert idempotente
(t.alias("t")
  .merge(novos.alias("n"), "t.pedido_id = n.pedido_id")
  .whenMatchedUpdateAll()
  .whenNotMatchedInsertAll()
  .execute())

# Atualizar / apagar
t.update("status = 'PENDENTE'", {"status": "'CANCELADO'"})
t.delete("criado_em < '2020-01-01'")

# Viagem no tempo
spark.read.format("delta").option("versionAsOf", 0).load("lake/silver/pedidos")
t.history().select("version", "timestamp", "operation").show()
```

### O que acontece por dentro
- Cada commit grava um JSON em `_delta_log/` listando arquivos **adicionados** e **removidos**. Arquivos Parquet nunca
  são alterados, só substituídos (*copy-on-write*).
- Leitores usam o log para saber a versão atual: leitura consistente mesmo durante escrita (isolamento por snapshot).
- Escritas concorrentes usam **controle otimista**: se duas mexem nos mesmos arquivos, uma falha e tenta de novo.
- A cada ~10 commits há um *checkpoint* em Parquet para acelerar a leitura do log.

### Manutenção

```python
t.optimize().executeCompaction()          # junta arquivos pequenos
t.vacuum(168)                              # apaga arquivos antigos (retenção em horas)
```

`VACUUM` destrói a viagem no tempo além da retenção. Padrão: 7 dias.

### Evolução de esquema
Por padrão, gravar com colunas diferentes **falha** (proteção). Para aceitar colunas novas:
`.option("mergeSchema", "true")`. Mudar o tipo de uma coluna existente exige reescrita.

### Erros clássicos
- `MERGE` com mais de uma linha de origem para a mesma chave de destino: erro. **Deduplique a origem antes.**
- Rodar `VACUUM` com retenção curta enquanto há leitores/streams antigos.
- Achar que Delta "indexa": ele usa estatísticas por arquivo (min/max); `OPTIMIZE ... ZORDER BY` ou *liquid
  clustering* melhoram a poda.

### Teste-se
1. O que é o `_delta_log` e o que ele garante?
2. Como `MERGE` garante idempotência num pipeline reexecutado?
3. Qual o risco do `VACUUM`?
4. Por que muitos arquivos pequenos prejudicam a leitura?

---

## Módulo 9: Structured Streaming

### A ideia em uma frase
Escreva a consulta como se fosse **batch** sobre uma tabela que **nunca para de crescer**; o Spark a executa
incrementalmente.

### Mão na massa

```python
eventos = (spark.readStream
    .format("rate").option("rowsPerSecond", 10).load())     # fonte de teste

agregado = (eventos
    .withWatermark("timestamp", "2 minutes")
    .groupBy(F.window("timestamp", "1 minute"))
    .count())

q = (agregado.writeStream
    .outputMode("append")
    .format("console")
    .option("checkpointLocation", "chk/demo")
    .trigger(processingTime="10 seconds")
    .start())
```

### Conceitos

| Conceito | Significado |
|---|---|
| **Trigger** | De quanto em quanto tempo processar (`processingTime`, `availableNow` para "processe o que chegou e pare"). |
| **Output mode** | `append` (só linhas finais), `update` (linhas alteradas), `complete` (tabela inteira). |
| **Checkpoint** | Pasta onde o Spark guarda offsets e estado. É o que permite **retomar sem perder nem duplicar**. |
| **Watermark** | "Aceito dados atrasados até X". Permite descartar estado antigo e fechar janelas. |
| **Janela** | `tumbling` (fixa), `sliding` (deslizante), `session`. |

### Garantias
Com fonte replayable (Kafka), checkpoint e destino idempotente ou transacional (Delta), você tem
**exactly-once efetivo**. A escrita de cada micro-batch usa o ID do batch para não duplicar.

### Padrão ouro: streaming como incremental batch

```python
(spark.readStream.format("delta").load("lake/bronze/eventos")
   .writeStream.format("delta")
   .option("checkpointLocation", "chk/silver_eventos")
   .trigger(availableNow=True)           # roda e termina: barato, agendável
   .start("lake/silver/eventos"))
```

### Erros clássicos
- Sem watermark em agregação com janela: **estado cresce para sempre** e o job morre.
- Apagar ou reutilizar o checkpoint com consulta diferente.
- Usar `foreachBatch` com escrita não idempotente (reexecução duplica).

### Teste-se
1. Para que serve o checkpoint?
2. O que acontece com um evento que chega após o watermark?
3. Diferença entre `append`, `update` e `complete`?
4. Como obter exactly-once de Kafka para Delta?

---

## Módulo 10: Projeto final e roteiro de entrevista

### Projeto: pipeline Medallion

```
 raw (CSV/JSON/Kafka)
        │  ingestão fiel, sem regra de negócio
        ▼
   BRONZE  (Delta, append, + _ingest_ts, _source_file)
        │  limpar, tipar, deduplicar, validar
        ▼
   SILVER  (Delta, MERGE por chave de negócio, idempotente)
        │  agregar, modelar para consumo
        ▼
   GOLD    (Delta, tabelas de fato/dimensão e métricas)
```

Faça no notebook `07_projeto_final`. Critérios de "pronto":
- Rodar **duas vezes** não duplica nada (idempotência).
- Linhas inválidas vão para uma tabela de quarentena, não somem.
- Há pelo menos uma checagem de qualidade (contagem, nulos, unicidade da chave).
- Você sabe explicar o plano de um join e justificar o número de partições.

### Roteiro para responder "meu job está lento"
1. **Medir**: Spark UI, qual stage/tarefa domina?
2. **Classificar**: skew, shuffle excessivo, partições demais/de menos, spill, leitura de dados demais, UDF?
3. **Atacar o mais barato primeiro**: filtros/colunas mais cedo, broadcast, remover UDF, AQE.
4. **Só então** mexer em recursos (memória, núcleos).
5. **Medir de novo**.

### Perguntas frequentes (com a ideia da resposta)

| Pergunta | Núcleo da resposta |
|---|---|
| Transformação vs ação? | Preguiça; a ação dispara o job. |
| O que causa shuffle? | Wide transformations: join, groupBy, distinct, orderBy, repartition. |
| Como tratar skew? | AQE, tratar nulos, salting, broadcast. |
| `cache` vs `persist`? | `cache` = `persist` com nível padrão; escolha o nível de armazenamento com `persist`. |
| `repartition` vs `coalesce`? | Shuffle completo vs mesclar sem shuffle (só reduz). |
| Por que Parquet? | Colunar, comprimido, pushdown, esquema embutido. |
| Como garantir idempotência? | `MERGE` por chave, sobrescrita por partição, checkpoint. |
| Como lidar com dados atrasados? | Watermark + janelas; reprocessamento do período. |
| Delta vs Parquet? | Log de transações: ACID, time travel, upsert, esquema. |

### Como treinar de forma ativa
1. Pegue um exercício de Spark do app e **explique em voz alta** antes de rodar.
2. Rode `explain("formatted")` e justifique cada `Exchange`.
3. Provoque skew de propósito e conserte.
4. Faça o quiz de teoria e releia só o que errou.

---

## Colinha final

```
Job → Stages → Tasks      (stage termina no shuffle)
Narrow: filter/select/withColumn      Wide: groupBy/join/distinct/orderBy/repartition
Preguiçoso até a ação; cada ação recalcula, a não ser que haja cache
Broadcast joga a tabela pequena para todos; sort-merge embaralha as duas
Skew = uma task lenta. Partições demais = tasks de ms. De menos = spill
Window sem partitionBy = 1 partição
Delta = Parquet + _delta_log. MERGE precisa de origem deduplicada
Streaming sem watermark = estado infinito. Checkpoint = retomada segura
```

## Para aprofundar (fontes primárias)

- Documentação oficial: <https://spark.apache.org/docs/latest/> (guias de SQL/DataFrame, Structured Streaming, Tuning).
- Delta Lake: <https://docs.delta.io/>.
- Artigo original do Spark: Zaharia et al., *Resilient Distributed Datasets* (NSDI 2012).
- As referências dos notebooks estão no fim de cada módulo no `curriculum.yaml`.
