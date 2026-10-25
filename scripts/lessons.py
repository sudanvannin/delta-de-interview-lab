"""Conteudo das licoes. Cada licao e uma lista de celulas ("md" | "code", fonte).
"@setup" e substituido pela celula padrao de inicializacao.

As referencias do fim de cada notebook vem do curriculum.yaml; aqui ficam os links "Leia mais"
de cada secao. Links do Spark fixados na versao instalada (4.0.4)."""

M = "md"
C = "code"

SPARK = "https://spark.apache.org/docs/4.0.4"
PYAPI = f"{SPARK}/api/python"
DBX = "https://docs.databricks.com/aws/en"
DELTA = "https://docs.delta.io/latest"


def leia(*links: tuple[str, str]) -> str:
    """Linha 'Leia mais' com links (titulo, url) para o fim de uma secao."""
    return "> **Leia mais:** " + " | ".join(f"[{t}]({u})" for t, u in links)


def ex(ex_id: str, title: str, statement: str, skeleton: str, answer_var: str = "resposta",
       steps: list[str] | None = None):
    """Celulas padrao de um exercicio: enunciado, passo a passo (escondido) e celula de correcao.

    A ajuda vem em tres niveis: passo a passo -> hint() -> solution()."""
    md = f"### Exercicio {ex_id} - {title}\n\n{statement}"
    if steps:
        md += ("\n\n<details><summary><b>Passo a passo</b> (tente sozinho antes de abrir)</summary>\n\n"
               + "\n".join(f"{i}. {s}" for i, s in enumerate(steps, 1)) + "\n\n</details>")
    md += (f"\n\n_Ainda travou?_ `hint(\"{ex_id}\")` mostra uma dica e `solution(\"{ex_id}\")` mostra a "
           "solucao (fica registrado no dashboard).")
    return [(M, md), (C, f"{skeleton}\n\ncheck(\"{ex_id}\", {answer_var})")]


def quiz(*qa: tuple[str, str]):
    """Teste rapido de fixacao: perguntas com a resposta escondida."""
    body = "\n\n".join(f"**{i}. {q}**\n\n<details><summary>Ver resposta</summary>\n\n{a}\n\n</details>"
                       for i, (q, a) in enumerate(qa, 1))
    return (M, "## Teste rapido\nResponda de cabeca antes de abrir. Se errar, volte na secao correspondente.\n\n"
               + body)


def resumo(*itens: str):
    return (M, "## Resumo\n" + "\n".join(f"- {i}" for i in itens))


LESSONS: dict[str, list] = {}

# =====================================================================================  00
LESSONS["00_setup"] = [
    (M, f"""# 00 - Setup e SparkSession

**Ao final deste notebook voce vai saber:**
- o que e o Spark e quando vale a pena usar;
- o que sao *driver*, *executor*, *particao*, *task*, *stage* e *job*;
- como a `SparkSession` e criada e configurada;
- navegar na Spark UI para ver o que o Spark esta fazendo;
- quais datasets vamos usar na trilha toda.

**Tempo estimado:** 30 min | **Pre-requisitos:** Python basico.

### Como usar estes notebooks
- Rode as celulas **em ordem**, de cima para baixo (`Shift + Enter`). Se reiniciar o kernel, rode a celula de setup de novo.
- Cada modulo segue o ciclo: **teoria curta -> exemplo pequeno para rodar -> exercicio**.
- Nos exercicios, complete o `# TODO` e rode a celula com `check(...)`. O resultado aparece no dashboard (http://localhost:8000).
- Ajuda em tres niveis: **Passo a passo** (dentro do enunciado) -> `hint("id")` -> `solution("id")`.
- No fim de cada notebook ha um **Teste rapido** e a lista de **Referencias** da documentacao oficial."""),

    (M, f"""## O que e o Apache Spark?
Um **motor de processamento distribuido**: ele divide os dados em pedacos (**particoes**) e processa esses
pedacos **em paralelo** - em varios nucleos de uma maquina ou em centenas de maquinas - com a mesma API.

**Analogia - apuracao de uma eleicao:** um coordenador (**driver**) divide as urnas entre varios mesarios
(**executors**). Cada mesario conta as urnas que recebeu (**tasks**, uma por urna/particao) e o coordenador
junta os resultados. Se houver mais urnas, basta chamar mais mesarios - a forma de contar nao muda.

**Quando usar:** dados que nao cabem (ou ficam lentos) em uma maquina com pandas, pipelines de dados em producao,
lakehouse, streaming. **Quando nao usar:** alguns MB de dados - pandas e mais simples e mais rapido nesse caso.

{leia(("Spark: visao geral", f"{SPARK}/index.html"), ("Databricks: Apache Spark no Databricks", f"{DBX}/spark/"))}"""),

    (M, f"""## Arquitetura em uma figura

```
                 +---------------------------+
                 |          DRIVER           |   o seu programa (este notebook):
                 |       SparkSession        |   monta o plano e distribui o trabalho
                 +-------------+-------------+
                               |  envia tasks
            +------------------+------------------+
            v                  v                  v
     +-------------+    +-------------+    +-------------+
     |  EXECUTOR   |    |  EXECUTOR   |    |  EXECUTOR   |   processos que executam as tasks
     | task | task |    | task | task |    | task | task |   (1 task processa 1 particao)
     +-------------+    +-------------+    +-------------+
```

| termo | o que e |
|---|---|
| **Driver** | processo que roda seu codigo, cria o plano de execucao e coordena tudo |
| **Executor** | processo que executa tasks e guarda dados em memoria/disco |
| **Cluster manager** | quem entrega maquinas/recursos (Standalone, YARN, Kubernetes, Databricks) |
| **Particao** | um pedaco dos dados; a unidade de paralelismo |
| **Task** | o trabalho feito sobre **uma** particao |
| **Stage** | conjunto de tasks que rodam sem precisar trocar dados entre si |
| **Shuffle** | redistribuicao de dados entre executors (ex.: agrupar por chave) - separa stages |
| **Job** | tudo que uma **acao** (`count`, `show`, `write`...) dispara |

Neste laboratorio usamos **`local[*]`**: driver e executor vivem no mesmo processo e cada nucleo da sua CPU
funciona como um "slot" para rodar uma task por vez. O codigo e **identico** ao de um cluster.

{leia(("Spark: Cluster Mode Overview", f"{SPARK}/cluster-overview.html"))}"""),

    (M, f"""## SparkSession
A `SparkSession` e o **ponto de entrada** de tudo: ler dados, criar DataFrames, rodar SQL, mudar configuracoes.
Normalmente ela e criada assim:

```python
from pyspark.sql import SparkSession
spark = SparkSession.builder.appName("minha-app").master("local[*]").getOrCreate()
```

Aqui usamos `get_spark()` (em `sparklab/session.py`), que faz isso ja com:
- `master = local[*]`: usa todos os nucleos da maquina;
- `spark.sql.shuffle.partitions = 8` (o padrao e 200 - demais para dados locais);
- AQE (Adaptive Query Execution) ligado;
- fuso horario UTC e **Delta Lake** configurado.

> **No Databricks** a variavel `spark` ja vem criada no notebook - voce nunca chama o builder.

{leia(("Spark: Getting Started / SparkSession", f"{SPARK}/sql-getting-started.html"),
      ("Databricks: PySpark no Databricks", f"{DBX}/pyspark/"))}

Rode a celula abaixo. Ela importa tudo que a trilha usa e cria a sessao (a primeira vez leva alguns segundos)."""),
    (C, "@setup"),
    (M, "Vamos conferir a configuracao da sessao. `spark.conf.get` le qualquer configuracao em uso:"),
    (C, """sc = spark.sparkContext
print("master:              ", sc.master)
print("nucleos (paralelismo):", sc.defaultParallelism)
for chave in ["spark.sql.shuffle.partitions", "spark.sql.adaptive.enabled",
              "spark.sql.ansi.enabled", "spark.sql.session.timeZone"]:
    print(f"{chave:37} = {spark.conf.get(chave)}")"""),

    (M, """## Seu primeiro DataFrame
Um **DataFrame** e uma tabela distribuida: linhas e colunas com nome e tipo, divididas em particoes.

Linha a linha do exemplo abaixo:
1. `spark.range(10_000_000)` cria um DataFrame com uma coluna `id` de 0 a 9.999.999 (sem ler arquivo nenhum);
2. `withColumn("grupo", ...)` cria uma coluna nova: o resto da divisao do `id` por 10;
3. `groupBy("grupo").count()` conta as linhas de cada grupo;
4. `show()` e a **acao** que faz tudo isso realmente rodar e imprime o resultado."""),
    (C, """df = spark.range(10_000_000).withColumn("grupo", F.col("id") % 10)
df.groupBy("grupo").count().show()"""),

    (M, f"""## Spark UI - a janela para dentro do Spark
Enquanto a sessao estiver ativa, a UI fica em **http://localhost:4040**.

**Faca agora:**
1. Abra http://localhost:4040 em outra aba.
2. Em **Jobs**, clique no job mais recente (o do `show()` acima).
3. Repare que ele tem **2 stages**. Por que? O `groupBy` precisa juntar todas as linhas do mesmo grupo -
   isso exige um **shuffle**, e todo shuffle separa um stage do outro.
4. Clique na aba **SQL / DataFrame** e abra a query: voce vera o plano em forma de diagrama, com o numero de linhas em cada etapa.

| aba | para que serve |
|---|---|
| **Jobs / Stages** | cada acao dispara um job; cada shuffle separa stages; em Stages voce ve o tempo de cada task |
| **SQL / DataFrame** | o plano de cada query, com metricas por operador |
| **Storage** | o que esta em cache |
| **Environment** | todas as configuracoes em uso |
| **Executors** | memoria, disco e tasks de cada executor |

{leia(("Spark: Web UI", f"{SPARK}/web-ui.html"),
      ("Databricks: diagnosticar problemas com a Spark UI", f"{DBX}/optimizations/spark-ui-guide/"))}"""),

    (M, """## Os datasets
Um e-commerce sintetico, gerado por `python -m sparklab.datagen` em `data/raw/`:

| dataset | formato | conteudo |
|---|---|---|
| customers | CSV | 5.000 clientes (com e-mails nulos e **50 linhas duplicadas** de proposito) |
| products | CSV | 500 produtos em 6 categorias |
| orders | JSON lines | 50 mil pedidos de 2025 |
| order_items | Parquet | ~150 mil itens de pedido |
| events | JSON lines | 100 mil eventos de clickstream (visitas, carrinho, compra) |
| customer_updates | CSV | alteracoes de clientes (para MERGE / SCD2 no modulo 05) |

Como eles se relacionam:
```
customers 1 ---< orders 1 ---< order_items >--- 1 products
    1
    +---< events (por sessao)
```

Dois helpers do laboratorio:
- `read(spark, "nome")` le qualquer dataset **com schema explicito** (tipos corretos);
- `register_views(spark)` cria *temp views* com o mesmo nome, para consultar com SQL.

`printSchema()` mostra as colunas e os tipos de um DataFrame:"""),
    (C, """for nome in ["customers", "products", "orders", "order_items", "events"]:
    print(nome)
    read(spark, nome).printSchema()"""),
    (M, "`show(n)` mostra as primeiras `n` linhas. `truncate=False` evita cortar textos longos:"),
    (C, """read(spark, "orders").show(5, truncate=False)"""),
    (M, """> **Cuidado:** `collect()` e `toPandas()` trazem **todos** os dados para o driver (a sua maquina/o notebook).
> Com dados grandes isso estoura a memoria. Para olhar dados, prefira `show()`, `limit(n)` ou `take(n)`."""),
    *ex("m00.ex1", "Contar linhas",
        "Quantas linhas tem o arquivo `customers.csv` (sem remover duplicatas)? A resposta e um numero inteiro.",
        "resposta = None  # TODO: read(spark, 'customers') ...",
        steps=["`read(spark, 'customers')` devolve um DataFrame.",
               "`.count()` e uma **acao**: roda um job e devolve um `int` para o Python.",
               "Guarde o numero em `resposta`."]),
    quiz(
        ("Qual a diferenca entre driver e executor?",
         "O **driver** roda o seu codigo, monta o plano e coordena. Os **executors** executam as tasks sobre as particoes."),
        ("Por que o `groupBy(...).count().show()` gerou 2 stages?",
         "Porque o `groupBy` precisa de um **shuffle** (juntar as linhas de cada grupo) e cada shuffle separa stages."),
        ("Em `local[*]` numa maquina de 8 nucleos, quantas tasks rodam ao mesmo tempo?",
         "Ate 8 - uma por nucleo."),
        ("Por que evitar `collect()` em dados grandes?",
         "Ele copia todos os dados para a memoria do driver, que pode nao aguentar."),
    ),
    resumo("Spark processa **particoes em paralelo**; o driver coordena e os executors trabalham.",
           "`SparkSession` (`spark`) e o ponto de entrada; no Databricks ela ja existe.",
           "Nada roda ate uma **acao**; cada acao vira um **job**, que se divide em **stages** nos shuffles.",
           "A Spark UI (4040) mostra jobs, stages, planos e cache - use sempre."),
]

# =====================================================================================  01
LESSONS["01_fundamentos"] = [
    (M, """# 01 - Fundamentos

**Ao final deste notebook voce vai saber:**
- a diferenca entre RDD e DataFrame (e por que usamos DataFrame);
- o que sao transformacoes, acoes e *lazy evaluation*;
- a diferenca entre transformacoes *narrow* e *wide* (shuffle);
- selecionar, criar e filtrar colunas;
- declarar schemas e escolher o formato de arquivo certo (CSV, JSON, Parquet).

**Tempo estimado:** 60 min | **Pre-requisitos:** modulo 00."""),
    (C, "@setup"),

    (M, f"""## RDD x DataFrame

| | RDD | DataFrame |
|---|---|---|
| o que e | colecao distribuida de objetos | tabela distribuida com **schema** (colunas com nome e tipo) |
| voce diz | **como** fazer (`map`, `filter`, `reduce` com funcoes Python) | **o que** quer (`select`, `groupBy`, SQL) |
| otimizacao | nenhuma: o Spark nao enxerga dentro das suas funcoes | **Catalyst** reescreve o plano e **Tungsten** gera codigo eficiente |
| em PySpark | cada linha passa pelo Python (lento) | os dados ficam na JVM (rapido) |

**Analogia:** o RDD e entregar ao cozinheiro uma receita passo a passo; o DataFrame e fazer o pedido pelo cardapio
e deixar o chef (o otimizador) decidir a melhor forma de preparar.

Hoje quase todo codigo usa DataFrame. O RDD continua existindo por baixo dos panos - entender o basico ajuda a
ler a Spark UI, que fala em RDDs, particoes e tasks.

{leia(("Spark: RDD Programming Guide", f"{SPARK}/rdd-programming-guide.html"),
      ("Spark: SQL, DataFrames and Datasets Guide", f"{SPARK}/sql-programming-guide.html"))}"""),
    (C, """sc = spark.sparkContext
rdd = sc.parallelize(range(1, 11), numSlices=4)   # lista Python -> RDD com 4 particoes
print("particoes:", rdd.getNumPartitions())
print("conteudo de cada particao:", rdd.glom().collect())

dobrados_maiores_que_10 = rdd.map(lambda x: x * 2).filter(lambda x: x > 10)   # transformacoes
print(dobrados_maiores_que_10.collect())                                      # acao"""),

    (M, f"""## Transformacoes x Acoes (lazy evaluation)
- **Transformacoes** (`select`, `filter`, `withColumn`, `join`, `groupBy`...) so **anotam** o que fazer e devolvem
  um novo DataFrame. Nada e executado.
- **Acoes** (`count`, `show`, `collect`, `take`, `write`...) disparam a execucao de um **job**.

**Analogia:** transformacoes sao a lista de compras; a acao e ir ao mercado. Como o Spark ve a lista inteira
antes de sair, ele pode otimizar o caminho (por exemplo, aplicar um filtro antes de ler todas as colunas).

Veja na pratica - a transformacao e instantanea, a acao demora:"""),
    (C, """import time
orders = read(spark, "orders")

t0 = time.time()
cancelados = orders.filter(F.col("status") == "canceled").select("order_id", "order_ts")
print(f"transformacoes: {time.time() - t0:.3f}s  -> nada rodou ainda")

t0 = time.time()
n = cancelados.count()
print(f"acao count(): {n} linhas em {time.time() - t0:.2f}s  -> um job rodou (veja na Spark UI)")"""),

    (M, f"""## Narrow x Wide
```
NARROW (filter, select, withColumn)        WIDE (groupBy, join, distinct, orderBy)
cada particao gera a sua saida             dados de todas as particoes se misturam
  p0 --> p0'                                 p0 --\\   /--> g0
  p1 --> p1'                                 p1 ---> X ---> g1     <- SHUFFLE
  p2 --> p2'                                 p2 --/   \\--> g2
```
- **Narrow**: cada particao de saida depende de uma so particao de entrada. Barato.
- **Wide**: exige **shuffle** - gravar dados em disco e redistribui-los pela rede. E a operacao mais cara do Spark.

O `explain()` mostra o plano fisico. Leia de **baixo para cima** (a leitura do arquivo fica embaixo). O shuffle
aparece como **`Exchange`**:"""),
    (C, """print("=== NARROW: so filtro ===")
orders.filter("status = 'canceled'").explain()

print("=== WIDE: groupBy -> repare no Exchange hashpartitioning ===")
orders.groupBy("status").count().explain()"""),

    (M, f"""## Trabalhando com colunas
As operacoes que voce mais vai usar:

| operacao | exemplo |
|---|---|
| escolher colunas | `df.select("a", "b")` |
| criar/substituir coluna | `df.withColumn("c", F.col("a") * 2)` |
| renomear | `df.withColumnRenamed("a", "x")` ou `F.col("a").alias("x")` |
| remover | `df.drop("a")` |
| filtrar linhas | `df.filter(F.col("a") > 1)` ou `df.where("a > 1")` (sao iguais) |
| ordenar | `df.orderBy(F.col("a").desc())` |
| mudar tipo | `F.col("a").cast("int")` |

Tres jeitos de referenciar uma coluna: `"price"`, `F.col("price")` e `df.price` / `df["price"]`.
Use `F.col(...)` quando precisar fazer contas ou comparacoes.

{leia(("Databricks: PySpark basics", f"{DBX}/pyspark/basics"),
      ("PySpark Quickstart: DataFrame", f"{PYAPI}/getting_started/quickstart_df.html"))}"""),
    (C, """products = read(spark, "products")
(products
    .select("product_id", "name", "price", (F.col("price") * 0.9).alias("preco_com_desconto"))
    .filter(F.col("price") > 500)
    .orderBy(F.col("price").desc())
    .show(5))"""),
    (M, """**DataFrames sao imutaveis:** toda transformacao devolve um DataFrame **novo**. Se voce nao guardar o
resultado numa variavel, ele se perde:"""),
    (C, """products.withColumn("preco_dobro", F.col("price") * 2)     # resultado descartado!
print(products.columns)                                       # a coluna nova nao esta aqui

products2 = products.withColumn("preco_dobro", F.col("price") * 2)
print(products2.columns)"""),
    (M, """> **Armadilhas comuns com condicoes**
> - Use `&` (e), `|` (ou) e `~` (nao) - **nao** `and`, `or`, `not`.
> - Coloque **parenteses** em cada comparacao: `(F.col("a") > 1) & (F.col("b") == "x")`.
>   Sem eles, o Python avalia `1 & F.col("b")` primeiro e da erro.
> - Para testar nulo use `F.col("a").isNull()`, nunca `== None`."""),
    (C, """caros_de_livros = products.filter((F.col("price") > 100) & (F.col("category") == "Livros"))
print(caros_de_livros.count())"""),

    (M, f"""## Schema: inferir x declarar
O **schema** e a lista de colunas e tipos. Ha duas formas de obte-lo ao ler CSV/JSON:
- `inferSchema=True`: o Spark le o arquivo **uma vez a mais** so para adivinhar os tipos - e pode errar
  (datas viram string, codigos com zero a esquerda viram numero...);
- **declarar o schema**: mais rapido e seguro. **Em producao, sempre declare.**

Tipos mais comuns: `INT`, `BIGINT`, `DOUBLE`, `DECIMAL(10,2)` (dinheiro exato), `STRING`, `BOOLEAN`, `DATE`,
`TIMESTAMP`, e os complexos `ARRAY<...>`, `STRUCT<...>`, `MAP<...>`.

{leia(("Spark: Data Types", f"{SPARK}/sql-ref-datatypes.html"),
      ("Spark: CSV Files (todas as opcoes)", f"{SPARK}/sql-data-sources-csv.html"))}"""),
    (C, """inferido = spark.read.csv(str(RAW / "customers.csv"), header=True, inferSchema=True)
inferido.printSchema()

# o mesmo schema, declarado como uma string DDL (igual ao CREATE TABLE do SQL)
declarado = spark.read.csv(
    str(RAW / "customers.csv"), header=True,
    schema="customer_id INT, name STRING, email STRING, city STRING, state STRING, signup_date DATE, segment STRING",
)
declarado.printSchema()"""),
    (M, "O mesmo schema pode ser escrito com `StructType` - mais verboso, mas util quando o schema e montado por codigo:"),
    (C, """from pyspark.sql.types import StructType, StructField, IntegerType, StringType, DoubleType

schema_products = StructType([
    StructField("product_id", IntegerType()),
    StructField("name", StringType()),
    StructField("category", StringType()),
    StructField("price", DoubleType()),
])
spark.read.csv(str(RAW / "products.csv"), header=True, schema=schema_products).printSchema()"""),

    (M, f"""## Novidade do Spark 4: modo ANSI ligado por padrao
Desde o Spark 4.0, `spark.sql.ansi.enabled = true`. Na pratica: operacoes invalidas (converter `'abc'` para
numero, dividir por zero, estourar um inteiro) **dao erro** em vez de devolver `null` silenciosamente.
Quando voce **espera** dados sujos, use as funcoes `try_*` (`try_cast`, `try_divide`, `try_to_timestamp`...),
que devolvem `null` em vez de falhar.

{leia(("Spark: ANSI Compliance", f"{SPARK}/sql-ref-ansi-compliance.html"))}"""),
    (C, """import logging
# o PySpark 4 tambem registra o erro num log enorme; aqui silenciamos so para a saida ficar legivel
logging.getLogger("SQLQueryContextLogger").setLevel(logging.CRITICAL)

try:
    spark.sql("SELECT CAST('abc' AS INT) AS x").show()
except Exception as e:
    print("Erro (ANSI ligado):", str(e).splitlines()[0][:160])

spark.sql("SELECT try_cast('abc' AS INT) AS x, try_divide(10, 0) AS divisao").show()"""),

    (M, f"""## Formatos de arquivo

| formato | organizacao | schema no arquivo | observacao |
|---|---|---|---|
| CSV | por linha | nao | simples, lento, sem tipos |
| JSON | por linha | nao | aceita dados aninhados, verboso |
| **Parquet** | **por coluna** | sim | comprimido; le so as colunas e blocos necessarios |
| **Delta** | Parquet + log de transacoes | sim | ACID, MERGE, time travel (modulo 05) |

**Por que colunar e mais rapido?** Numa tabela com 50 colunas, `SELECT name` em CSV le **todas** as colunas de
cada linha. Em Parquet le **so** a coluna `name` (*column pruning*). Alem disso, cada bloco guarda min/max de cada
coluna, e o leitor pula blocos que nao podem ter o valor procurado (*predicate pushdown*).

```
CSV (linha a linha)            Parquet (coluna a coluna)
1,Livro A,Livros,39.9          product_id: 1 2 3 ...
2,Mouse,Info,99.0              name:       Livro A, Mouse, ...
3,...                          price:      39.9 99.0 ...        <- le so o que precisa
```

{leia(("Spark: Parquet Files", f"{SPARK}/sql-data-sources-parquet.html"),
      ("Spark: JSON Files", f"{SPARK}/sql-data-sources-json.html"))}"""),
    (C, """(read(spark, "products")
    .write.mode("overwrite")
    .parquet(str(LAKE / "exemplo_products_parquet")))

p = spark.read.parquet(str(LAKE / "exemplo_products_parquet"))
p.show(3)
# no plano: ReadSchema so com name e price (column pruning) e PushedFilters com o filtro (pushdown)
p.filter("price > 100").select("name").explain()"""),
    (M, f"""### Escrevendo dados
**Modos de escrita** (`df.write.mode(...)`):

| modo | se o destino ja existe |
|---|---|
| `errorifexists` (padrao) | da erro |
| `overwrite` | substitui tudo |
| `append` | adiciona os novos dados |
| `ignore` | nao faz nada |

**`partitionBy("col")`** cria uma pasta por valor da coluna. Na leitura, um filtro nessa coluna pula pastas
inteiras (*partition pruning*, visto no modulo 04):
```
m01_customers_parquet/
    state=SP/part-00000-....parquet
    state=RJ/part-00000-....parquet
    ...
```
> **Cuidado:** particione por colunas com **poucos valores distintos** (estado, mes, pais). Particionar por
> `customer_id` criaria milhares de pastas com arquivos minusculos - o famoso problema de *small files*.

{leia(("Spark: Generic Load/Save Functions", f"{SPARK}/sql-data-sources-load-save-functions.html"))}"""),

    *ex("m01.ex1", "Soma dos quadrados com RDD",
        "Usando **RDD** (`sc.parallelize`, `map`, `reduce`), calcule a soma dos quadrados de 1 a 100 "
        "(1 + 4 + 9 + ... + 10000). A resposta e um numero.",
        "resposta = None  # TODO",
        steps=["`sc = spark.sparkContext`.",
               "`sc.parallelize(range(1, 101))` - lembre que o `range` do Python **exclui** o ultimo numero.",
               "`.map(lambda x: x * x)` eleva cada numero ao quadrado.",
               "`.reduce(lambda a, b: a + b)` soma tudo; `reduce` e uma **acao** e devolve o numero."]),
    *ex("m01.ex2", "Produtos caros",
        "Retorne os produtos com `price > 1000`, apenas com as colunas `product_id`, `name`, `price`.",
        "products = read(spark, 'products')\nresposta = None  # TODO",
        steps=["Filtre com `products.filter(F.col('price') > 1000)`.",
               "Escolha as colunas com `.select('product_id', 'name', 'price')`.",
               "A resposta e o DataFrame (nao chame `show()` - ele devolve `None`)."]),
    *ex("m01.ex3", "Estados distintos",
        "Quantos estados (`state`) distintos existem em `customers`? A resposta e um numero.",
        "resposta = None  # TODO",
        steps=["Leia com `read(spark, 'customers')`.",
               "`select('state').distinct()` deixa um estado por linha.",
               "`.count()` devolve o numero. (Alternativa: `F.countDistinct('state')` dentro de um `agg`.)"]),
    *ex("m01.ex4", "Pedidos cancelados",
        "Retorne os pedidos com `status == 'canceled'` com as colunas `order_id`, `customer_id` e "
        "`order_date` (tipo **DATE**, derivado de `order_ts`).",
        "orders = read(spark, 'orders')\nresposta = None  # TODO",
        steps=["Filtre `F.col('status') == 'canceled'`.",
               "`F.to_date('order_ts')` converte TIMESTAMP em DATE; de o nome com `.alias('order_date')`.",
               "Faca tudo num `select('order_id', 'customer_id', F.to_date(...).alias('order_date'))`.",
               "Confira o tipo com `resposta.printSchema()`: `order_date` deve ser `date`."]),
    *ex("m01.ex5", "Parquet particionado",
        "Remova as linhas duplicadas de `customers` e escreva em Parquet **particionado por `state`** "
        "no caminho abaixo. A resposta e o caminho.",
        "caminho = str(LAKE / 'm01_customers_parquet')\n# TODO: escrever o parquet\nresposta = caminho",
        steps=["`read(spark, 'customers').dropDuplicates()` remove as linhas 100% iguais.",
               "`.write.mode('overwrite')` permite rodar a celula mais de uma vez.",
               "`.partitionBy('state').parquet(caminho)` grava uma pasta por estado.",
               "Confira: `import os; os.listdir(caminho)` deve mostrar pastas `state=...`."]),
    quiz(
        ("`df.filter(...)` sozinho executa alguma coisa?",
         "Nao. E uma transformacao: so anota o plano. Algo so roda quando uma acao (`count`, `show`, `write`...) e chamada."),
        ("Quais destas causam shuffle: `select`, `filter`, `groupBy`, `join`, `distinct`, `withColumn`?",
         "`groupBy`, `join` e `distinct` (wide). `select`, `filter` e `withColumn` sao narrow. "
         "Obs.: joins com broadcast evitam o shuffle do lado grande (modulo 04)."),
        ("Por que Parquet e mais rapido que CSV para `SELECT name FROM tabela`?",
         "Parquet e colunar: le so a coluna `name` (column pruning) e pode pular blocos pelas estatisticas (pushdown)."),
        ("No Spark 4, o que acontece com `CAST('abc' AS INT)`? E como evitar o erro?",
         "Da erro, porque o modo ANSI vem ligado. Use `try_cast('abc' AS INT)`, que devolve `null`."),
        ("Por que `df.withColumn(...)` sem atribuir a uma variavel parece nao fazer nada?",
         "DataFrames sao imutaveis: a transformacao devolve um DataFrame novo, que precisa ser guardado."),
    ),
    resumo("Use **DataFrame** (otimizado pelo Catalyst); RDD so para entender o que acontece por baixo.",
           "Transformacoes sao **lazy**; **acoes** disparam jobs.",
           "Operacoes **wide** (groupBy, join, distinct, orderBy) causam **shuffle** = `Exchange` no plano.",
           "Declare **schemas**; no Spark 4 o modo **ANSI** transforma dados invalidos em erro (use `try_*`).",
           "Prefira **Parquet/Delta**; `partitionBy` so em colunas com poucos valores distintos."),
]

# =====================================================================================  02
LESSONS["02_dataframe_sql"] = [
    (M, """# 02 - DataFrame API x Spark SQL

**Ao final deste notebook voce vai saber:**
- escrever a mesma consulta com a DataFrame API e com SQL (e traduzir de uma para outra);
- criar temp views para consultar DataFrames com SQL;
- fazer agregacoes com `groupBy` + `agg`;
- usar funcoes built-in de condicao, nulos, datas e strings;
- por que evitar UDFs Python.

**Tempo estimado:** 60 min | **Pre-requisitos:** modulo 01."""),
    (M, f"""## Duas APIs, um motor
```
DataFrame API  --+
                 +--> plano logico --> Catalyst (otimiza) --> plano fisico --> execucao
Spark SQL      --+
```
As duas APIs geram **o mesmo plano** - nao existe uma mais rapida. Escolha a que deixa o codigo mais legivel,
e misture a vontade.

**Temp views:** `df.createOrReplaceTempView("nome")` torna um DataFrame consultavel por SQL enquanto a sessao
durar. Nao grava nada em disco. O helper `register_views(spark)` cria as views `customers`, `products`, `orders`,
`order_items` e `events`.

> **No Databricks** o mais comum e consultar **tabelas do catalogo** (Unity Catalog), como
> `SELECT * FROM catalogo.schema.tabela`, em vez de temp views.

{leia(("Spark: CREATE VIEW / temp views", f"{SPARK}/sql-ref-syntax-ddl-create-view.html"),
      ("Spark: SELECT", f"{SPARK}/sql-ref-syntax-qry-select.html"))}"""),
    (C, """@setup
register_views(spark)  # customers, products, orders, order_items, events
print([t.name for t in spark.catalog.listTables()])"""),

    (M, f"""## Dicionario DataFrame API <-> SQL

| DataFrame API | SQL |
|---|---|
| `select("a", F.col("b").alias("x"))` | `SELECT a, b AS x` |
| `filter(...)` / `where(...)` | `WHERE ...` |
| `groupBy("a").agg(F.sum("b"))` | `SELECT a, SUM(b) ... GROUP BY a` |
| `filter(...)` **depois** do `agg` | `HAVING ...` |
| `orderBy(F.desc("a"))` | `ORDER BY a DESC` |
| `limit(10)` | `LIMIT 10` |
| `join(outro, "chave", "left")` | `LEFT JOIN outro USING (chave)` |
| `withColumn("c", expr)` | `SELECT *, expr AS c` |
| `distinct()` | `SELECT DISTINCT` |
| `F.expr("sql aqui")` / `selectExpr(...)` | trecho de SQL dentro da DataFrame API |

**Ordem logica do SQL** (ajuda a entender erros como "coluna nao existe"):
`FROM/JOIN -> WHERE -> GROUP BY -> HAVING -> SELECT -> ORDER BY -> LIMIT`.
Por isso um alias criado no `SELECT` nao pode ser usado no `WHERE`.

{leia(("Spark: GROUP BY", f"{SPARK}/sql-ref-syntax-qry-select-groupby.html"),
      ("Spark: WITH (CTE)", f"{SPARK}/sql-ref-syntax-qry-select-cte.html"))}"""),

    (M, """## Anatomia de uma agregacao
`groupBy` escolhe **as chaves** e `agg` diz **o que calcular** para cada grupo. Cada agregacao ganha um nome com `alias`."""),
    (C, """orders = read(spark, "orders")
(orders.groupBy("channel")
    .agg(F.count("*").alias("pedidos"),
         F.countDistinct("customer_id").alias("clientes"),
         F.min("order_ts").alias("primeiro_pedido"))
    .orderBy(F.desc("pedidos"))
    .show())

spark.sql(\"\"\"
    SELECT channel,
           COUNT(*)                    AS pedidos,
           COUNT(DISTINCT customer_id) AS clientes,
           MIN(order_ts)               AS primeiro_pedido
    FROM orders
    GROUP BY channel
    ORDER BY pedidos DESC
\"\"\").show()"""),

    (M, "## Um exemplo maior nas duas APIs: ticket medio por canal\nPrimeiro somamos o valor de cada pedido, depois tiramos a media por canal. Em SQL, a CTE (`WITH`) faz o papel da variavel intermediaria."),
    (C, """orders, items = read(spark, "orders"), read(spark, "order_items")

api = (orders.join(items, "order_id")
       .groupBy("channel", "order_id")
       .agg(F.sum(F.col("quantity") * F.col("unit_price")).alias("valor"))
       .groupBy("channel")
       .agg(F.round(F.avg("valor"), 2).alias("ticket_medio")))

sql = spark.sql(\"\"\"
    WITH por_pedido AS (
        SELECT o.channel, o.order_id, SUM(i.quantity * i.unit_price) AS valor
        FROM orders o JOIN order_items i ON o.order_id = i.order_id
        GROUP BY o.channel, o.order_id
    )
    SELECT channel, ROUND(AVG(valor), 2) AS ticket_medio FROM por_pedido GROUP BY channel
\"\"\")
api.show(); sql.show()"""),
    (C, "api.explain()\nsql.explain()  # compare: os planos fisicos sao equivalentes"),

    (M, f"""## Funcoes built-in
O modulo `pyspark.sql.functions` (importado como `F`) tem centenas de funcoes - quase tudo que existe em SQL.
Antes de escrever logica propria, procure na lista.

{leia(("pyspark.sql.functions (API)", f"{PYAPI}/reference/pyspark.sql/functions.html"),
      ("Spark: Built-in Functions (SQL)", f"{SPARK}/sql-ref-functions.html"))}

### Condicional: `when` / `otherwise` (`CASE WHEN` em SQL)
As condicoes sao testadas **em ordem**; a primeira verdadeira vence. Sem `otherwise`, o resto vira `null`."""),
    (C, """(orders
    .withColumn("situacao",
                F.when(F.col("status") == "delivered", "finalizado")
                 .when(F.col("status") == "canceled", "cancelado")
                 .otherwise("em andamento"))
    .groupBy("situacao").count()
    .show())"""),

    (M, """### Nulos
`null` significa "valor desconhecido" e tem regras proprias:
- `null == null` **nao** e verdadeiro (e `null`) - por isso use `isNull()` / `isNotNull()`;
- `F.count("coluna")` **ignora** nulos, `F.count("*")` conta todas as linhas;
- `F.coalesce(a, b)` devolve o primeiro valor nao nulo; `fillna` / `dropna` preenchem ou removem nulos."""),
    (C, """customers = read(spark, "customers")
customers.select(
    F.count("*").alias("linhas"),
    F.count("email").alias("com_email"),
    F.sum(F.col("email").isNull().cast("int")).alias("sem_email"),
).show()

customers.select("customer_id", F.coalesce("email", F.lit("sem-email")).alias("email")).show(5)"""),

    (M, f"""### Datas
| funcao | exemplo -> resultado |
|---|---|
| `to_date(ts)` | `2025-03-15 10:20:00` -> `2025-03-15` |
| `date_format(ts, 'yyyy-MM')` | -> `'2025-03'` (string) |
| `date_trunc('month', ts)` | -> `2025-03-01 00:00:00` (timestamp) |
| `year`, `month`, `dayofweek` | partes da data (1 = domingo em `dayofweek`) |
| `datediff(fim, inicio)` | dias entre duas datas |
| `add_months(d, n)`, `date_add(d, n)` | somar meses / dias |

{leia(("Spark: Datetime Patterns (yyyy, MM, dd...)", f"{SPARK}/sql-ref-datetime-pattern.html"))}"""),
    (C, """orders.select(
    "order_ts",
    F.to_date("order_ts").alias("data"),
    F.date_format("order_ts", "yyyy-MM").alias("mes"),
    F.date_trunc("month", "order_ts").alias("inicio_do_mes"),
    F.dayofweek("order_ts").alias("dia_semana"),
    F.datediff(F.lit("2025-12-31"), "order_ts").alias("dias_ate_fim_do_ano"),
).show(5)"""),

    (M, "### Strings"),
    (C, """customers.filter(F.col("email").isNotNull()).select(
    "name",
    F.lower("name").alias("minusculo"),
    F.split("email", "@").getItem(1).alias("dominio"),
    F.regexp_extract("email", r"^([^@]+)@", 1).alias("usuario"),
    F.concat_ws(" / ", "city", "state").alias("local"),
).show(5, truncate=False)"""),

    (M, f"""## UDF: so quando nao houver built-in
Uma **UDF** (user-defined function) Python e uma funcao sua aplicada linha a linha. O custo:
1. cada linha sai da JVM, e serializada, vai para um processo Python, volta e e desserializada
   (no plano aparece **`BatchEvalPython`**);
2. o otimizador nao enxerga dentro dela (nao da para empurrar filtros, por exemplo).

**Ordem de preferencia:** funcao built-in -> expressao SQL (`F.expr`) -> **pandas UDF** (vetorizada via Arrow)
-> UDF Python comum.

{leia(("Spark: Python UDFs", f"{PYAPI}/user_guide/udfandudtf.html"),
      ("Spark: Arrow e pandas UDFs", f"{PYAPI}/tutorial/sql/arrow_pandas.html"),
      ("Databricks: UDFs", f"{DBX}/udf/"))}"""),
    (C, """from pyspark.sql.types import StringType

@F.udf(StringType())
def dominio_udf(email):
    return email.split("@")[1] if email else None

c = read(spark, "customers")
c.select(dominio_udf("email").alias("d")).explain()               # BatchEvalPython: sai da JVM
c.select(F.split("email", "@").getItem(1).alias("d")).explain()   # 100% JVM"""),
    (M, "Se precisar mesmo de Python, a **pandas UDF** processa lotes inteiros (uma `pandas.Series` por vez) em vez de linha a linha:"),
    (C, """import pandas as pd

@F.pandas_udf("string")
def dominio_pandas(emails: pd.Series) -> pd.Series:
    return emails.str.split("@").str[1]

c.select("email", dominio_pandas("email").alias("dominio")).show(3)"""),

    *ex("m02.ex1", "Receita por categoria (DataFrame API)",
        "Usando a **DataFrame API**, calcule a receita (`quantity * unit_price`) por `category`. "
        "Colunas: `category`, `revenue` (arredondada com 2 casas).",
        "resposta = None  # TODO",
        steps=["`order_items` tem `product_id`, `quantity`, `unit_price`; a `category` esta em `products`.",
               "Junte: `read(spark, 'order_items').join(read(spark, 'products'), 'product_id')`.",
               "`groupBy('category')`.",
               "`.agg(F.round(F.sum(F.col('quantity') * F.col('unit_price')), 2).alias('revenue'))` - "
               "arredonde **depois** de somar."]),
    *ex("m02.ex2", "Pedidos por canal e status (SQL)",
        "Com **`spark.sql`**, conte os pedidos por `channel` e `status`. Colunas: `channel`, `status`, `n_orders`.",
        "resposta = spark.sql(\"\"\"\n    -- TODO\n\"\"\")",
        steps=["A view `orders` ja existe (criada por `register_views`).",
               "`SELECT channel, status, COUNT(*) AS n_orders FROM orders`",
               "Toda coluna do SELECT que nao e agregacao precisa estar no `GROUP BY channel, status`."]),
    *ex("m02.ex3", "Receita mensal (SQL)",
        "Com **SQL**, calcule a receita mensal apenas de pedidos `delivered`. Colunas: `month` (string `yyyy-MM`) "
        "e `revenue` (2 casas), **ordenado por month**.",
        "resposta = spark.sql(\"\"\"\n    -- TODO\n\"\"\")",
        steps=["`FROM orders o JOIN order_items i ON o.order_id = i.order_id`.",
               "`WHERE o.status = 'delivered'`.",
               "`date_format(o.order_ts, 'yyyy-MM') AS month` e `ROUND(SUM(i.quantity * i.unit_price), 2) AS revenue`.",
               "`GROUP BY` o mes (repita a expressao `date_format(...)` ou use `GROUP BY 1`) e `ORDER BY month`."]),
    *ex("m02.ex4", "E-mails faltando",
        "Conte, por `state`, quantos clientes estao com `email` nulo (use os dados brutos, com duplicatas). "
        "Colunas: `state`, `missing_emails`.",
        "resposta = None  # TODO",
        steps=["`read(spark, 'customers')` sem `dropDuplicates`.",
               "Filtre `F.col('email').isNull()`.",
               "`groupBy('state').agg(F.count('*').alias('missing_emails'))`."]),
    *ex("m02.ex5", "Faixa de preco sem UDF",
        "Classifique cada produto em `tier`: `baixo` (price < 100), `medio` (< 1000) ou `alto`. "
        "Colunas: `product_id`, `tier`. **Proibido UDF** - o check inspeciona o plano!",
        "resposta = None  # TODO",
        steps=["`F.when(F.col('price') < 100, 'baixo')`",
               "`.when(F.col('price') < 1000, 'medio')` - como a primeira condicao ja pegou os < 100, aqui sobra 100 a 999.99.",
               "`.otherwise('alto')` e `.alias('tier')`, dentro de um `select('product_id', ...)`."]),
    quiz(
        ("DataFrame API ou SQL: qual e mais rapido?",
         "Nenhum: os dois viram o mesmo plano no Catalyst. Escolha pela legibilidade."),
        ("Qual a diferenca entre `COUNT(email)` e `COUNT(*)`?",
         "`COUNT(email)` ignora linhas com `email` nulo; `COUNT(*)` conta todas as linhas."),
        ("Como filtrar o resultado **depois** de agregar, em SQL e na DataFrame API?",
         "Em SQL com `HAVING`; na DataFrame API com um `filter` depois do `agg`."),
        ("Por que `F.when` e melhor que uma UDF para classificar produtos?",
         "Roda dentro da JVM (sem serializar para Python) e o otimizador entende a expressao."),
        ("Por que `WHERE total > 10` falha quando `total` e um alias criado no SELECT?",
         "Porque o `WHERE` e avaliado antes do `SELECT` na ordem logica do SQL. Use `HAVING` (se for agregacao) ou uma subquery/CTE."),
    ),
    resumo("DataFrame API e SQL geram o **mesmo plano** - misture a vontade.",
           "`groupBy(...).agg(...)` com `alias` em cada agregacao; `HAVING` = `filter` depois do `agg`.",
           "Nulos: `isNull`, `coalesce`, e lembre que `count(col)` ignora nulos.",
           "Built-in > `F.expr` > pandas UDF > UDF Python."),
]

# =====================================================================================  03
LESSONS["03_joins_window"] = [
    (M, """# 03 - Joins e Window Functions

**Ao final deste notebook voce vai saber:**
- escolher o tipo de join certo, inclusive `left_semi` e `left_anti`;
- evitar as armadilhas de join (chaves duplicadas, nulos, colunas ambiguas);
- usar window functions para ranking, linha anterior/seguinte e totais acumulados;
- deduplicar mantendo a linha certa.

**Tempo estimado:** 75 min | **Pre-requisitos:** modulo 02."""),
    (C, "@setup\nregister_views(spark)"),

    (M, f"""## Tipos de join
| tipo | retorna | pergunta que responde |
|---|---|---|
| `inner` | so o que casa dos dois lados | "clientes **com** seus pedidos" |
| `left` | tudo da esquerda; direita vira `null` se nao casar | "todos os clientes, com pedidos se houver" |
| `right` / `full` | idem, preservando a direita / os dois lados | |
| `left_semi` | linhas da esquerda **que tem** par, **sem** colunas da direita | "quais clientes compraram?" (`EXISTS`) |
| `left_anti` | linhas da esquerda **sem** par | "quais clientes **nunca** compraram?" (`NOT EXISTS`) |
| `cross` | todas as combinacoes (produto cartesiano) | raro - cuidado com o tamanho! |

O jeito mais facil de entender e ver com dados minusculos. Repare em cada resultado:
- a Ana tem 2 pedidos (aparece 2 vezes no inner/left);
- a Carla nao tem pedido; o pedido 13 e de um cliente (4) que nao existe.

{leia(("Spark: JOIN", f"{SPARK}/sql-ref-syntax-qry-select-join.html"),
      ("Databricks: JOIN", f"{DBX}/sql/language-manual/sql-ref-syntax-qry-select-join"))}"""),
    (C, """clientes = spark.createDataFrame([(1, "Ana"), (2, "Bruno"), (3, "Carla")], "id INT, nome STRING")
pedidos = spark.createDataFrame([(10, 1), (11, 1), (12, 2), (13, 4)], "pedido INT, id INT")

for tipo in ["inner", "left", "full", "left_semi", "left_anti"]:
    print(f"--- {tipo}")
    clientes.join(pedidos, "id", tipo).orderBy("id").show()"""),
    (M, """> **Armadilhas comuns**
> - **Chave duplicada multiplica linhas:** se a esquerda tem 2 linhas com `id=1` e a direita tem 3, o join gera 6.
>   Sempre se pergunte "a chave e unica em pelo menos um dos lados?". (Nosso `customers` tem duplicatas!)
> - **`null` nunca casa com `null`** num join de igualdade. Se precisar, use `a.k.eqNullSafe(b.k)` (`<=>` em SQL).
> - **Colunas ambiguas:** com `df1.join(df2, df1.id == df2.id)` as duas colunas `id` continuam no resultado.
>   Prefira `join(df2, "id")` (junta pela coluna e mantem uma so) ou use `alias`."""),
    (C, """a = spark.createDataFrame([(1,), (None,)], "k INT")
b = spark.createDataFrame([(1,), (None,)], "k INT")
print("igualdade normal:", a.join(b, a.k == b.k).count(), "linha")      # o null nao casa
print("eqNullSafe:      ", a.join(b, a.k.eqNullSafe(b.k)).count(), "linhas")"""),
    (M, "Agora com os dados reais - `left_semi` equivale a um `EXISTS` do SQL:"),
    (C, """customers = read(spark, "customers").dropDuplicates()
orders = read(spark, "orders")

# clientes gold que ja compraram pelo app
semi = customers.filter("segment = 'gold'").join(orders.filter("channel = 'app'"), "customer_id", "left_semi")
print(semi.count())
spark.sql(\"\"\"
    SELECT COUNT(*) FROM customers c
    WHERE segment = 'gold' AND EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.customer_id AND o.channel = 'app')
\"\"\").show()  # atencao: a view customers tem duplicatas, por isso o numero e maior!"""),

    (M, f"""## Window functions
Calculam algo **para cada linha** olhando um grupo de linhas relacionadas - **sem colapsar** o resultado como o `groupBy`.
```
groupBy:  6 linhas --> 2 linhas (uma por turma)
window:   6 linhas --> 6 linhas (+ uma coluna calculada olhando os colegas da mesma turma)
```
Uma janela tem tres partes:
```python
w = (Window.partitionBy("turma")        # 1. QUEM sao os vizinhos (o grupo)
           .orderBy(F.desc("nota"))     # 2. em que ORDEM
           .rowsBetween(...))           # 3. QUANTOS vizinhos entram no calculo (frame) - opcional
```
Tipos de funcao:
- **Ranking:** `row_number` (1,2,3,4 - nunca empata), `rank` (1,2,2,4 - pula), `dense_rank` (1,2,2,3 - nao pula);
- **Deslocamento:** `lag` (linha anterior), `lead` (proxima linha);
- **Agregacao em janela:** `sum`, `avg`, `count`, `max`... `.over(w)`.

{leia(("Spark: Window Functions", f"{SPARK}/sql-ref-syntax-qry-select-window.html"),
      ("pyspark.sql.Window", f"{PYAPI}/reference/pyspark.sql/api/pyspark.sql.Window.html"),
      ("Databricks: Window functions", f"{DBX}/sql/language-manual/sql-ref-window-functions"))}"""),
    (C, """notas = spark.createDataFrame(
    [("A", "ana", 10), ("A", "bia", 9), ("A", "caio", 9), ("A", "duda", 7), ("B", "eva", 8), ("B", "fabio", 6)],
    "turma STRING, aluno STRING, nota INT")

w = Window.partitionBy("turma").orderBy(F.desc("nota"))
notas.select("*",
             F.row_number().over(w).alias("row_number"),
             F.rank().over(w).alias("rank"),
             F.dense_rank().over(w).alias("dense_rank"),
             F.lag("nota").over(w).alias("nota_do_anterior"),
             F.max("nota").over(Window.partitionBy("turma")).alias("maior_da_turma")).show()"""),
    (M, """Repare que bia e caio empataram: `row_number` desempata de forma arbitraria. Se o desempate importa,
**acrescente colunas no `orderBy`** (ex.: `orderBy(F.desc("nota"), "aluno")`).

Agora com dados reais - numerando os pedidos de cada cliente e trazendo o pedido anterior:"""),
    (C, """w = Window.partitionBy("customer_id").orderBy("order_ts")
(orders
    .withColumn("n_pedido", F.row_number().over(w))
    .withColumn("pedido_anterior", F.lag("order_id").over(w))
    .filter("customer_id = 1")
    .show())

spark.sql(\"\"\"
    SELECT customer_id, order_id, order_ts,
           ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_ts) AS n_pedido,
           LAG(order_id) OVER (PARTITION BY customer_id ORDER BY order_ts) AS pedido_anterior
    FROM orders WHERE customer_id = 1
\"\"\").show()"""),

    (M, """### Frames: total acumulado e media movel
O **frame** diz quais linhas, em relacao a linha atual, entram no calculo:
- `rowsBetween(Window.unboundedPreceding, Window.currentRow)` = do inicio ate a linha atual -> **acumulado**;
- `rowsBetween(-2, 0)` = as 2 linhas anteriores + a atual -> **media movel de 3**.

> Com `orderBy` e **sem** frame explicito, o padrao e `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`
> (acumulado, mas linhas **empatadas** no `orderBy` entram juntas). Sem `orderBy`, o frame e o grupo inteiro."""),
    (C, """vendas = spark.createDataFrame(list(zip(range(1, 8), [10, 20, 30, 40, 50, 60, 70])), "dia INT, valor INT")

acumulado = Window.orderBy("dia").rowsBetween(Window.unboundedPreceding, Window.currentRow)
movel_3 = Window.orderBy("dia").rowsBetween(-2, 0)
vendas.select("*",
              F.sum("valor").over(acumulado).alias("acumulado"),
              F.avg("valor").over(movel_3).alias("media_3_dias")).show()"""),
    (M, """> **Custo:** cada `partitionBy` diferente gera um shuffle + ordenacao. E uma janela **sem** `partitionBy` joga
> **todos** os dados numa unica particao (o Spark avisa com `No Partition Defined for Window operation`).
> Tudo bem para 7 linhas ou para 31 dias; perigoso para milhoes de linhas."""),

    (M, """## Deduplicacao
| jeito | o que faz |
|---|---|
| `dropDuplicates()` | remove linhas **100% iguais** |
| `dropDuplicates(["chave"])` | mantem **uma linha qualquer** por chave - nao da para escolher qual! |
| `row_number() over (partition by chave order by criterio) = 1` | mantem **a linha certa** (ex.: a mais recente) |"""),
    (C, """c = read(spark, "customers")
print("bruto:                  ", c.count())
print("dropDuplicates():       ", c.dropDuplicates().count())
print("dropDuplicates([id]):   ", c.dropDuplicates(["customer_id"]).count())

# o padrao "mais recente por chave" - aqui, o pedido mais recente de cada cliente
w = Window.partitionBy("customer_id").orderBy(F.desc("order_ts"), F.desc("order_id"))
ultimo_pedido = orders.withColumn("rn", F.row_number().over(w)).filter("rn = 1").drop("rn")
ultimo_pedido.show(5)"""),

    *ex("m03.ex1", "Clientes que nunca compraram",
        "Retorne o `customer_id` dos clientes (sem duplicatas) que **nunca** fizeram um pedido.",
        "resposta = None  # TODO",
        steps=["Clientes sem duplicatas: `read(spark, 'customers').dropDuplicates()`.",
               "\"Linhas da esquerda **sem** par na direita\" = `left_anti`.",
               "`.join(read(spark, 'orders'), 'customer_id', 'left_anti')`.",
               "`.select('customer_id')`."]),
    *ex("m03.ex2", "Top 3 produtos por categoria",
        "Calcule a receita por produto e retorne os **3 maiores de cada categoria**. Desempate por `product_id` "
        "crescente. Colunas: `category`, `product_id`, `revenue` (2 casas), `rank` (1 a 3).",
        "resposta = None  # TODO",
        steps=["Junte `order_items` com `products` por `product_id`.",
               "`groupBy('category', 'product_id')` e `revenue = round(sum(quantity * unit_price), 2)`.",
               "Janela: `Window.partitionBy('category').orderBy(F.desc('revenue'), 'product_id')`.",
               "`F.row_number().over(w).alias('rank')` (row_number, para ter exatamente 3 por categoria).",
               "Filtre `rank <= 3` e selecione as 4 colunas."]),
    *ex("m03.ex3", "Dias desde o pedido anterior",
        "Para cada pedido, calcule `days_since_prev`: dias (`datediff`) desde o pedido anterior do mesmo cliente "
        "(ordene por `order_ts`, `order_id`; null no primeiro). Colunas: `order_id`, `customer_id`, `days_since_prev`.",
        "resposta = None  # TODO",
        steps=["Janela: `Window.partitionBy('customer_id').orderBy('order_ts', 'order_id')`.",
               "`F.lag('order_ts').over(w)` traz o `order_ts` do pedido anterior (null no primeiro).",
               "`F.datediff('order_ts', <anterior>)` da os dias de diferenca; null continua null.",
               "Selecione as 3 colunas."]),
    *ex("m03.ex4", "Receita acumulada",
        "Para **janeiro/2025**, pedidos `delivered`: receita diaria e acumulada. Colunas: `date` (DATE), "
        "`revenue` e `cumulative_revenue` (2 casas), **ordenado por date**.",
        "resposta = None  # TODO",
        steps=["Filtre `orders`: `status = 'delivered'` e `order_ts` em janeiro/2025 "
               "(ex.: `F.date_format('order_ts', 'yyyy-MM') == '2025-01'`).",
               "Junte com `order_items` e crie `date = F.to_date('order_ts')`.",
               "`groupBy('date')` com `revenue = sum(quantity * unit_price)`.",
               "Acumulado: `F.sum('revenue').over(Window.orderBy('date').rowsBetween(Window.unboundedPreceding, Window.currentRow))`.",
               "Arredonde as duas colunas com `F.round(..., 2)` no final e ordene por `date`."]),
    *ex("m03.ex5", "Ultimo evento da sessao",
        "Em `events`, pegue o **ultimo** evento de cada `session_id` (maior `event_ts`, desempate pelo maior "
        "`event_id`). Colunas: `session_id`, `event_id`, `event_type`.",
        "resposta = None  # TODO",
        steps=["E o padrao \"mais recente por chave\" da secao de deduplicacao.",
               "Janela: `partitionBy('session_id').orderBy(F.desc('event_ts'), F.desc('event_id'))`.",
               "`row_number() == 1` e selecione as 3 colunas."]),
    quiz(
        ("Qual a diferenca entre `left_semi` e `inner` join?",
         "`left_semi` so filtra a esquerda (sem colunas da direita) e **nao duplica** linhas quando ha varios pares; "
         "`inner` traz as colunas dos dois lados e repete a linha para cada par."),
        ("Notas 10, 9, 9, 7: quais os valores de `rank` e `dense_rank`?",
         "`rank`: 1, 2, 2, 4. `dense_rank`: 1, 2, 2, 3. (`row_number`: 1, 2, 3, 4.)"),
        ("Por que uma janela sem `partitionBy` e perigosa em dados grandes?",
         "Todos os dados vao para uma unica particao/task - sem paralelismo e com risco de faltar memoria."),
        ("`dropDuplicates(['customer_id'])` sempre mantem a mesma linha?",
         "Nao - mantem uma linha qualquer. Para escolher (ex.: a mais recente) use `row_number` com `orderBy`."),
        ("Um join de `a` (2 linhas com id=1) com `b` (3 linhas com id=1) gera quantas linhas?",
         "6 - cada linha de um lado casa com todas as do outro."),
    ),
    resumo("`left_semi` = EXISTS, `left_anti` = NOT EXISTS; cuidado com chaves duplicadas e nulos.",
           "Window = calculo por linha olhando o grupo: `partitionBy` + `orderBy` + frame.",
           "`row_number` / `rank` / `dense_rank` diferem nos empates; desempate com mais colunas no `orderBy`.",
           "Deduplicar \"a linha certa\" = `row_number() == 1`."),
]

# =====================================================================================  04
LESSONS["04_performance"] = [
    (M, """# 04 - Performance e Tuning

**Ao final deste notebook voce vai saber:**
- ler um plano de execucao (`explain`) e achar os shuffles;
- controlar particoes (`repartition` x `coalesce`);
- quando o Spark usa broadcast join e como forcar;
- identificar **skew** e resolver com salting;
- usar cache do jeito certo;
- aproveitar partition pruning, predicate pushdown e o AQE.

**Tempo estimado:** 90 min | **Pre-requisitos:** modulos 01 a 03.

Este modulo usa `sales_large`: **5 milhoes de linhas**, com **40% das vendas no `product_id` 1** (skew proposital).
Mantenha a **Spark UI (http://localhost:4040)** aberta o tempo todo."""),

    (M, f"""## Como o Spark executa uma query
```
seu codigo --> plano logico --(Catalyst)--> plano otimizado --> plano fisico --> jobs --> stages --> tasks
```
- Cada **shuffle** (`Exchange` no plano) quebra um stage.
- Cada **particao** vira uma **task**. Poucas particoes = pouco paralelismo; muitas = overhead de agendamento.
- Quase todo tuning se resume a **ler menos dados** e **shufflar menos dados**.

**Os problemas classicos de performance** (o guia de Spark UI do Databricks organiza o diagnostico assim):

| problema | sintoma na Spark UI | remedio tipico |
|---|---|---|
| **Shuffle** grande | muito *Shuffle Read/Write* em Stages | broadcast join, filtrar/agregar antes, menos colunas |
| **Skew** | uma task muito mais lenta que a mediana | AQE skew join, salting, broadcast |
| **Spill** | *Spill (Memory/Disk)* > 0 | particoes menores, mais memoria |
| **Small files** | leitura lenta com milhares de arquivos | `coalesce` antes de escrever, `OPTIMIZE` (Delta) |
| **Serializacao** | `BatchEvalPython` no plano | trocar UDF por built-in |

{leia(("Spark: Performance Tuning", f"{SPARK}/sql-performance-tuning.html"),
      ("Databricks: diagnosticar com a Spark UI", f"{DBX}/optimizations/spark-ui-guide/"))}"""),
    (C, """@setup
from sparklab.datagen import generate_large
from sparklab.solutions.m04 import write_sales_by_month
from sparklab import plan_checks as pc

sales = spark.read.parquet(generate_large(spark))  # primeira vez demora ~1 min
products = read(spark, "products")
print(sales.count(), "linhas,", sales.rdd.getNumPartitions(), "particoes")
sales.printSchema()"""),

    (M, f"""## Lendo planos: `explain`
`df.explain("formatted")` mostra o plano fisico numerado, com detalhes de cada operador abaixo.
Leia de **baixo para cima** (ou pela numeracao). O que procurar:

| no plano | significa |
|---|---|
| `Exchange hashpartitioning(col, n)` | **shuffle** por `col` em `n` particoes |
| `BroadcastExchange` + `BroadcastHashJoin` | lado pequeno copiado para todos (sem shuffle do lado grande) |
| `SortMergeJoin` | join com shuffle + ordenacao dos dois lados |
| `HashAggregate` duas vezes | agregacao **parcial** antes do shuffle + **final** depois (reduz o que trafega) |
| `FileScan` com `PushedFilters` | filtro empurrado para o leitor Parquet (*predicate pushdown*) |
| `FileScan` com `PartitionFilters` | pastas de particao puladas (*partition pruning*) |
| `AdaptiveSparkPlan isFinalPlan=false` | o AQE vai reotimizar durante a execucao |

{leia(("Spark: EXPLAIN", f"{SPARK}/sql-ref-syntax-qry-explain.html"))}"""),
    (C, """q = sales.filter("amount > 100").groupBy("product_id").agg(F.sum("amount"))
q.explain("formatted")"""),

    (M, f"""## Particoes
| operacao | shuffle? | uso |
|---|---|---|
| `repartition(n)` / `repartition(n, "col")` | **sim** | aumentar/diminuir particoes, ou agrupar por chave |
| `coalesce(n)` | **nao** | so **diminuir**, juntando particoes vizinhas - otimo antes de escrever poucos arquivos |
| `spark.sql.shuffle.partitions` | - | numero de particoes **depois** de um shuffle (aqui 8; padrao 200) |

**Regras de bolso:** particoes de ~100-200 MB; pelo menos 2-3x mais tasks que nucleos. Com o AQE ligado, o Spark
junta particoes pequenas pos-shuffle automaticamente, entao ajustar `shuffle.partitions` a mao ficou menos critico.

{leia(("Spark: Performance Tuning - particoes", f"{SPARK}/sql-performance-tuning.html"))}"""),
    (C, """print("nucleos:              ", spark.sparkContext.defaultParallelism)
print("repartition(32):      ", sales.repartition(32).rdd.getNumPartitions())
print("coalesce(2):          ", sales.coalesce(2).rdd.getNumPartitions())"""),
    *ex("m04.ex1", "Repartition por chave",
        "Reparticione `sales` em **16 particoes por hash de `customer_id`**.",
        "resposta = None  # TODO",
        steps=["`repartition` aceita o numero e a(s) coluna(s): `sales.repartition(16, 'customer_id')`.",
               "Todas as linhas do mesmo cliente vao parar na mesma particao.",
               "Confira com `resposta.rdd.getNumPartitions()`."]),

    (M, f"""## Joins: broadcast x sort-merge
```
SORT-MERGE JOIN (dois lados grandes)          BROADCAST HASH JOIN (um lado pequeno)
 sales ---shuffle---\\                          products (pequeno) --copia--> todos os executors
                     >-- ordena e junta          sales: cada particao junta localmente, SEM shuffle
 products --shuffle-/
```
Quando um lado e menor que `spark.sql.autoBroadcastJoinThreshold` (**10 MB** por padrao), o Spark escolhe o
broadcast sozinho. Voce pode forcar com `F.broadcast(df)` ou, em SQL, com o hint `/*+ BROADCAST(t) */`.

> **Cuidado:** broadcast de algo grande estoura a memoria do driver e dos executors. Use so com o lado realmente pequeno.

Vamos desligar o broadcast automatico (e o AQE, que poderia religa-lo) para ver a diferenca:

{leia(("Spark: Join Strategy Hints", f"{SPARK}/sql-ref-syntax-qry-select-hints.html"))}"""),
    (C, """spark.conf.set("spark.sql.autoBroadcastJoinThreshold", -1)
spark.conf.set("spark.sql.adaptive.enabled", "false")

j = sales.join(products, "product_id")
j.explain()          # SortMergeJoin: Exchange nos DOIS lados
%time j.groupBy("category").count().collect()"""),
    *ex("m04.ex2", "Forcar broadcast",
        "Com o broadcast automatico desligado, faca o join de `sales` com `products` usando **broadcast join**. "
        "Compare o tempo e o plano com a celula anterior.",
        "resposta = None  # TODO\n%time resposta.groupBy('category').count().collect()",
        steps=["Envolva o lado **pequeno** com `F.broadcast(...)`.",
               "`sales.join(F.broadcast(products), 'product_id')`.",
               "Rode `resposta.explain()`: deve aparecer `BroadcastHashJoin` e nenhum `Exchange` do lado de `sales`."]),
    (C, """# restaura os defaults
spark.conf.set("spark.sql.autoBroadcastJoinThreshold", 10 * 1024 * 1024)
spark.conf.set("spark.sql.adaptive.enabled", "true")"""),

    (M, f"""## Skew e salting
**Skew** = distribuicao desigual. Com 40% das linhas em `product_id = 1`, depois de um shuffle por `product_id`
uma unica task recebe quase metade dos dados - e o stage inteiro espera por ela.

**Como ver na Spark UI:** Stages -> clique no stage -> *Summary Metrics*: o **Max** da duracao/Shuffle Read fica
muito maior que a **Median**.

**Salting** espalha a chave quente adicionando um numero aleatorio (o "sal") e agrega em **duas etapas**:
```
etapa 1: groupBy(product_id, salt)   (1, 0) (1, 1) ... (1, 15)   <- a chave 1 vira 16 grupos, em 16 tasks
etapa 2: groupBy(product_id)         soma os 16 parciais -> um resultado por produto (poucos dados)
```
Outras solucoes: **AQE skew join** (`spark.sql.adaptive.skewJoin.enabled`, ligado por padrao - mas vale so
para **joins**, nao para agregacoes) e **broadcast**, se um dos lados couber em memoria.

{leia(("Databricks: AQE (inclui skew join)", f"{DBX}/optimizations/aqe"))}"""),
    (C, """# veja o desequilibrio: quantas linhas cada particao recebe apos um shuffle por product_id
por_particao = (sales.repartition(8, "product_id")
                .groupBy(F.spark_partition_id().alias("particao")).count().orderBy("particao"))
por_particao.show()"""),
    *ex("m04.ex3", "Salting",
        "Calcule o `total_amount` (soma de `amount`, 2 casas) por `product_id` usando **salting** "
        "(agregacao em 2 etapas). Colunas: `product_id`, `total_amount`.",
        "N_SALT = 16\nresposta = None  # TODO",
        steps=["Crie o sal: `sales.withColumn('salt', (F.rand() * N_SALT).cast('int'))`.",
               "Etapa 1: `groupBy('product_id', 'salt').agg(F.sum('amount').alias('parcial'))`.",
               "Etapa 2: `groupBy('product_id').agg(F.round(F.sum('parcial'), 2).alias('total_amount'))`.",
               "Compare na Spark UI o Max x Median das tasks com a versao sem salting."]),

    (M, f"""## Cache / persist
Guarda o resultado de um DataFrame para reaproveitar sem recalcular.
- `cache()` = `persist(StorageLevel.MEMORY_AND_DISK)` para DataFrames;
- e **lazy**: so materializa na primeira acao (um `count()` costuma ser usado para isso);
- chame `unpersist()` quando nao precisar mais. Veja a aba **Storage** da UI.

**Vale a pena quando** o mesmo DataFrame caro e usado **varias vezes** (exploracao, ML iterativo, varios writes).
**Nao vale** para algo usado uma vez so, nem para cachear a leitura crua de um Parquet (reler costuma ser barato).

> **No Databricks** existe tambem o *disk cache*, automatico em certos tipos de maquina, que acelera leituras
> repetidas de Parquet/Delta sem voce chamar `cache()`.

{leia(("Spark: RDD Persistence / storage levels", f"{SPARK}/rdd-programming-guide.html#rdd-persistence"),
      ("Databricks: disk cache", f"{DBX}/optimizations/disk-cache"))}"""),
    *ex("m04.ex4", "Cache",
        "Filtre `sales` por `product_id = 1`, coloque em cache e **materialize** o cache.",
        "resposta = None  # TODO",
        steps=["`resposta = sales.filter('product_id = 1').cache()`.",
               "Materialize com uma acao: `resposta.count()`.",
               "Olhe a aba **Storage** da Spark UI."]),
    (C, "resposta.unpersist()"),

    (M, f"""## Partition pruning e predicate pushdown
- **Partition pruning:** filtro na **coluna de particao** -> pastas inteiras nao sao lidas (`PartitionFilters` no plano).
- **Predicate pushdown:** filtro em colunas normais e empurrado para o leitor Parquet, que pula *row groups* pelas
  estatisticas min/max (`PushedFilters`).
- Os dois so funcionam se o filtro for aplicado **direto na coluna** - `F.col("month") == "2025-03"` funciona;
  aplicar uma funcao na coluna de particao pode impedir o pruning.

A celula abaixo grava `sales` particionado por `month` (`yyyy-MM`) e mostra um filtro com pushdown:"""),
    (C, """caminho = write_sales_by_month(spark)  # escreve sales particionado por month (yyyy-MM)
spark.read.parquet(caminho).filter("amount > 400").explain("formatted")"""),
    *ex("m04.ex5", "Partition pruning",
        "Leia o dataset em `caminho` retornando **apenas marco/2025** de forma que o scan use partition pruning.",
        "resposta = None  # TODO",
        steps=["A coluna de particao se chama `month` e tem valores como `'2025-03'`.",
               "`spark.read.parquet(caminho).filter(F.col('month') == '2025-03')`.",
               "`resposta.explain('formatted')`: procure `PartitionFilters` com o seu filtro."]),

    (M, f"""## AQE (Adaptive Query Execution)
Ligado por padrao desde o Spark 3.2. Durante a execucao, com as **estatisticas reais** de cada shuffle, ele:
- **junta particoes pequenas** pos-shuffle (`coalescePartitions`);
- **troca SortMergeJoin por BroadcastHashJoin** se um lado ficou pequeno depois dos filtros;
- **divide particoes com skew** em joins (`skewJoin`).

Na celula abaixo a mesma agregacao roda com 200 particoes de shuffle, sem e com AQE. Depois abra a aba
**SQL / DataFrame** da UI e compare o numero de tasks do ultimo stage de cada uma.

{leia(("Spark: Adaptive Query Execution", f"{SPARK}/sql-performance-tuning.html#adaptive-query-execution"),
      ("Databricks: Adaptive query execution", f"{DBX}/optimizations/aqe"))}"""),
    (C, """spark.conf.set("spark.sql.shuffle.partitions", 200)

spark.conf.set("spark.sql.adaptive.enabled", "false")
%time sales.groupBy("customer_id").agg(F.sum("amount")).collect()

spark.conf.set("spark.sql.adaptive.enabled", "true")
%time sales.groupBy("customer_id").agg(F.sum("amount")).collect()

spark.conf.set("spark.sql.shuffle.partitions", 8)  # volta ao valor do laboratorio"""),

    (M, """## Checklist de tuning
1. **Leia menos:** selecione so as colunas necessarias, filtre cedo, use Parquet/Delta particionado.
2. **Shuffle menos:** broadcast do lado pequeno, agregue antes de juntar quando der.
3. **Olhe a Spark UI:** o stage mais lento, Max x Median das tasks (skew), spill, shuffle read/write.
4. **Evite UDFs Python;** prefira funcoes built-in.
5. **Cache** so o que e reutilizado - e `unpersist` depois.
6. **Deixe o AQE ligado;** ajuste configuracoes so quando a UI mostrar um problema."""),
    quiz(
        ("O que significa `Exchange` num plano fisico?",
         "Um shuffle: dados redistribuidos entre particoes (e um novo stage)."),
        ("`repartition(4)` ou `coalesce(4)` para gravar 4 arquivos a partir de 200 particoes? Por que?",
         "`coalesce(4)`: so junta particoes, sem shuffle. `repartition` faria um shuffle completo (util se as "
         "particoes estiverem muito desbalanceadas)."),
        ("Como reconhecer skew na Spark UI?",
         "No stage, em Summary Metrics, o Max (duracao / shuffle read) e muito maior que a Median."),
        ("Por que o salting precisa de duas etapas de agregacao?",
         "A primeira agrega por (chave, sal), espalhando a chave quente em varias tasks; a segunda junta os parciais "
         "de cada chave, agora com poucos dados."),
        ("`df.cache()` sozinho coloca os dados em memoria?",
         "Nao - e lazy. Os dados so sao guardados na primeira acao sobre o DataFrame."),
    ),
    resumo("Leia o plano: `Exchange` = shuffle, `BroadcastHashJoin` = sem shuffle do lado grande.",
           "`coalesce` diminui sem shuffle; `repartition` redistribui com shuffle.",
           "Skew: veja Max x Median na UI; resolva com AQE (joins), salting ou broadcast.",
           "Cache e lazy e so vale para reuso; pruning e pushdown precisam de filtros diretos na coluna.",
           "AQE ajusta particoes, joins e skew em tempo de execucao - deixe ligado."),
]

# =====================================================================================  05
LESSONS["05_lakehouse"] = [
    (M, f"""# 05 - Lakehouse com Delta Lake

**Ao final deste notebook voce vai saber:**
- o que o Delta Lake resolve e como ele funciona por dentro (`_delta_log`);
- criar tabelas Delta e fazer UPDATE, MERGE (upsert) e time travel;
- como funcionam schema enforcement e schema evolution;
- manter tabelas com OPTIMIZE, Z-ORDER e VACUUM;
- implementar uma dimensao SCD tipo 2.

**Tempo estimado:** 90 min | **Pre-requisitos:** modulos 01 a 03.

> Aqui roda o **Delta Lake open source**. No Databricks, Delta e o formato padrao de toda tabela, e ha recursos
> extras (liquid clustering, predictive optimization, Unity Catalog). Os comandos deste notebook funcionam igual la.

## O problema que o Delta resolve
Um "data lake" de arquivos Parquet puro tem limitacoes serias:
- uma escrita que falha no meio deixa **arquivos pela metade** e leitores veem dados inconsistentes;
- nao ha `UPDATE`, `DELETE` ou `MERGE` - para mudar uma linha, reescreve-se tudo;
- nada impede alguem de gravar colunas com tipos errados;
- nao ha historico: sobrescreveu, perdeu.

**Delta = arquivos Parquet + um log de transacoes** (`_delta_log/`). Cada commit e um arquivo JSON numerado que
diz quais arquivos Parquet **entraram** e quais **sairam** da tabela. Ler a tabela = ler o log e depois so os
arquivos validos.
```
exemplo_delta/
    _delta_log/
        00000000000000000000.json   <- versao 0: "adicione part-A.parquet"
        00000000000000000001.json   <- versao 1 (UPDATE): "remova part-A, adicione part-B"
    part-A....parquet               <- continua no disco (time travel!) ate um VACUUM
    part-B....parquet
```
Isso da: **ACID** (leitores nunca veem escrita pela metade), **MERGE/UPDATE/DELETE**, **time travel**,
**schema enforcement/evolution** e manutencao com **OPTIMIZE** / **VACUUM**.

{leia(("Delta Lake: documentacao", f"{DELTA}/index.html"), ("Databricks: O que e Delta Lake", f"{DBX}/delta/"))}"""),
    (C, "@setup\nfrom delta.tables import DeltaTable\nimport os, json, glob"),
    (M, "Criar uma tabela Delta e so trocar o formato: `.write.format(\"delta\")`. Veja os arquivos criados:"),
    (C, """exemplo = str(LAKE / "exemplo_delta")
read(spark, "products").write.format("delta").mode("overwrite").option("overwriteSchema", "true").save(exemplo)
print(os.listdir(exemplo))
print(os.listdir(os.path.join(exemplo, "_delta_log")))"""),
    (M, "Cada linha do JSON de um commit e uma **acao**: `commitInfo` (quem/quando/o que), `metaData` (schema), `protocol` e `add` (arquivo que entrou). Vamos espiar:"),
    (C, """ultimo_commit = sorted(glob.glob(os.path.join(exemplo, "_delta_log", "*.json")))[-1]
for linha in open(ultimo_commit):
    acao = json.loads(linha)
    tipo = next(iter(acao))
    detalhe = acao[tipo].get("path") or acao[tipo].get("operation") or ""
    print(f"{tipo:12} {detalhe}")"""),
    (M, f"""Da para usar SQL direto sobre o caminho com `delta.\\`caminho\\``. Cada operacao vira uma nova **versao** no historico:

{leia(("Delta: table utility commands (HISTORY, DETAIL, VACUUM, RESTORE)", f"{DELTA}/delta-utility.html"),
      ("Databricks: tutorial Delta Lake", f"{DBX}/delta/tutorial"))}"""),
    (C, """spark.sql(f"SELECT category, COUNT(*) AS n FROM delta.`{exemplo}` GROUP BY category").show()
spark.sql(f"UPDATE delta.`{exemplo}` SET price = price * 1.1 WHERE category = 'Livros'").show()

# historico: API Python ou SQL (DESCRIBE HISTORY)
DeltaTable.forPath(spark, exemplo).history().select("version", "operation", "operationMetrics").show(truncate=False)
spark.sql(f"DESCRIBE HISTORY delta.`{exemplo}`").select("version", "timestamp", "operation").show()"""),
    *ex("m05.ex1", "Criar tabela Delta",
        "Salve `customers` **sem duplicatas** como tabela Delta em `caminho` (modo overwrite).",
        "caminho = str(LAKE / 'm05_customers')\n# TODO\nresposta = caminho",
        steps=["`read(spark, 'customers').dropDuplicates()`.",
               "`.write.format('delta').mode('overwrite').save(caminho)`.",
               "Confira com `spark.read.format('delta').load(caminho).count()` (5000)."]),

    (M, f"""## MERGE (upsert)
O `MERGE` compara uma **origem** (as mudancas) com o **alvo** (a tabela) por uma condicao e decide, linha a linha:
```
origem (s)  --+-- casou com alvo (t)?  --sim-->  WHEN MATCHED      -> UPDATE (ou DELETE)
              |
              +-- nao casou             ------->  WHEN NOT MATCHED  -> INSERT
```
API Python:
```python
(DeltaTable.forPath(spark, caminho).alias("t")
    .merge(origem.alias("s"), "t.id = s.id")
    .whenMatchedUpdate(set={{"col": "s.col"}})   # ou whenMatchedUpdateAll()  -> atualiza todas as colunas
    .whenNotMatchedInsert(values={{...}})        # ou whenNotMatchedInsertAll() -> insere todas as colunas
    .execute())
```
> **Cuidado:** se a origem tiver **duas linhas para a mesma chave**, o MERGE falha (o Delta nao sabe qual aplicar).
> Deduplique a origem antes. E as colunas da origem precisam bater com as do alvo para usar `...All()`.

Exemplo em SQL, com uma origem de 2 linhas (1 produto existente + 1 novo):

{leia(("Delta: merge (upsert)", f"{DELTA}/delta-update.html"), ("Databricks: Upsert com MERGE", f"{DBX}/delta/merge"))}"""),
    (C, """mudancas = spark.createDataFrame(
    [(1, "Produto 1 (renomeado)", "Livros", 9.9), (9999, "Produto novo", "Livros", 19.9)],
    "product_id INT, name STRING, category STRING, price DOUBLE")
mudancas.createOrReplaceTempView("mudancas")

spark.sql(f\"\"\"
    MERGE INTO delta.`{exemplo}` AS t
    USING mudancas AS s
    ON t.product_id = s.product_id
    WHEN MATCHED THEN UPDATE SET *
    WHEN NOT MATCHED THEN INSERT *
\"\"\").show()   # metricas: linhas atualizadas e inseridas"""),
    (C, """updates = read(spark, "customer_updates")
updates.show(5)
print(updates.count(), "linhas: 200 alteracoes + 50 clientes novos")"""),
    *ex("m05.ex2", "Upsert com MERGE",
        "Aplique `customer_updates` (sem a coluna `updated_at`) na tabela do exercicio anterior: atualize "
        "clientes existentes e insira os novos.",
        "# TODO\nresposta = caminho",
        steps=["Origem: `read(spark, 'customer_updates').drop('updated_at')` (fica com as mesmas colunas do alvo).",
               "Alvo: `DeltaTable.forPath(spark, caminho).alias('t')`.",
               "`.merge(origem.alias('s'), 't.customer_id = s.customer_id')`.",
               "`.whenMatchedUpdateAll().whenNotMatchedInsertAll().execute()`.",
               "Confira: 5050 linhas e uma operacao MERGE no `history()`."]),

    (M, f"""## Time travel
Como os arquivos antigos continuam no disco, da para ler qualquer versao anterior:
```python
spark.read.format("delta").option("versionAsOf", 0).load(caminho)
spark.read.format("delta").option("timestampAsOf", "2025-01-01").load(caminho)
```
SQL: `SELECT * FROM delta.\\`caminho\\` VERSION AS OF 0`. Da ate para **voltar** a tabela com `RESTORE`.

Usos reais: auditoria ("como estava ontem?"), reproduzir um treino de ML, desfazer um erro.

{leia(("Delta: time travel", f"{DELTA}/delta-batch.html"), ("Databricks: historico e time travel", f"{DBX}/delta/history"))}"""),
    (C, """spark.sql(f"SELECT COUNT(*) AS linhas_v0 FROM delta.`{exemplo}` VERSION AS OF 0").show()
spark.sql(f"SELECT COUNT(*) AS linhas_agora FROM delta.`{exemplo}`").show()

spark.sql(f"RESTORE TABLE delta.`{exemplo}` TO VERSION AS OF 0").show()  # desfaz UPDATE e MERGE
spark.sql(f"DESCRIBE HISTORY delta.`{exemplo}`").select("version", "operation").show()"""),
    *ex("m05.ex3", "Time travel",
        "Leia a **versao 0** da tabela `m05_customers` (antes do MERGE).",
        "resposta = None  # TODO",
        steps=["A variavel `caminho` ainda aponta para `m05_customers`.",
               "`spark.read.format('delta').option('versionAsOf', 0).load(caminho)`."]),

    (M, f"""## Schema enforcement x evolution
- **Enforcement (padrao):** o Delta **rejeita** uma escrita cujo schema nao bate com o da tabela - protege contra
  lixo (coluna com nome errado, tipo errado).
- **Evolution:** com `.option("mergeSchema", "true")` as colunas novas sao **adicionadas** ao schema; as linhas
  antigas ficam com `null` nelas.
- Para **trocar** o schema inteiro num overwrite: `.option("overwriteSchema", "true")`.

{leia(("Databricks: atualizar o schema", f"{DBX}/delta/update-schema"), ("Delta: schema validation / evolution", f"{DELTA}/delta-batch.html"))}"""),
    (C, """ev = str(LAKE / "m05_events")
eventos = read(spark, "events")
eventos.filter("event_ts < '2025-06-15'").write.format("delta").mode("overwrite").option("overwriteSchema", "true").save(ev)

novos = eventos.filter("event_ts >= '2025-06-15'").withColumn("is_mobile", F.col("event_id") % 2 == 0)
try:
    novos.write.format("delta").mode("append").save(ev)
except Exception as e:
    print("Rejeitado:", str(e).splitlines()[0][:200])"""),
    *ex("m05.ex4", "Schema evolution",
        "Faca o append de `novos` em `ev` permitindo a evolucao de schema.",
        "# TODO\nresposta = ev",
        steps=["E o mesmo append da celula acima...",
               "... com `.option('mergeSchema', 'true')` antes do `.save(ev)`.",
               "Confira: `spark.read.format('delta').load(ev).printSchema()` mostra `is_mobile`."]),

    (M, f"""## Manutencao: OPTIMIZE, Z-ORDER e VACUUM
- **`OPTIMIZE`** compacta muitos arquivos pequenos em poucos arquivos grandes (resolve o *small files*).
- **`ZORDER BY (col)`** reorganiza os dados para que valores proximos de `col` fiquem nos mesmos arquivos. Assim o
  *data skipping* (min/max por arquivo) pula mais arquivos em filtros por `col`.
- **`VACUUM`** apaga do disco arquivos que nao fazem mais parte da tabela e sao mais antigos que a retencao
  (padrao **7 dias**). Economiza espaco, mas **limita o time travel** a esse periodo.

> **No Databricks** o recomendado hoje e **liquid clustering** (`CLUSTER BY`) no lugar de particionamento + Z-ORDER,
> e o *predictive optimization* pode rodar OPTIMIZE/VACUUM automaticamente.

{leia(("Delta: optimizations", f"{DELTA}/optimizations-oss.html"), ("Databricks: OPTIMIZE", f"{DBX}/delta/optimize"),
      ("Databricks: data skipping e Z-order", f"{DBX}/delta/data-skipping"), ("Databricks: VACUUM", f"{DBX}/delta/vacuum"),
      ("Databricks: liquid clustering", f"{DBX}/delta/clustering"))}"""),
    (C, """# gera small files de proposito e compacta
small = str(LAKE / "exemplo_small")
read(spark, "events").repartition(50).write.format("delta").mode("overwrite").save(small)
spark.sql(f"DESCRIBE DETAIL delta.`{small}`").select("numFiles").show()
spark.sql(f"OPTIMIZE delta.`{small}` ZORDER BY (customer_id)").select("metrics.numFilesAdded", "metrics.numFilesRemoved").show()
spark.sql(f"DESCRIBE DETAIL delta.`{small}`").select("numFiles").show()"""),
    (M, "Os 50 arquivos antigos continuam no disco (para time travel). O `VACUUM ... DRY RUN` lista o que seria apagado, sem apagar. (`RETAIN 0 HOURS` so funciona porque o laboratorio desliga a trava de seguranca - nunca faca isso em producao.)"),
    (C, """spark.sql(f"VACUUM delta.`{small}` RETAIN 0 HOURS DRY RUN").show(5, truncate=False)"""),

    (M, f"""## SCD tipo 2
Uma dimensao **Slowly Changing Dimension tipo 2** guarda o **historico**: cada mudanca fecha a versao atual e
insere uma nova. Assim da para responder "em qual segmento o cliente estava quando fez aquele pedido?".

| customer_id | segment | city | valid_from | valid_to | is_current |
|---|---|---|---|---|---|
| 10 | bronze | Santos | 2024-12-31 | 2025-01-15 | false |
| 10 | gold | Campinas | 2025-01-15 | null | true |

**Algoritmo:**
1. Descubra quem **realmente mudou** (compare `segment`/`city` com a versao atual) e quem e **novo**.
2. **MERGE** fechando as versoes atuais de quem mudou: `valid_to = updated_at`, `is_current = false`.
3. **Append** das versoes novas (mudados + novos) com `valid_from = updated_at`, `valid_to = null`, `is_current = true`.

{leia(("Delta: exemplo de SCD tipo 2 com merge", f"{DELTA}/delta-update.html"))}"""),
    (C, """dim = str(LAKE / "m05_dim_customers")
inicial = read(spark, "customers").dropDuplicates().select(
    "customer_id", "segment", "city",
    F.lit("2024-12-31").cast("date").alias("valid_from"),
    F.lit(None).cast("date").alias("valid_to"),
    F.lit(True).alias("is_current"),
)
inicial.write.format("delta").mode("overwrite").option("overwriteSchema", "true").save(dim)"""),
    *ex("m05.ex5", "SCD tipo 2",
        "Aplique `customer_updates` na dimensao `dim` como **SCD tipo 2**, usando `updated_at` como data de "
        "mudanca. Atualizacoes que nao mudam segment nem city devem ser ignoradas.",
        "# TODO\nresposta = dim",
        steps=["`atuais = spark.read.format('delta').load(dim).filter('is_current')`.",
               "`mudancas`: `customer_updates` (alias `u`) com **left join** em `atuais` (alias `c`) por `customer_id`, "
               "filtrando `c.customer_id IS NULL OR u.segment <> c.segment OR u.city <> c.city`; selecione "
               "`customer_id, u.segment, u.city, u.updated_at`.",
               "Materialize `mudancas` **antes** do MERGE (`.localCheckpoint()`), senao ela seria recalculada lendo a tabela ja alterada.",
               "MERGE: `.merge(mudancas.alias('s'), 't.customer_id = s.customer_id AND t.is_current')` com "
               "`.whenMatchedUpdate(set={'valid_to': 's.updated_at', 'is_current': 'false'})`.",
               "Append das versoes novas: `valid_from = updated_at`, `valid_to = null` (DATE), `is_current = true`, "
               "nas mesmas colunas e ordem da dimensao."]),
    quiz(
        ("O que tem dentro de `_delta_log/` e para que serve?",
         "Um JSON por commit listando arquivos adicionados/removidos, schema e metadados. E a fonte da verdade sobre "
         "quais arquivos formam cada versao da tabela."),
        ("O que acontece se a origem de um MERGE tiver duas linhas com a mesma chave?",
         "O MERGE falha (varias linhas da origem casando com a mesma linha do alvo). Deduplique antes."),
        ("Qual a diferenca entre `mergeSchema` e `overwriteSchema`?",
         "`mergeSchema` adiciona colunas novas ao schema existente; `overwriteSchema` substitui o schema inteiro (num overwrite)."),
        ("Por que rodar `VACUUM` limita o time travel?",
         "Ele apaga os arquivos antigos que as versoes passadas usavam; sem eles, essas versoes nao podem ser lidas."),
        ("Numa SCD2, o que acontece com a linha atual quando um cliente muda de cidade?",
         "Ela e fechada (`valid_to` preenchido, `is_current = false`) e uma nova linha atual e inserida."),
    ),
    resumo("Delta = Parquet + `_delta_log` -> ACID, MERGE, time travel, schema enforcement.",
           "MERGE: origem sem chaves duplicadas; `whenMatched...` / `whenNotMatched...`.",
           "Time travel com `versionAsOf` / `VERSION AS OF`; `RESTORE` para voltar.",
           "`mergeSchema` para evoluir schema; `OPTIMIZE` + `ZORDER` para performance; `VACUUM` para espaco.",
           "SCD2 = fechar a versao atual + inserir a nova."),
]

# =====================================================================================  06
LESSONS["06_streaming"] = [
    (M, f"""# 06 - Structured Streaming

**Ao final deste notebook voce vai saber:**
- o modelo de "tabela infinita" e micro-batches;
- escrever uma query de streaming (fonte, transformacao, sink, trigger, checkpoint);
- escolher o output mode certo;
- agregar por janelas de tempo com watermark (e lidar com eventos atrasados);
- usar `foreachBatch` para fazer MERGE em Delta.

**Tempo estimado:** 90 min | **Pre-requisitos:** modulos 02, 03 e 05.

## A ideia central: uma tabela infinita
Um stream e tratado como uma **tabela que nao para de crescer**. Voce escreve uma query **igual a de batch**
e o Spark a executa de forma **incremental**, processando so os dados novos a cada **micro-batch**:
```
tempo -->        batch 1        batch 2        batch 3
entrada nova:    [a, b]         [c]            [d, e]         <- linhas "anexadas" a tabela infinita
estado:          {{a, b}}         {{a, b, c}}      {{a..e}}         <- o Spark guarda so o necessario
resultado:       count = 2      count = 3      count = 5
```

{leia(("Spark: Structured Streaming Guide", f"{SPARK}/streaming/index.html"),
      ("Databricks: conceitos de Structured Streaming", f"{DBX}/structured-streaming/concepts"))}"""),
    (M, f"""## Batch x streaming no codigo
| batch | streaming |
|---|---|
| `spark.read...` | `spark.readStream...` (em arquivos, o **schema e obrigatorio**) |
| `df.write...` | `df.writeStream...` |
| `.save(caminho)` / `.saveAsTable(...)` | `.start(caminho)` / `.toTable(...)` - devolve uma `StreamingQuery` |
| - | `.option("checkpointLocation", ...)` - obrigatorio para sinks duraveis |
| - | `.trigger(...)` e `.outputMode(...)` |

**Pecas de uma query de streaming:**
- **Fontes:** arquivos (CSV/JSON/Parquet), Kafka, Delta, `rate` (gera numeros, para testes).
- **Sinks:** arquivos / Delta, Kafka, `memory` e `console` (so para debug), `foreachBatch` (qualquer coisa).
- **Checkpoint:** pasta onde o Spark guarda **quais dados ja processou** (offsets) e o **estado** das agregacoes.
  Reiniciar com o mesmo checkpoint continua de onde parou, sem perder nem duplicar dados (*exactly-once* com sinks idempotentes como Delta).

**Output modes:**

| modo | o que e escrito a cada batch | quando usar |
|---|---|---|
| `append` | so linhas **novas e definitivas** | sem agregacao, ou agregacao com watermark |
| `update` | so linhas que **mudaram** | agregacoes que atualizam um sink que aceita upsert |
| `complete` | a **tabela de resultado inteira** | agregacoes pequenas (dashboards, debug) |

**Triggers:**

| trigger | comportamento |
|---|---|
| padrao (nenhum) | novo micro-batch assim que o anterior termina |
| `processingTime="10 seconds"` | um micro-batch a cada 10 s |
| `availableNow=True` | processa **tudo que esta disponivel** (em varios batches) e **para** - otimo para jobs agendados |

{leia(("Databricks: output modes", f"{DBX}/structured-streaming/output-mode"),
      ("Databricks: triggers", f"{DBX}/structured-streaming/triggers"),
      ("Spark: APIs de streaming", f"{SPARK}/streaming/apis-on-dataframes-and-datasets.html"))}

Aqui usamos `data/stream_in/`: 10 arquivos de eventos, cada um com 10 minutos de dados e alguns eventos
**atrasados** (~25 min). O helper `read_events_stream(spark)` le essa pasta como stream, **1 arquivo por micro-batch**."""),
    (C, """@setup
from sparklab.streaming import read_events_stream, reset, start_live_feed, LIVE_IN
from delta.tables import DeltaTable
import time"""),

    (M, """## "Hello world": fonte `rate` + sink `memory`
A fonte `rate` gera linhas `(timestamp, value)` continuamente. O sink `memory` guarda o resultado numa tabela em
memoria (`queryName`) que podemos consultar com `spark.table(...)` - util para aprender e depurar, nunca em producao.

`q` e uma **StreamingQuery**: ela roda em segundo plano ate voce chamar `q.stop()`."""),
    (C, """q = (spark.readStream.format("rate").option("rowsPerSecond", 5).load()
     .withColumn("par", F.col("value") % 2 == 0)
     .groupBy("par").count()
     .writeStream.format("memory").queryName("rate_demo").outputMode("complete").start())
time.sleep(8)
spark.table("rate_demo").show()
print(q.lastProgress)   # metricas do ultimo micro-batch: linhas/s, duracao, offsets...
q.stop()"""),
    (M, """### Gerenciando queries
| comando | para que |
|---|---|
| `q.status` / `q.lastProgress` | o que a query esta fazendo agora / metricas do ultimo batch |
| `q.awaitTermination()` | bloqueia ate a query terminar (use com `availableNow`) |
| `q.stop()` | para a query |
| `spark.streams.active` | lista todas as queries ativas |

> **Sempre pare as queries** que nao usa mais - elas continuam consumindo CPU em segundo plano."""),

    (M, "## Dados chegando ao vivo\n`start_live_feed()` copia um arquivo a cada 5 s para `data/stream_live`, simulando dados chegando. Acompanhe na aba **Structured Streaming** da Spark UI."),
    (C, """start_live_feed(interval_s=5)
q = (read_events_stream(spark, LIVE_IN)
     .groupBy("event_type").count()
     .writeStream.format("memory").queryName("live").outputMode("complete").start())"""),
    (C, "spark.table('live').show()  # rode varias vezes: os numeros crescem a cada arquivo novo"),
    (C, "q.stop()\nprint('queries ativas:', spark.streams.active)"),
    *ex("m06.ex1", "Contagem por tipo",
        "Leia `read_events_stream(spark)`, conte eventos por `event_type` e escreva no sink **memory** com "
        "`queryName('m06_counts')`, modo **complete**, trigger **availableNow**. Espere terminar e responda com "
        "`spark.table('m06_counts')`.",
        "# TODO\nresposta = spark.table('m06_counts')",
        steps=["`read_events_stream(spark).groupBy('event_type').count()`.",
               "`.writeStream.format('memory').queryName('m06_counts').outputMode('complete')`.",
               "`.trigger(availableNow=True).start()` - guarde em `q`.",
               "`q.awaitTermination()` espera processar todos os arquivos."]),

    (M, f"""## Janelas de tempo e watermark
`F.window("event_ts", "10 minutes")` agrupa por janelas do **tempo do evento** (quando aconteceu), nao do
tempo de chegada. Janelas **tumbling** (fixas, sem sobreposicao): `window(col, "10 minutes")`; **sliding**
(com sobreposicao): `window(col, "10 minutes", "5 minutes")`.

**O problema:** eventos podem chegar atrasados. Sem limite, o Spark teria de guardar o estado de **todas** as
janelas para sempre, esperando por atrasados.

**O watermark** e esse limite: `withWatermark("event_ts", "15 minutes")` diz
*"aceito eventos ate 15 minutos mais antigos que o maior `event_ts` que ja vi"*.
```
maior event_ts visto: 10:40   ->   watermark = 10:40 - 15 min = 10:25

janela [10:00, 10:10)  termina antes de 10:25  -> FECHADA: emitida (em append) e estado liberado
janela [10:20, 10:30)  termina depois de 10:25 -> ABERTA: ainda aceita atrasados
evento de 10:05 chegando agora                  -> mais velho que o watermark: DESCARTADO
```
Consequencias em **append** mode:
- cada janela e emitida **uma unica vez**, quando o watermark passa do fim dela (resultado definitivo);
- as **ultimas** janelas ficam abertas ate chegarem dados mais novos - por isso nao aparecem no fim de um `availableNow`;
- eventos mais atrasados que o watermark sao **descartados**.

Nossos dados tem eventos 25 min atrasados; com watermark de 15 min, parte deles sera descartada.

{leia(("Databricks: watermarks", f"{DBX}/structured-streaming/watermarks"),
      ("Spark: janelas em event time", f"{SPARK}/streaming/apis-on-dataframes-and-datasets.html"))}"""),
    *ex("m06.ex2", "Janelas com watermark",
        "Conte eventos por janela de **10 minutos** e `event_type`, com **watermark de 15 minutos**, "
        "em modo **append**, escrevendo em **Delta** no caminho `out` com checkpoint em `ckpt`. "
        "Colunas: `window_start`, `event_type`, `count`. Use trigger `availableNow`.",
        "ckpt, out = reset('m06_windows')  # apaga execucoes anteriores\n# TODO\nresposta = out",
        steps=["`read_events_stream(spark).withWatermark('event_ts', '15 minutes')` - o watermark vem **antes** do groupBy.",
               "`.groupBy(F.window('event_ts', '10 minutes'), 'event_type').count()`.",
               "A coluna `window` e um struct com `start` e `end`: "
               "`.select(F.col('window.start').alias('window_start'), 'event_type', 'count')`.",
               "`.writeStream.format('delta').outputMode('append').option('checkpointLocation', ckpt)`.",
               "`.trigger(availableNow=True).start(out)` e `q.awaitTermination()`."]),
    (C, """# quantas janelas foram emitidas? por que as ultimas nao sairam?
spark.read.format("delta").load(out).groupBy("window_start").sum("count").orderBy("window_start").show(100)"""),

    (M, f"""## foreachBatch
Recebe cada micro-batch como um **DataFrame batch comum** e o id do batch - dai da para usar **MERGE**, escrever
em varios lugares, chamar APIs... O padrao classico e o **upsert em Delta**:
```python
def upsert(batch_df, batch_id):
    (DeltaTable.forPath(spark, destino).alias("t")
        .merge(batch_df.alias("s"), "t.chave = s.chave")
        .whenMatchedUpdateAll().whenNotMatchedInsertAll().execute())

stream.writeStream.foreachBatch(upsert).option("checkpointLocation", ckpt).start()
```
Dois cuidados:
1. **Duplicatas no proprio batch:** um micro-batch pode ter varios eventos do mesmo cliente - deduplique antes do
   MERGE (senao ele falha, como visto no modulo 05).
2. **Eventos atrasados:** um evento antigo que chega depois nao pode sobrescrever um mais novo. Coloque uma
   **condicao** no update: `whenMatchedUpdateAll(condition="s.event_ts > t.event_ts")`.

> A funcao pode rodar de novo para o mesmo `batch_id` apos uma falha - por isso ela deve ser **idempotente**
> (MERGE e naturalmente idempotente).

{leia(("Databricks: foreachBatch", f"{DBX}/structured-streaming/foreach"),
      ("Databricks: Delta com streaming", f"{DBX}/structured-streaming/delta-lake"),
      ("Delta: streaming reads and writes", f"{DELTA}/delta-streaming.html"))}"""),
    *ex("m06.ex3", "Ultimo evento por cliente",
        "Com `foreachBatch`, mantenha em Delta (`out`) o **ultimo evento de cada cliente** (maior `event_ts`, "
        "desempate por `event_id`). Colunas: `customer_id`, `event_id`, `event_type`, `event_ts`. "
        "Crie a tabela vazia antes e use trigger `availableNow`.",
        "ckpt, out = reset('m06_last_event')\n# TODO\nresposta = out",
        steps=["Tabela vazia: `spark.createDataFrame([], 'customer_id INT, event_id INT, event_type STRING, event_ts TIMESTAMP')"
               ".write.format('delta').save(out)`.",
               "Na funcao `upsert(batch, batch_id)`: deduplique com `row_number()` sobre "
               "`Window.partitionBy('customer_id').orderBy(F.desc('event_ts'), F.desc('event_id'))` e fique com `rn = 1` "
               "(selecione as 4 colunas).",
               "MERGE em `out` por `customer_id` com `whenMatchedUpdateAll(condition=\"s.event_ts > t.event_ts OR "
               "(s.event_ts = t.event_ts AND s.event_id > t.event_id)\")` e `whenNotMatchedInsertAll()`.",
               "`read_events_stream(spark).writeStream.foreachBatch(upsert).option('checkpointLocation', ckpt)"
               ".trigger(availableNow=True).start()` e `awaitTermination()`."]),

    (M, f"""## Para ir alem
**Kafka** e a fonte mais comum em producao:
```python
(spark.readStream.format("kafka")
    .option("kafka.bootstrap.servers", "localhost:9092")
    .option("subscribe", "events").load()
    .select(F.from_json(F.col("value").cast("string"), schema).alias("e")).select("e.*"))
```
Precisa do pacote `org.apache.spark:spark-sql-kafka-0-10_2.13:<versao do spark>` em `spark.jars.packages`.

**No Databricks**, para arquivos chegando num bucket, usa-se o **Auto Loader** (`format("cloudFiles")`), que
descobre arquivos novos de forma escalavel e infere/evolui o schema - o equivalente "profissional" do nosso
`read_events_stream`.

{leia(("Spark: integracao com Kafka", f"{SPARK}/structured-streaming-kafka-integration.html"),
      ("Databricks: Auto Loader", f"{DBX}/ingestion/cloud-object-storage/auto-loader/"))}"""),
    quiz(
        ("Para que serve o checkpoint?",
         "Guarda os offsets ja processados e o estado das agregacoes; permite reiniciar sem perder nem duplicar dados."),
        ("Por que `complete` mode nao e uma boa ideia para uma agregacao com milhoes de chaves?",
         "Porque a tabela de resultado inteira e reescrita a cada micro-batch."),
        ("Com watermark de 15 min e maior `event_ts` visto = 12:00, um evento de 11:40 e aceito?",
         "Nao: o watermark e 11:45 e o evento e mais antigo que isso, entao e descartado."),
        ("Por que as ultimas janelas nao aparecem no resultado em append mode?",
         "Elas ainda estao abertas: o watermark nao passou do fim delas, entao o Spark ainda espera eventos atrasados."),
        ("Por que deduplicar dentro do `foreachBatch` antes do MERGE?",
         "Um micro-batch pode ter varias linhas da mesma chave, e o MERGE falha quando varias linhas da origem casam com a mesma linha do alvo."),
    ),
    resumo("Stream = tabela infinita processada em micro-batches com a mesma API de batch.",
           "Sempre use checkpoint; `availableNow` processa o disponivel e para.",
           "append / update / complete dependem do tipo de query e do sink.",
           "Janelas usam o tempo do evento; o watermark limita o estado e define quando uma janela fecha.",
           "`foreachBatch` + MERGE = upsert; deduplique o batch e proteja contra eventos atrasados."),
]

# =====================================================================================  07
LESSONS["07_projeto_final"] = [
    (M, f"""# 07 - Projeto Final: arquitetura Medallion

Hora de juntar tudo num pipeline de verdade sobre o e-commerce, em **tres camadas Delta**:
```
 data/raw (JSON, CSV, Parquet)
        |
        v
 +--------------+      +-------------------------+      +-----------------------------+
 |    BRONZE    | ---> |         SILVER          | ---> |            GOLD             |
 | dado bruto   |      | limpo, tipado, unido    |      | agregado para o negocio     |
 | + auditoria  |      | 1 linha por item        |      | receita mensal por categoria|
 +--------------+      +-------------------------+      +-----------------------------+
```

| camada | o que tem | regras |
|---|---|---|
| **Bronze** | o dado **como chegou** | append-only, sem transformar; + colunas de auditoria (quando e de onde veio) |
| **Silver** | dado **limpo e conformado** | tipos corretos, deduplicado, joins de enriquecimento, uma linha por entidade/evento |
| **Gold** | dado **pronto para consumo** | agregacoes e metricas de negocio para BI/ML |

Por que em camadas? Se uma regra de negocio mudar, voce recalcula silver/gold a partir do bronze sem voltar
na fonte; e cada camada tem um publico (engenharia, analistas, BI).

**Tempo estimado:** 60-90 min | **Pre-requisitos:** modulos 01 a 05.

{leia(("Databricks: arquitetura medallion", f"{DBX}/lakehouse/medallion"))}"""),
    (C, "@setup\nfrom delta.tables import DeltaTable"),

    (M, f"""## Bronze
Colunas de auditoria sao essenciais para depurar um pipeline ("de qual arquivo veio essa linha? quando foi carregada?").
- `F.current_timestamp()` da o horario da carga;
- a coluna oculta **`_metadata`** existe em toda leitura de arquivo e traz `file_path`, `file_name`,
  `file_size`, `file_modification_time`. Ela so aparece se voce pedir explicitamente:"""),
    (C, """read(spark, "orders").select("order_id", "_metadata.file_name", "_metadata.file_size").show(3, truncate=False)"""),
    (M, leia(("Databricks: coluna _metadata", f"{DBX}/ingestion/file-metadata-column"))),
    *ex("m07.ex1", "Bronze",
        "Ingerir `orders` em Delta (`bronze`) adicionando `_ingested_at` (timestamp da carga) e `_source_file` "
        "(arquivo de origem - dica: coluna oculta `_metadata`).",
        "bronze = str(LAKE / 'bronze_orders')\n# TODO\nresposta = bronze",
        steps=["`read(spark, 'orders')`.",
               "`.withColumn('_ingested_at', F.current_timestamp())`.",
               "`.withColumn('_source_file', F.col('_metadata.file_path'))`.",
               "`.write.format('delta').mode('overwrite').save(bronze)`."]),

    (M, """## Silver
A silver junta as tres fontes e deixa tudo com o tipo e o nome certos. Antes de escrever, sempre se pergunte:
**qual e a granularidade?** Aqui: **uma linha por item de pedido** (`order_id` + `item_seq`).

> Dica: ao juntar, confira as contagens. Se o numero de linhas mudar de forma inesperada depois de um join,
> ha chave duplicada ou faltando (modulo 03)."""),
    *ex("m07.ex2", "Silver",
        "Criar `silver` com **uma linha por item de pedido**: bronze + order_items + products. Colunas: "
        "`order_id`, `item_seq`, `order_date`, `customer_id`, `category`, `status`, `channel`, `quantity`, "
        "`unit_price`, `line_total` (quantity * unit_price, 2 casas).",
        "silver = str(LAKE / 'silver_order_items')\n# TODO\nresposta = silver",
        steps=["Leia o bronze: `spark.read.format('delta').load(bronze)`.",
               "`.join(read(spark, 'order_items'), 'order_id')` - agora ha uma linha por item.",
               "`.join(read(spark, 'products').select('product_id', 'category'), 'product_id')` - so a coluna necessaria.",
               "`order_date = F.to_date('order_ts')`; `line_total = F.round(F.col('quantity') * F.col('unit_price'), 2)`.",
               "`select` as 10 colunas na ordem pedida e grave em Delta (`mode('overwrite')`, `overwriteSchema`).",
               "Confira: o numero de linhas deve ser igual ao de `order_items`."]),

    (M, "## Gold\nA gold responde a uma pergunta de negocio: **quanto cada categoria faturou por mes** (so pedidos entregues)."),
    *ex("m07.ex3", "Gold",
        "A partir do silver: receita mensal por categoria dos pedidos `delivered`. Colunas: `month` (`yyyy-MM`), "
        "`category`, `revenue` (2 casas).",
        "resposta = None  # TODO",
        steps=["`spark.read.format('delta').load(silver)`.",
               "Filtre `status = 'delivered'`.",
               "`groupBy(F.date_format('order_date', 'yyyy-MM').alias('month'), 'category')`.",
               "`.agg(F.round(F.sum('line_total'), 2).alias('revenue'))`."]),

    (M, f"""## Desafios extras (sem correcao automatica)
1. **Bronze incremental:** use Structured Streaming + `availableNow` + checkpoint para ingerir so arquivos novos
   (um "Auto Loader caseiro" - modulo 06).
2. **Qualidade de dados no silver:** crie verificacoes (nulos em chaves, chaves duplicadas, `quantity <= 0`) que
   **falham** o pipeline com uma mensagem clara. No Databricks isso existe pronto como *expectations*.
3. **Gold de coorte:** receita por mes de cadastro do cliente x mes da compra.
4. **Otimize a gold** com `OPTIMIZE ... ZORDER BY (month)` e compare o `DESCRIBE DETAIL` antes/depois.
5. **Rode como script:** transforme o pipeline num `.py` e execute com `spark-submit`.

{leia(("Databricks: Auto Loader", f"{DBX}/ingestion/cloud-object-storage/auto-loader/"),
      ("Databricks: expectations", f"{DBX}/dlt/expectations"),
      ("Spark: spark-submit", f"{SPARK}/submitting-applications.html"))}"""),
    resumo("Bronze = bruto + auditoria; Silver = limpo e unido na granularidade certa; Gold = metricas de negocio.",
           "Confira contagens apos cada join; defina a granularidade antes de escrever.",
           "Tudo em Delta: da para reprocessar, auditar e voltar no tempo."),
]

# =====================================================================================  08
LESSONS["08_shuffle_lab"] = [
    (M, """# 08 - Laboratorio de shuffle: medir e evitar

**Ao final deste notebook voce vai saber:**
- o que e um shuffle, por que ele custa caro e onde ele aparece (`Exchange` no plano, *Shuffle Write* na Spark UI);
- **medir** quanto uma query shuffla, em bytes, em vez de adivinhar;
- os 4 jeitos de evitar ou encolher um shuffle - e reconhecer quando o Spark ja faz isso sozinho.

**Tempo estimado:** 90 min | **Pre-requisitos:** modulos 03 e 04.

O notebook e uma sequencia de **experimentos**: a mesma pergunta respondida de dois jeitos (**antes x depois**),
medidos e conferidos (os dois tem que dar o mesmo resultado). Em tres deles quem escreve o "depois" e voce.

| principio | experimentos |
|---|---|
| **A. Nao mova o lado grande** | 1 broadcast join, 2 bucketing |
| **B. Mova menos dados** | 3 agregar antes do join, 4 agregacao que combina no mapa, 5 `reduceByKey`, 6 distinct aproximado |
| **C. Faca um shuffle so** | 7 agregacao condicional, 8 reaproveitar o particionamento |
| **D. Nao peca um shuffle a toa** | 9 id sem janela global, 10 `sortWithinPartitions`, 11 `coalesce` |

> **So quer ver os numeros?** No terminal, na pasta do projeto: `python -m sparklab.shuffle` roda os 11 experimentos
> e imprime um resumo (`--plans` mostra os planos, `--only 1,8` escolhe experimentos)."""),
    (C, """@setup
from sparklab.shuffle.experiments import lab_session, tables, write_bucketed
from sparklab.shuffle.meter import measure, compare, count_exchanges

spark = lab_session()  # a mesma sessao, com o broadcast automatico desligado (veja abaixo)
t = tables(spark)      # na primeira vez gera a base em data/shuffle_lab (~1 min)
orders, customers, products = t.orders, t.customers, t.products
print(f"orders={orders.count():,}  customers={customers.count():,}  products={products.count():,}")"""),

    (M, """## A base
Um e-commerce gerado pelo proprio Spark (`sparklab/shuffle/data.py`): deterministico (sempre os mesmos dados) e
sem download.

| tabela | linhas | papel |
|---|---|---|
| `orders` | 5 milhoes | fato: 1 linha por pedido (`customer_id`, `product_id`, `order_ts`, `status`, `channel`, `amount`...) |
| `customers` | 200 mil | dimensao "grande" (`state`, `city`, `segment`...) |
| `products` | 5 mil | dimensao pequena (`category`, `brand`, `price`) |

Por padrao o Spark faz broadcast sozinho de tabelas com menos de 10 MB (`spark.sql.autoBroadcastJoinThreshold`) - e
`customers` cabe nisso aqui. **No laboratorio esse automatico esta desligado** (`lab_session()`), para simular o
mundo real em que a dimensao de clientes tem 100 milhoes de linhas, e para que **voce** decida quando usar broadcast.

Quer mais dados? `tables(spark, n_orders=20_000_000)` (ou `python -m sparklab.shuffle.data --orders 20000000`)."""),

    (M, f"""## O que e um shuffle (e por que doi)
Transformacoes **estreitas** (`select`, `filter`, `withColumn`, `union`, `coalesce`) trabalham em cada particao
sozinha. Transformacoes **largas** (`groupBy`, `join`, `distinct`, `orderBy`, window, `repartition`) precisam juntar
linhas com a mesma chave que estao espalhadas por varias particoes. Isso e o **shuffle**:

```
 stage 1 (map)                                    stage 2 (reduce)
 particao 0 --\\                              /--> task 0: linhas com hash(chave) % 8 == 0
 particao 1 ---+--> arquivos de shuffle -----+---> task 1: linhas com hash(chave) % 8 == 1
 particao 2 --/    (disco local, por destino) \\--> ...
```

O preco de cada linha que atravessa: **serializar**, **gravar em disco** (*shuffle write*), **ler pela rede** na task
do outro lado (*shuffle read*) e desserializar. E o shuffle e uma **barreira**: o stage 2 so comeca quando o stage 1
inteiro termina. E nele que aparecem os problemas classicos: spill, skew, tasks lentas, falta de memoria.

No plano fisico, **shuffle = `Exchange`**:

| no plano | o que e |
|---|---|
| `Exchange hashpartitioning(k, 8)` | shuffle por hash de `k` em 8 particoes (groupBy, join, window, `repartition(k)`) |
| `Exchange rangepartitioning(k ...)` | shuffle por faixas de valores (`orderBy`) |
| `Exchange SinglePartition` | tudo para **uma** particao (window sem `partitionBy`) |
| `Exchange RoundRobinPartitioning(n)` | `repartition(n)` sem coluna |
| `BroadcastExchange` | **nao** e shuffle: o lado pequeno e copiado inteiro para cada executor |
| `ReusedExchange` | um shuffle ja feito na mesma query, reaproveitado |

{leia(("Spark: Shuffle operations", f"{SPARK}/rdd-programming-guide.html#shuffle-operations"),
      ("Databricks: diagnosticar com a Spark UI", f"{DBX}/optimizations/spark-ui-guide/"))}"""),

    (M, """## O mapa: o que causa shuffle
`count_exchanges(df)` conta os `Exchange` do plano **sem executar** a query. Antes de rodar, tente adivinhar cada linha:"""),
    (C, """por_cliente = Window.partitionBy("customer_id").orderBy("order_ts")
ops = {
    "select + filter + withColumn": orders.select("order_id", "amount").filter("amount > 100")
                                          .withColumn("x", F.col("amount") * 2),
    "union": orders.union(orders),
    "coalesce(4)": orders.coalesce(4),
    "groupBy": orders.groupBy("status").count(),
    "distinct": orders.select("customer_id").distinct(),
    "join (sort-merge)": orders.join(customers, "customer_id"),
    "join (broadcast)": orders.join(F.broadcast(products), "product_id"),
    "orderBy": orders.orderBy("order_ts"),
    "sortWithinPartitions": orders.sortWithinPartitions("order_ts"),
    "window com partitionBy": orders.withColumn("r", F.row_number().over(por_cliente)),
    "repartition(8)": orders.repartition(8),
    "join + groupBy pela MESMA chave": orders.join(customers, "customer_id").groupBy("customer_id").agg(F.sum("amount")),
    "join + groupBy por OUTRA chave": orders.join(customers, "customer_id").groupBy("state").agg(F.sum("amount")),
}
for nome, df in ops.items():
    print(f"{nome:<34} {count_exchanges(df)}")"""),
    (M, """Repare nas duas ultimas linhas: depois do join por `customer_id` os dados **ja estao** particionados por
`customer_id`, entao o `groupBy("customer_id")` nao precisa de outro shuffle. Por `state`, precisa. Essa ideia
(o Spark reaproveita o particionamento que ja existe) volta no experimento 8."""),

    (M, f"""## Como medir
O plano diz **quantos** shuffles ha; nao diz **quanto** cada um move. Para isso, `measure(df, "nome")`:

1. executa a query inteira com `df.write.format("noop")` - roda o plano todo, mas nao grava nada e nao traz linhas
   para o Python (um `count()` mediria outra coisa: o Spark poda as colunas que o count nao usa);
2. le as metricas da **API REST da Spark UI** (`/api/v1/applications/.../stages`): o *shuffle write* de cada stage
   e o plano final, depois do AQE.

`compare(antes, depois, keys=[...])` mede as duas versoes, mostra lado a lado e confere se o resultado e o mesmo.
Cada query aparece com o nome do experimento nas abas **Jobs** e **SQL / DataFrame** da UI: abra
http://localhost:4040 e confira os mesmos numeros la.

> Os **bytes** de shuffle sao deterministicos (mesma base, mesmo plano). Os **tempos** variam com a maquina e com o
> aquecimento da JVM - rode de novo se algo parecer estranho.

{leia(("Spark: REST API da UI", f"{SPARK}/monitoring.html#rest-api"), ("Spark: Web UI", f"{SPARK}/web-ui.html"))}"""),
    (C, """m = measure(orders.groupBy("status").agg(F.sum("amount")), "aquecimento")
print(m)
print(m.plan)"""),

    # ------------------------------------------------------------------ A
    (M, f"""## A. Nao mova o lado grande
### Experimento 1 - Broadcast join
**Pergunta:** receita por categoria (`orders` x `products`).

```
SORT-MERGE JOIN                                   BROADCAST HASH JOIN
 orders (5 mi) ---shuffle---\\                      products (5 mil) --copia inteira--> cada executor
                             >-- ordena e junta    orders: cada particao junta no lugar, SEM shuffle
 products -------shuffle----/
```
Com o broadcast automatico desligado, o Spark faz sort-merge: shuffla os **dois** lados. Com `F.broadcast(products)`
o lado grande nao se mexe. Sobra so o shuffle do `groupBy("category")`, minusculo porque ja vai pre-agregado.

{leia(("Spark: Join Strategy Hints", f"{SPARK}/sql-ref-syntax-qry-select-hints.html"))}"""),
    (C, """def receita_por_categoria(prods):
    return (orders.join(prods, "product_id")
            .groupBy("category").agg(F.round(F.sum("amount"), 2).alias("receita")))

antes = receita_por_categoria(products)
depois = receita_por_categoria(F.broadcast(products))
compare(antes, depois, keys=["category"], label="1. broadcast", show_plans=True);"""),
    (M, """**Quando usar:** o lado pequeno cabe com folga na memoria de cada executor (e do driver, que monta o broadcast):
dimensoes de milhares a alguns milhoes de linhas, depois de filtrar e selecionar so as colunas usadas.
**Cuidado:** broadcast de algo grande derruba o job (OOM) - por isso o Spark so faz sozinho abaixo de 10 MB."""),

    (M, f"""### Experimento 2 - Bucketing: pagar o shuffle uma vez, na escrita
**Pergunta:** pedidos enriquecidos com estado e segmento do cliente (`orders` x `customers`, as duas "grandes").

Broadcast nao serve quando os dois lados sao grandes. Mas se a mesma juncao roda **todo dia**, da para pagar o shuffle
**uma vez**: gravar as duas tabelas com `bucketBy(8, "customer_id")`. Os arquivos ficam divididos pelo mesmo hash que
o join usaria, e o Spark le o bucket *i* de cada lado na mesma task - sem `Exchange`.

O `repartition(8, "customer_id")` antes do `bucketBy` (dentro de `write_bucketed`) faz cada bucket virar **um**
arquivo; sem ele, cada task gravaria um arquivo por bucket.

{leia(("PySpark: DataFrameWriter.bucketBy", f"{PYAPI}/reference/pyspark.sql/api/pyspark.sql.DataFrameWriter.bucketBy.html"),
      ("Spark: CREATE TABLE ... CLUSTERED BY", f"{SPARK}/sql-ref-syntax-ddl-create-table-datasource.html"))}"""),
    (C, """# preparo, uma vez: grava as duas tabelas com 8 buckets por customer_id (este E o shuffle que voce paga)
print(measure(lambda: write_bucketed(spark, orders, "orders"), "bucketing - gravar orders"))
print(measure(lambda: write_bucketed(spark, customers, "customers"), "bucketing - gravar customers"))
spark.sql("DESCRIBE EXTENDED lab_orders_bucketed").filter("col_name in ('Num Buckets', 'Bucket Columns')").show()"""),
    (C, """cols = ["order_id", "customer_id", "order_ts", "amount", "state", "segment"]
antes = orders.join(customers, "customer_id").select(cols)
depois = spark.table("lab_orders_bucketed").join(spark.table("lab_customers_bucketed"), "customer_id").select(cols)
compare(antes, depois, keys=["order_id"], label="2. bucketing", show_plans=True);"""),
    (M, """Os `Exchange` sumiram; os `Sort` continuam (por padrao o Spark nao confia na ordem dos arquivos de um bucket).

**Na vida real:** bucketing vale para tabelas grandes juntadas sempre pela mesma chave, com o **mesmo numero de
buckets** dos dois lados. Delta Lake nao tem bucketing: no lakehouse, organizar os arquivos (*liquid clustering*,
Z-order) serve para **ler menos**; no Iceberg existe o *storage-partitioned join*, a mesma ideia do bucketing."""),

    # ------------------------------------------------------------------ B
    (M, """## B. Mova menos dados
Se o shuffle e inevitavel, o objetivo passa a ser **diminuir o que atravessa**: menos linhas, menos colunas,
valores ja combinados.

### Experimento 3 - Agregar antes do join (exercicio)
**Pergunta:** receita por estado do cliente. A versao ingenua junta os 5 milhoes de pedidos com os clientes e so
depois agrega - os 5 milhoes atravessam o shuffle do join:"""),
    (C, """ingenua = (orders.join(customers, "customer_id")
           .groupBy("state").agg(F.round(F.sum("amount"), 2).alias("receita")))
print(measure(ingenua, "3. agregar antes do join - ingenua"))"""),
    *ex("m08.ex1", "Agregar antes do join",
        "Calcule a mesma `receita` (soma de `amount`, 2 casas) por `state` shufflando **no maximo a metade** dos "
        "bytes da versao ingenua. Colunas: `state`, `receita`.",
        "resposta = None  # TODO",
        steps=["Cada cliente tem ~25 pedidos. Somando por cliente **antes** do join, o lado de orders encolhe de "
               "5 milhoes para 200 mil linhas.",
               "`por_cliente = orders.groupBy('customer_id').agg(F.sum('amount').alias('receita'))`.",
               "Junte `por_cliente` com `customers` e agregue por `state`: "
               "`.groupBy('state').agg(F.round(F.sum('receita'), 2).alias('receita'))`.",
               "Rode o `compare` da proxima celula para ver a diferenca."]),
    (C, """compare(ingenua, resposta, keys=["state"], label="3. agregar antes do join", show_plans=True);"""),
    (M, """Repare no plano: o `groupBy("customer_id")` ja deixa os dados particionados por `customer_id`, entao o join **nao**
shuffla esse lado de novo. E por que o shuffle nao tem exatamente 200 mil linhas? Cada particao manda **no maximo
uma linha por cliente** (agregacao parcial); a soma final de cada cliente acontece do outro lado. E o assunto do
proximo experimento."""),

    (M, f"""### Experimento 4 - Agregacao que combina no mapa
**Pergunta:** receita por produto.

Todo `groupBy` vira **duas** agregacoes no plano: `HashAggregate (partial)` -> `Exchange` -> `HashAggregate (final)`.
Funcoes que **combinam** valores parciais (`sum`, `count`, `min`, `max`, `avg`) reduzem cada particao a uma linha por
chave **antes** do shuffle. `collect_list`, `collect_set` (e UDAFs que guardam tudo) nao reduzem nada: todos os valores
precisam ir para o outro lado.

{leia(("Spark: GROUP BY", f"{SPARK}/sql-ref-syntax-qry-select-groupby.html"))}"""),
    (C, """antes = orders.groupBy("product_id").agg(
    F.round(F.aggregate(F.collect_list("amount"), F.lit(0.0), lambda acc, x: acc + x), 2).alias("receita"))
depois = orders.groupBy("product_id").agg(F.round(F.sum("amount"), 2).alias("receita"))
compare(antes, depois, keys=["product_id"], label="4. combina no mapa");"""),

    (M, """### Experimento 5 - RDD: `reduceByKey` x `groupByKey`
O classico de entrevista e o mesmo mecanismo do experimento 4, na API de RDD: `groupByKey` manda cada par
`(chave, valor)` para o shuffle; `reduceByKey` soma dentro de cada particao primeiro (*map-side combine*).
RDD em Python processa linha a linha (lento), entao usamos so o primeiro milhao de pedidos."""),
    (C, """import operator
pares = orders.filter("order_id <= 1000000").select("product_id", "amount").rdd.map(tuple)

a = measure(lambda: pares.groupByKey().mapValues(sum).collectAsMap(), "5. groupByKey")
b = measure(lambda: pares.reduceByKey(operator.add).collectAsMap(), "5. reduceByKey")
print(a)
print(b)
print("mesmo resultado:", all(abs(a.result[k] - b.result[k]) < 0.01 for k in a.result))"""),
    (M, """> No DataFrame voce raramente precisa pensar nisso: `groupBy().agg(F.sum(...))` ja faz o *combine*. Em RDD, prefira
> `reduceByKey` / `aggregateByKey` a `groupByKey`."""),

    (M, f"""### Experimento 6 - `count distinct` exato x aproximado
**Pergunta:** quantos clientes distintos compraram cada produto?

O distinct exato precisa de **2 shuffles**: primeiro por `(product_id, customer_id)` para deduplicar os pares, depois
por `product_id` para contar. O `approx_count_distinct` (HyperLogLog++) resume cada grupo num *sketch* de poucas
centenas de bytes antes do shuffle: 1 shuffle so, pequeno, em troca de um erro controlado (`rsd`, padrao 5%).

{leia(("PySpark: approx_count_distinct",
       f"{PYAPI}/reference/pyspark.sql/api/pyspark.sql.functions.approx_count_distinct.html"))}"""),
    (C, """exato = orders.groupBy("product_id").agg(F.count_distinct("customer_id").alias("clientes"))
aprox = orders.groupBy("product_id").agg(F.approx_count_distinct("customer_id").alias("clientes"))
compare(exato, aprox, label="6. distinct aproximado")

erro = (exato.withColumnRenamed("clientes", "exato")
        .join(aprox.withColumnRenamed("clientes", "aprox"), "product_id")
        .select((F.abs(F.col("aprox") - F.col("exato")) / F.col("exato")).alias("erro")))
erro.agg(F.round(100 * F.avg("erro"), 1).alias("erro_medio_%"), F.round(100 * F.max("erro"), 1).alias("erro_max_%")).show()"""),
    (M, """**Quando usar:** dashboards, monitoramento, exploracao - onde alguns % de erro nao mudam a decisao. Para
faturamento, nao. Pergunta comum de entrevista: "como contar usuarios unicos por dia em 1 bilhao de eventos?"
(resposta: HyperLogLog, que ainda permite somar os sketches de varios dias)."""),

    # ------------------------------------------------------------------ C
    (M, """## C. Faca um shuffle so
### Experimento 7 - Uma passada so: agregacao condicional (exercicio)
**Pergunta:** para cada cliente: ultima compra, receita (sem os cancelados), quantos pedidos cancelados e quantos
pedidos no app. A versao abaixo e o jeito "um DataFrame por metrica": 4 leituras de `orders`, 4 shuffles, 3 joins."""),
    (C, """receita = (orders.filter(F.col("status") != "canceled").groupBy("customer_id")
           .agg(F.round(F.sum("amount"), 2).alias("receita")))
cancelados = orders.filter(F.col("status") == "canceled").groupBy("customer_id").agg(F.count("*").alias("cancelados"))
app = orders.filter(F.col("channel") == "app").groupBy("customer_id").agg(F.count("*").alias("pedidos_app"))
ultima = orders.groupBy("customer_id").agg(F.max("order_ts").alias("ultima_compra"))

separadas = (ultima.join(receita, "customer_id", "left")
             .join(cancelados, "customer_id", "left")
             .join(app, "customer_id", "left")
             .fillna(0, subset=["cancelados", "pedidos_app"]))
print(count_exchanges(separadas))"""),
    *ex("m08.ex2", "Metricas numa passada so",
        "Calcule as mesmas 4 metricas por `customer_id` com **um unico `Exchange`** no plano. Colunas: "
        "`customer_id`, `ultima_compra`, `receita` (2 casas), `cancelados`, `pedidos_app`.",
        "resposta = None  # TODO",
        steps=["Um so `orders.groupBy('customer_id').agg(...)` com as 4 metricas dentro.",
               "Receita sem cancelados: `F.sum(F.when(F.col('status') != 'canceled', F.col('amount')))` - o `when` "
               "sem `otherwise` vira nulo, e `sum` ignora nulos.",
               "Contagens condicionais: `F.count_if(F.col('status') == 'canceled')`.",
               "Confira com `count_exchanges(resposta)` e depois rode o `compare` da proxima celula."]),
    (C, """compare(separadas, resposta, keys=["customer_id"], label="7. uma passada so");"""),
    (M, """Os joins da versao separada nem custaram shuffle extra (cada agregacao ja sai particionada por `customer_id`), mas
foram 4 leituras, 4 shuffles e 3 sort-merge joins com `Sort`. Esse padrao (`sum(when(...))`, `count_if`, o
"pivot manual") e um dos mais pedidos em entrevistas de SQL."""),

    (M, """### Experimento 8 - Reaproveitar o particionamento (exercicio)
Cada operador largo **exige** uma distribuicao dos dados; o Spark so insere um `Exchange` quando a distribuicao atual
**nao** satisfaz a exigencia (regra *EnsureRequirements*):

| operador | exige | e satisfeito por |
|---|---|---|
| `groupBy(a, b)` / window `partitionBy(a, b)` | linhas com o mesmo (a, b) juntas | hash(a, b), **hash(a)** ou hash(b) |
| sort-merge join por `a` | os dois lados com hash(a) e o mesmo numero de particoes | so hash(a) |

Ou seja: particionar por **menos** colunas satisfaz um agrupamento por **mais** colunas (todas as linhas de um
cliente, de qualquer canal, estao na mesma particao). O contrario nao.

**Pergunta:** numerar as compras de cada cliente **por canal** e juntar os dados do cliente. A janela exige
(customer_id, channel), o join exige customer_id - e o Spark shuffla `orders` **duas vezes**:"""),
    (C, """w = Window.partitionBy("customer_id", "channel").orderBy("order_ts", "order_id")
lenta = orders.withColumn("n_no_canal", F.row_number().over(w)).join(customers, "customer_id")
print(count_exchanges(lenta))
lenta.explain()"""),
    *ex("m08.ex3", "Um shuffle so para janela e join",
        "Reescreva `lenta` para o plano ter **no maximo 2 `Exchange`** (orders shufflado uma vez so), sem mudar o "
        "resultado.",
        "resposta = None  # TODO",
        steps=["Qual particionamento satisfaz as duas exigencias, (customer_id, channel) e customer_id? "
               "Releia a tabela acima.",
               "Particione orders **antes** da janela: `orders.repartition('customer_id')`.",
               "Depois aplique a mesma janela `w` e o mesmo join.",
               "Confira com `count_exchanges(resposta)`."]),
    (C, """compare(lenta, resposta, keys=["order_id"], label="8. reaproveitar o particionamento");"""),
    (M, """Esse e o unico caso deste notebook em que **acrescentar** um `repartition` diminui o shuffle: ele substitui os dois
shuffles que o Spark faria por um so. Fora desse caso, `repartition` "por precaucao" so acrescenta shuffle - confira
sempre no plano."""),

    # ------------------------------------------------------------------ D
    (M, f"""## D. Nao peca um shuffle a toa
### Experimento 9 - ID sequencial sem janela global
**Pergunta:** dar um id unico para cada pedido.

`row_number()` sobre uma janela **sem `partitionBy`** manda todas as linhas para **uma** particao
(`Exchange SinglePartition`) e ordena tudo numa task so - o Spark ate avisa no log:
*No Partition Defined for Window operation!*

`monotonically_increasing_id()` e unico **sem shuffle** (o id da particao vai nos bits altos), mas tem buracos.
Precisa de 1..N sem buracos? `rdd.zipWithIndex()` tambem nao shuffla (roda um job a mais para contar as particoes).

{leia(("PySpark: monotonically_increasing_id",
       f"{PYAPI}/reference/pyspark.sql/api/pyspark.sql.functions.monotonically_increasing_id.html"))}"""),
    (C, """antes = orders.withColumn("seq", F.row_number().over(Window.orderBy("order_ts", "order_id")))
depois = orders.withColumn("seq", F.monotonically_increasing_id())
compare(antes, depois, label="9. id sem janela global")
depois.select("order_id", "seq").show(3)"""),
    (M, """> **O Spark 4 ja salva um caso parecido:** "top 10 pedidos" com `row_number()` sobre janela global e
> `filter(rn <= 10)` vira `TakeOrderedAndProject` (cada particao manda so o seu top 10). Confira com
> `orders.withColumn("rn", F.row_number().over(Window.orderBy(F.desc("amount")))).filter("rn <= 10").explain()`."""),

    (M, """### Experimento 10 - Ordenar so dentro da particao
**Pergunta:** gravar os pedidos ordenados por data (arquivos ordenados comprimem melhor e deixam o leitor pular
arquivos pelo min/max de cada um).

`orderBy` e uma ordenacao **global**: amostra os dados (um job a mais), faz um shuffle por faixas
(`rangepartitioning`) e ordena. Para gravar arquivos ordenados basta **cada arquivo** estar ordenado:
`sortWithinPartitions` ordena cada particao no lugar."""),
    (C, """antes = orders.orderBy("order_ts")
depois = orders.sortWithinPartitions("order_ts")
compare(antes, depois, keys=["order_id"], label="10. sortWithinPartitions");"""),

    (M, """### Experimento 11 - Menos arquivos: `coalesce` x `repartition`
**Pergunta:** juntar a saida em 2 arquivos.

`repartition(n)` redistribui tudo (round-robin) com shuffle. `coalesce(n)` so junta particoes vizinhas, sem shuffle.
**Cuidado:** o `coalesce` vale para o stage inteiro - se ha muito trabalho antes dele (joins, UDFs), esse trabalho
todo roda em `n` tasks. Nesse caso `repartition(n)` pode sair mais rapido mesmo pagando o shuffle."""),
    (C, """antes = orders.repartition(2)
depois = orders.coalesce(2)
compare(antes, depois, keys=["order_id"], label="11. coalesce");"""),

    (M, f"""## O que o Spark ja faz sozinho
Antes de "otimizar", confira no plano - muita coisa ja vem pronta:

- **Filtros e colunas descem antes do shuffle** (*predicate pushdown*, *column pruning*): `join` seguido de `filter`
  gera o mesmo plano que `filter` seguido de `join`, e so as colunas usadas atravessam o shuffle.
- **Reuso de particionamento:** join + `groupBy` pela mesma chave, ou window + join pela mesma chave: sem `Exchange` extra.
- **`ReusedExchange`:** a mesma subconsulta usada duas vezes na query e shufflada uma vez so.
- **AQE** (ligado por padrao): junta particoes pequenas depois do shuffle, troca sort-merge por broadcast quando um lado
  fica pequeno em tempo de execucao e divide particoes com skew em joins (modulo 04).

{leia(("Spark: Adaptive Query Execution", f"{SPARK}/sql-performance-tuning.html#adaptive-query-execution"),
      ("Databricks: AQE", f"{DBX}/optimizations/aqe"))}"""),
    (C, """filtrada = orders.join(customers, "customer_id").filter("state = 'SP' and amount > 100").select("order_id", "amount")
filtrada.explain()  # Filter e so as colunas usadas aparecem ABAIXO do Exchange de cada lado

total = orders.groupBy("customer_id").agg(F.sum("amount").alias("total"))
duas_vezes = total.join(total.withColumnRenamed("total", "total2"), "customer_id")
m = measure(duas_vezes, "ReusedExchange")
print(m.plan)       # o segundo lado e ReusedExchange: o groupBy e shufflado uma vez so"""),

    (M, """## Checklist: antes de aceitar um shuffle
1. **O lado pequeno cabe em broadcast?** (depois de filtrar e selecionar as colunas)
2. **Da para agregar ou filtrar antes** do join? Selecione so as colunas necessarias.
3. **A agregacao combina?** `sum/count/max` e sketches (`approx_count_distinct`, `percentile_approx`) sim;
   `collect_list` nao.
4. **Varias metricas sobre a mesma tabela?** Uma passada so, com `sum(when(...))` / `count_if`.
5. **Varios operadores pela mesma chave?** Particione uma vez pela chave **comum** (a de menos colunas).
6. **Precisa mesmo de ordem global, id contiguo ou repartition?** `sortWithinPartitions`,
   `monotonically_increasing_id`, `coalesce`.
7. **Junta sempre as mesmas tabelas grandes pela mesma chave?** Bucketing (ou o layout equivalente do seu formato).
8. **Meca:** `Exchange` no plano, *Shuffle Write* na aba Stages. Otimizacao sem medida e palpite."""),
    quiz(
        ("Que operador do plano fisico indica um shuffle? `BroadcastExchange` e shuffle?",
         "`Exchange` (hashpartitioning, rangepartitioning, SinglePartition, RoundRobinPartitioning). `BroadcastExchange` "
         "nao e shuffle: o lado pequeno e coletado e copiado inteiro para cada executor, e o lado grande nao se mexe."),
        ("Por que `groupBy().agg(sum)` shuffla muito menos que `groupBy().agg(collect_list)`?",
         "`sum` combina valores parciais: cada particao manda uma linha por chave (agregacao parcial antes do "
         "Exchange). `collect_list` precisa de todos os valores do outro lado, entao todas as linhas atravessam."),
        ("Uma query faz `groupBy('a', 'b')` e depois uma window `partitionBy('a')`. Quantos shuffles? E com um "
         "`repartition('a')` no comeco?",
         "Dois: hash(a, b) nao satisfaz o agrupamento so por a. Com `repartition('a')` antes, um so: hash(a) satisfaz "
         "(a, b) e (a). Custo: esse unico shuffle leva as linhas cheias, sem a agregacao parcial do groupBy."),
        ("Por que `row_number()` sobre `Window.orderBy('ts')`, sem `partitionBy`, e perigoso numa tabela grande?",
         "Todas as linhas vao para uma unica particao (`Exchange SinglePartition`) e sao ordenadas numa task so: sem "
         "paralelismo e com risco de falta de memoria. Para id unico: `monotonically_increasing_id` ou `zipWithIndex`."),
        ("Bucketing elimina o shuffle de um join. Qual o custo e quando compensa?",
         "O shuffle e pago na escrita (gravar as tabelas com `bucketBy`). Compensa quando as mesmas tabelas grandes "
         "sao juntadas ou agrupadas muitas vezes pela mesma chave, com o mesmo numero de buckets dos dois lados."),
    ),
    resumo("Shuffle = `Exchange` no plano = serializar, gravar em disco e ler pela rede; e uma barreira entre stages.",
           "Meca antes de otimizar: `measure()` / aba Stages (*Shuffle Write*) e `count_exchanges()` / `explain()`.",
           "A. Nao mova o lado grande (broadcast, bucketing). B. Mova menos (pre-agregar, agregacoes que combinam, "
           "sketches).",
           "C. Shuffle uma vez so (agregacao condicional, particionar pela chave comum). D. Nao peca shuffle a toa "
           "(janela global, `orderBy`, `repartition`).",
           "O Spark ja faz pushdown, pruning, reuso de particionamento, `ReusedExchange` e AQE: confira o plano antes."),
]
