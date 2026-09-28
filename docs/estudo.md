<!-- Arquivo gerado por `python -m studio.docs`. Edite o conteudo em studio/content e rode de novo. -->

# Guias de estudo

54 guias em português, 80 exemplos executáveis e 250 referências a autores e fontes primárias. No app, cada guia fica em **Estudo**, com botão *Rodar aqui* nos exemplos e ligação com os exercícios.


## SQL

### Anatomia de uma query

`sql.query-anatomy` · 10 min · 3 exemplos

A ordem em que o banco realmente executa o SQL, e as três armadilhas de NULL e JOIN que derrubam candidatos.

**Leve para a entrevista:**

- A ordem lógica é FROM, WHERE, GROUP BY, HAVING, window, SELECT, DISTINCT, ORDER BY.
- Filtro sobre agregado vai no HAVING; filtro sobre window vai numa CTE externa ou no QUALIFY.
- NOT IN com subconsulta que pode ter NULL é bug esperando para acontecer; use NOT EXISTS.
- Em LEFT JOIN, condição da tabela da direita vai no ON.
- COUNT(coluna) ignora NULL; diga isso em voz alta quando usar.

**Pratique:** `sql.customers-no-orders`, `sql.acceptance-rate`, `sql.second-salary`, `sql.cancel-rate-city`, `sql.mutual-friends`

**Referências:**

1. [Architecture of a Database System](https://dsf.berkeley.edu/papers/fntdb07-architecture.pdf) — Joseph Hellerstein, Michael Stonebraker, James Hamilton (2007). Seção 4 (Relational Query Processor): como o banco analisa, reescreve e otimiza a query
2. [PostgreSQL: expressões de subconsulta (IN, EXISTS, NOT IN)](https://www.postgresql.org/docs/current/functions-subquery.html) — PostgreSQL Global Development Group. Seção sobre NOT IN: por que um NULL na subconsulta anula o resultado
3. [Modern SQL (Markus Winand)](https://modern-sql.com/) — Markus Winand. Recursos modernos do SQL e em quais bancos cada um funciona
4. [Use The Index, Luke: lendo planos de execução](https://use-the-index-luke.com/sql/explain-plan) — Markus Winand. Como a ordem lógica vira um plano físico

### Window functions sem mistério

`sql.window-functions` · 14 min · 4 exemplos

Ranking, frames ROWS x RANGE, LAG/LEAD e top-N por grupo, o bloco mais cobrado de SQL em entrevista de DE.

**Leve para a entrevista:**

- Window function calcula por linha sem colapsar; GROUP BY colapsa.
- ROW_NUMBER para exatamente N, DENSE_RANK para valores distintos, RANK para ranking com saltos.
- Sempre desempate o ORDER BY da janela para o resultado ser determinístico.
- ROWS conta linhas; RANGE olha valores e inclui empates. O frame padrão com ORDER BY é RANGE até a linha atual.
- Filtre o resultado da janela fora dela (CTE) ou com QUALIFY.

**Pratique:** `sql.top3-products`, `sql.dau-rolling`, `sql.second-salary`, `sql.crossed-1000`, `sql.genre-top-title`, `sql.first-latest-order-channel`

**Referências:**

1. [PostgreSQL: tutorial de window functions](https://www.postgresql.org/docs/current/tutorial-window.html) — PostgreSQL Global Development Group. Tutorial 3.5 (Window Functions): o melhor ponto de partida
2. [PostgreSQL: funções de janela](https://www.postgresql.org/docs/current/functions-window.html) — PostgreSQL Global Development Group. Tabela de funções de janela e a nota sobre o frame padrão
3. [DuckDB: window functions](https://duckdb.org/docs/current/sql/functions/window_functions) — DuckDB Labs. Framing com ROWS, RANGE e GROUPS
4. [Modern SQL: QUALIFY](https://modern-sql.com/caniuse/qualify) — Markus Winand. Quais bancos têm QUALIFY e a alternativa portátil
5. [DataLemur](https://datalemur.com/) — Nick Singh. Prática: perguntas de window functions por empresa

### Grão e fan-out

`sql.fanout-and-grain` · 9 min · 3 exemplos

Por que números "inflam" depois de um JOIN, e o hábito de declarar o grão que resolve isso antes de acontecer.

**Leve para a entrevista:**

- Diga o grão de cada tabela antes de escrever o JOIN.
- Join de 1 para N multiplica o lado 1; medidas do lado 1 somadas depois do join ficam erradas.
- COUNT(DISTINCT) conserta contagens, não somas.
- Com dois filhos, agregue cada um no grão do pai antes de juntar.

**Pratique:** `sql.monthly-revenue`, `model.fanout-trap`, `sql.occupancy`, `sql.top-host-ratings`

**Referências:**

1. [Kimball: Grain](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/grain/) — Kimball Group. Declarar o grão antes de escolher fatos e dimensões
2. [The 10 Essential Rules of Dimensional Modeling](https://www.kimballgroup.com/2009/05/the-10-essential-rules-of-dimensional-modeling/) — Margy Ross (Kimball Group, 2009). Regra 4: todos os fatos de uma tabela no mesmo grão
3. [The Data Warehouse Toolkit (3ª ed.)](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/books/data-warehouse-dw-toolkit/) — Ralph Kimball, Margy Ross. Caps. 1-2: fundamentos e visão geral das técnicas dimensionais
4. [Designing Data-Intensive Applications](https://dataintensive.net/) — Martin Kleppmann. Designing Data-Intensive Applications, 1ª ed., cap. 2 (Data Models and Query Languages): relações 1:N e N:N

### Gaps and islands, sessões e intervalos

`sql.gaps-islands-sessions` · 12 min · 3 exemplos

Três padrões que resolvem sequências consecutivas, sessionização de cliques e sobreposição de intervalos.

**Leve para a entrevista:**

- Valor menos ROW_NUMBER é constante dentro de uma sequência contínua.
- Sessionização é LAG, flag de nova sessão e soma acumulada.
- Intervalos sobrepostos viram eventos +1/-1 com soma acumulada.
- Deduplique no grão certo antes de procurar sequências.

**Pratique:** `sql.consecutive-days`, `sql.sessionize`, `sql.max-concurrent-trips`, `sql.power-user-streaks`, `sql.order-date-gaps`, `sql.booking-overlap-pairs`

**Referências:**

1. [PostgreSQL: funções de janela](https://www.postgresql.org/docs/current/functions-window.html) — PostgreSQL Global Development Group. LAG, LEAD e ROW_NUMBER, as peças dos três padrões
2. [DuckDB: window functions](https://duckdb.org/docs/current/sql/functions/window_functions) — DuckDB Labs. Frames ROWS para somas acumuladas
3. [The Dataflow Model](https://www.vldb.org/pvldb/vol8/p1792-Akidau.pdf) — Tyler Akidau et al. (VLDB 2015). Session windows: a mesma sessionização formalizada para streaming
4. [DataLemur](https://datalemur.com/) — Nick Singh. Prática: sequências, streaks e sessões

### Métricas de produto em SQL

`sql.product-metrics` · 12 min · 3 exemplos

DAU, retenção, coortes, funil e taxas, com as definições que você precisa combinar com o entrevistador.

**Leve para a entrevista:**

- Defina a métrica (ativo, fuso, duplicatas) antes de escrever SQL.
- MAU não é soma de DAU; stickiness é DAU médio sobre MAU.
- Reduza eventos a (usuário, dia) antes de juntar para retenção.
- Taxas precisam de divisão decimal e de NULLIF para zero.
- Mediana e percentis contam histórias que a média esconde.

**Pratique:** `sql.dau-rolling`, `sql.new-user-retention`, `sql.cohort-matrix`, `sql.ctr-by-ad`, `sql.platform-funnel`, `sql.fare-percentiles`, `sql.acceptance-rate`, `sql.cumulative-new-users`

**Referências:**

1. [Ace the Data Science Interview](https://www.acethedatascienceinterview.com/) — Nick Singh, Kevin Huo. Perguntas de métricas de produto e SQL de entrevistas reais
2. [Modern SQL: a cláusula FILTER](https://modern-sql.com/feature/filter) — Markus Winand. COUNT(*) FILTER e o equivalente portátil com CASE
3. [DataLemur](https://datalemur.com/) — Nick Singh. Prática com perguntas de Meta, Amazon e Airbnb
4. [Exponent: guia de entrevista de data engineering](https://www.tryexponent.com/blog/data-engineering-interview) — Exponent. Formato da rodada de SQL e métricas

### Performance de SQL que dá para explicar

`sql.performance` · 11 min · 2 exemplos

EXPLAIN, predicados sargable, pruning e o que muda entre um banco de linhas e um colunar.

**Leve para a entrevista:**

- Comece pelo plano (EXPLAIN / EXPLAIN ANALYZE), não por palpite.
- Não envolva a coluna filtrada em função; filtre por intervalos.
- Em colunar, leia só as colunas e partições necessárias.
- Otimize na ordem: dado lido, joins, agregações, depois índices e materialização.

**Pratique:** `sql.monthly-revenue`, `sql.cancel-rate-city`

**Referências:**

1. [Use The Index, Luke: funções no WHERE](https://use-the-index-luke.com/sql/where-clause/functions) — Markus Winand. Funções na coluna filtrada e índices
2. [Use The Index, Luke: lendo planos de execução](https://use-the-index-luke.com/sql/explain-plan) — Markus Winand. Lendo planos em Postgres, MySQL, Oracle e SQL Server
3. [Use The Index, Luke!](https://use-the-index-luke.com/) — Markus Winand. O livro completo: índices, joins, ordenação e paginação
4. [PostgreSQL: usando EXPLAIN](https://www.postgresql.org/docs/current/using-explain.html) — PostgreSQL Global Development Group. EXPLAIN e EXPLAIN ANALYZE no PostgreSQL
5. [Dremel: Interactive Analysis of Web-Scale Datasets](https://static.googleusercontent.com/media/research.google.com/en//pubs/archive/36632.pdf) — Sergey Melnik et al. (VLDB 2010). Armazenamento colunar: por que ler poucas colunas é barato


## Python

### Estruturas de dados que resolvem o screen

`python.data-structures` · 10 min · 3 exemplos

dict, set, Counter, defaultdict, deque, heapq e bisect, com o custo de cada operação e quando usar.

**Leve para a entrevista:**

- dict e set dão busca O(1); list dá O(n) no "in".
- defaultdict(list) é o GROUP BY; Counter é o COUNT.
- heapq para top-K sem ordenar tudo; deque para janelas.
- Diga a complexidade de cada passo enquanto codifica.

**Pratique:** `py.top-k-words`, `py.dau`, `py.dedupe-latest`, `py.rate-limiter`, `py.running-median`, `py.lru-cache`, `py.top-k-frequent`

**Referências:**

1. [Fluent Python (2ª ed.)](https://www.amazon.com/Fluent-Python-Concise-Effective-Programming/dp/1492056359) — Luciano Ramalho. Parte II (Data Structures): sequências, dicionários e sets
2. [Python Wiki: TimeComplexity](https://wiki.python.org/moin/TimeComplexity) — Python Software Foundation. Custo de cada operação de list, dict, set e deque
3. [Python: collections](https://docs.python.org/3/library/collections.html) — Python Software Foundation. Counter, defaultdict e deque
4. [Python: heapq](https://docs.python.org/3/library/heapq.html) — Python Software Foundation. heapq, nlargest e nsmallest
5. [Python: Sorting HOWTO](https://docs.python.org/3/howto/sorting.html) — Andrew Dalke, Raymond Hettinger. Chaves compostas e ordenação estável para desempates

### Padrões de Python para entrevista de dados

`python.interview-patterns` · 11 min · 2 exemplos

Hash join, ordenar e varrer, intervalos, streaming com estado e como narrar a solução.

**Leve para a entrevista:**

- Tabela pequena num dict, grande percorrida uma vez: hash join.
- Ordenar e varrer transforma muitos problemas em O(n log n).
- Streaming exige decidir o estado mínimo a guardar.
- Narre entrada, bordas, abordagem e complexidade antes de codar.

**Pratique:** `py.revenue-join`, `py.merge-intervals`, `py.sessionize`, `py.merge-join-iterators`, `py.event-windows`, `py.friend-recs`

**Referências:**

1. [Transforming Code into Beautiful, Idiomatic Python (PyCon 2013)](https://www.youtube.com/watch?v=OSGv2VnC0go) — Raymond Hettinger. Loops, dicionários e iteração idiomáticos
2. [Python: Sorting HOWTO](https://docs.python.org/3/howto/sorting.html) — Andrew Dalke, Raymond Hettinger. Ordenar e varrer com key functions
3. [Fluent Python (2ª ed.)](https://www.amazon.com/Fluent-Python-Concise-Effective-Programming/dp/1492056359) — Luciano Ramalho. Capítulos de sequências e dicionários
4. [NeetCode](https://neetcode.io/) — NeetCode. Padrões de algoritmos organizados para praticar

### Parsing defensivo e validação

`python.robust-parsing` · 10 min · 2 exemplos

Como ler dados sujos sem derrubar o pipeline, validar tipos e lidar com schema drift e JSON aninhado.

**Leve para a entrevista:**

- Separe válidos de inválidos e conte os inválidos; nunca pare no primeiro erro.
- bool é int em Python; trate antes de validar números.
- Schema drift pede mapa de renomeação, cast tolerante e campo _extra.
- Guarde datas em UTC e com fuso explícito.

**Pratique:** `py.parse-logs`, `py.validate-schema`, `py.flatten-json`, `etl.schema-drift`, `py.parse-csv-lines`, `py.schema-diff`

**Referências:**

1. [Designing Data-Intensive Applications](https://dataintensive.net/) — Martin Kleppmann. Designing Data-Intensive Applications, 1ª ed., cap. 4 (Encoding and Evolution): compatibilidade e evolução de schema
2. [Data Contract Specification](https://datacontract.com/) — datacontract.com. Contrato de dados: schema e regras de qualidade combinados com o produtor
3. [Fluent Python (2ª ed.)](https://www.amazon.com/Fluent-Python-Concise-Effective-Programming/dp/1492056359) — Luciano Ramalho. Modelo de dados do Python: tipos, igualdade e hashing

### Python com dados grandes

`python.large-data` · 9 min · 2 exemplos

Generators, processamento em streaming e o momento certo de trocar o Python puro por DuckDB ou Spark.

**Leve para a entrevista:**

- Generators processam item a item com memória constante.
- itertools.groupby só agrupa itens consecutivos; ordene antes.
- Saiba o limite do Python puro e quando usar DuckDB ou Spark.
- Funções puras e dependências injetadas deixam o código testável.

**Pratique:** `py.mapreduce`, `py.event-windows`, `etl.retry-backoff`, `py.top-k-frequent`

**Referências:**

1. [Python: Functional Programming HOWTO](https://docs.python.org/3/howto/functional.html) — A. M. Kuchling. Iteradores, generators e itertools em profundidade
2. [Python: itertools](https://docs.python.org/3/library/itertools.html) — Python Software Foundation. Referência de islice, groupby e chain
3. [Fluent Python (2ª ed.)](https://www.amazon.com/Fluent-Python-Concise-Effective-Programming/dp/1492056359) — Luciano Ramalho. Capítulo de iteradores e generators
4. [DuckDB](https://duckdb.org/) — DuckDB Labs. Quando o volume pede SQL local sobre Parquet/CSV
5. [MapReduce: Simplified Data Processing on Large Clusters](https://research.google/pubs/mapreduce-simplified-data-processing-on-large-clusters/) — Jeffrey Dean, Sanjay Ghemawat (OSDI 2004). Quando um processo não basta: particionar e distribuir


## Spark

### Como o Spark executa seu código

`spark.execution-model` · 12 min · 2 exemplos

Driver, executors, lazy evaluation, jobs, stages e tasks; o modelo mental que responde metade das perguntas de Spark.

**Leve para a entrevista:**

- Transformações são lazy; ações disparam jobs.
- Shuffle separa stages e é a operação mais cara.
- Uma task por partição por stage; paralelismo = número de partições.
- collect() traz dados ao driver; use com resultado pequeno.

**Pratique:** `spark.revenue-by-category`, `spark.top-drivers`, `spark.sql-median`

**Referências:**

1. [Resilient Distributed Datasets (RDDs)](https://www.usenix.org/conference/nsdi12/technical-sessions/presentation/zaharia) — Matei Zaharia et al. (NSDI 2012). O modelo original: RDDs, lineage e avaliação preguiçosa
2. [MapReduce: Simplified Data Processing on Large Clusters](https://research.google/pubs/mapreduce-simplified-data-processing-on-large-clusters/) — Jeffrey Dean, Sanjay Ghemawat (OSDI 2004). Map, shuffle e reduce: a origem dos stages
3. [Spark: Web UI](https://spark.apache.org/docs/latest/web-ui.html) — Apache Spark. Jobs, stages, tasks e a aba SQL
4. [Spark: The Definitive Guide](https://github.com/databricks/Spark-The-Definitive-Guide) — Bill Chambers, Matei Zaharia. Partes I e II: arquitetura do Spark e API estruturada
5. [Learning Spark (2ª ed.)](https://github.com/databricks/LearningSparkV2) — Damji, Wenig, Das, Lee. Caps. 1-3: conceitos e DataFrame API

### Joins e skew no Spark

`spark.joins-and-skew` · 13 min · 2 exemplos

Broadcast, sort-merge e shuffle hash join, e o que fazer quando uma chave concentra os dados.

**Leve para a entrevista:**

- Broadcast evita shuffle e skew quando um lado é pequeno.
- Sort-merge é o padrão entre tabelas grandes; custa dois shuffles e ordenação.
- Skew aparece como uma task muito mais lenta que as outras.
- AQE resolve boa parte do skew; salting é o recurso manual.

**Pratique:** `spark.broadcast-join`, `spark.salted-city-join`, `spark.top-drivers`

**Referências:**

1. [Spark: Performance Tuning (AQE, joins, partições)](https://spark.apache.org/docs/latest/sql-performance-tuning.html) — Apache Spark. Join strategy hints e AQE skew join
2. [Spark: hints de join e particionamento](https://spark.apache.org/docs/latest/sql-ref-syntax-qry-select-hints.html) — Apache Spark. BROADCAST, MERGE e SHUFFLE_HASH
3. [Adaptive Query Execution: Speeding Up Spark SQL at Runtime](https://www.databricks.com/blog/2020/05/29/adaptive-query-execution-speeding-up-spark-sql-at-runtime.html) — Databricks Engineering (2020). Conversão para broadcast e divisão de partições enviesadas em tempo de execução
4. [High Performance Spark](https://github.com/high-performance-spark/high-performance-spark-examples) — Holden Karau, Rachel Warren. Capítulo de joins, com os exemplos do livro
5. [Learning Spark (2ª ed.)](https://github.com/databricks/LearningSparkV2) — Damji, Wenig, Das, Lee. Cap. 7: otimização e estratégias de join

### Partições em memória e arquivos em disco

`spark.partitions-and-files` · 12 min · 2 exemplos

repartition x coalesce, partitionBy, small files e por que Parquet é o formato padrão.

**Leve para a entrevista:**

- Partição em memória define paralelismo; partição em disco define pruning.
- repartition embaralha; coalesce só junta e não aumenta.
- Particione em disco por colunas de baixa cardinalidade usadas em filtros.
- Small files se resolvem com repartition antes da escrita e compactação.

**Pratique:** `spark.partitioned-write`, `spark.repartition-five-by-city`

**Referências:**

1. [Apache Parquet: formato do arquivo](https://parquet.apache.org/docs/file-format/) — Apache Parquet. Row groups, column chunks e estatísticas
2. [Dremel: Interactive Analysis of Web-Scale Datasets](https://static.googleusercontent.com/media/research.google.com/en//pubs/archive/36632.pdf) — Sergey Melnik et al. (VLDB 2010). A origem do formato colunar aninhado
3. [Spark: Performance Tuning (AQE, joins, partições)](https://spark.apache.org/docs/latest/sql-performance-tuning.html) — Apache Spark. Hints de repartition/coalesce e partições de shuffle
4. [Databricks: liquid clustering](https://docs.databricks.com/aws/en/delta/clustering) — Databricks. Clustering como alternativa ao partitionBy rígido

### Padrões da DataFrame API

`spark.dataframe-patterns` · 12 min · 3 exemplos

Window, pivot, arrays, JSON aninhado e a hierarquia built-in > pandas UDF > UDF Python.

**Leve para a entrevista:**

- Window sempre com partitionBy e ORDER BY desempatado.
- pivot com a lista de valores explícita.
- Funções de array evitam explode + regroup.
- Built-in antes de pandas UDF antes de UDF Python.

**Pratique:** `spark.pivot-vehicles`, `spark.amenity-arrays`, `spark.parse-json`, `spark.avoid-udf`, `spark.sessionize`, `spark.rolling-7d`

**Referências:**

1. [Spark SQL: Relational Data Processing in Spark](https://people.csail.mit.edu/matei/papers/2015/sigmod_spark_sql.pdf) — Michael Armbrust et al. (SIGMOD 2015). Catalyst: por que built-ins são otimizáveis e UDFs não
2. [PySpark: referência de pyspark.sql](https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/index.html) — Apache Spark. Funções de F, Window e arrays
3. [Spark: SQL, DataFrames and Datasets Guide](https://spark.apache.org/docs/latest/sql-programming-guide.html) — Apache Spark. Guia da DataFrame API e do Spark SQL
4. [Spark: The Definitive Guide](https://github.com/databricks/Spark-The-Definitive-Guide) — Bill Chambers, Matei Zaharia. Caps. 6-7: tipos de dados complexos, agregações e janelas

### Delta Lake por dentro

`spark.delta-lake` · 13 min · 2 exemplos

Transaction log, MERGE, time travel, evolução de schema e manutenção com OPTIMIZE e VACUUM.

**Leve para a entrevista:**

- Delta = Parquet + transaction log; o log dá ACID e time travel.
- MERGE exige origem sem chaves duplicadas.
- OPTIMIZE compacta; clustering melhora data skipping; VACUUM limita o time travel.
- Delta, Iceberg e Hudi resolvem o mesmo problema; a escolha é de ecossistema.

**Pratique:** `spark.delta-merge`, `spark.delta-scd2-merge`, `etl.merge-upsert`, `etl.scd2-customers`

**Referências:**

1. [Delta Lake: High-Performance ACID Table Storage over Cloud Object Stores](https://www.vldb.org/pvldb/vol13/p3411-armbrust.pdf) — Michael Armbrust et al. (VLDB 2020). O transaction log e o protocolo de commit otimista
2. [Lakehouse: A New Generation of Open Platforms](https://www.cidrdb.org/cidr2021/papers/cidr2021_paper17.pdf) — Michael Armbrust, Ali Ghodsi, Reynold Xin, Matei Zaharia (CIDR 2021). Por que tabelas ACID sobre object storage
3. [Delta Lake: updates, deletes e MERGE](https://docs.delta.io/latest/delta-update.html) — Delta Lake (Linux Foundation). MERGE, SCD2 e deduplicação com exemplos
4. [Delta Lake: leituras, escritas e time travel](https://docs.delta.io/latest/delta-batch.html) — Delta Lake (Linux Foundation). Time travel e evolução de schema
5. [Apache Iceberg: especificação da tabela](https://iceberg.apache.org/spec/) — Apache Iceberg. Para comparar: snapshots e manifests do Iceberg

### Tuning, AQE e diagnóstico

`spark.tuning-aqe` · 11 min · 2 exemplos

Um roteiro para achar por que um job está lento ou estourando memória, e o que o AQE já faz sozinho.

**Leve para a entrevista:**

- AQE coalesce partições, troca joins e trata skew em tempo de execução.
- Cache só compensa com várias ações sobre o mesmo DataFrame.
- OOM no driver quase sempre é collect ou broadcast grande.
- Diagnostique pela Spark UI antes de mexer em configurações.

**Pratique:** `spark.cache-reused-aggregates`, `spark.broadcast-join`, `spark.repartition-five-by-city`

**Referências:**

1. [Adaptive Query Execution: Speeding Up Spark SQL at Runtime](https://www.databricks.com/blog/2020/05/29/adaptive-query-execution-speeding-up-spark-sql-at-runtime.html) — Databricks Engineering (2020). Os três mecanismos do AQE com diagramas
2. [Spark: Performance Tuning (AQE, joins, partições)](https://spark.apache.org/docs/latest/sql-performance-tuning.html) — Apache Spark. Configurações do AQE e das partições de shuffle
3. [Spark: Tuning (memória e serialização)](https://spark.apache.org/docs/latest/tuning.html) — Apache Spark. Memória, serialização e cache
4. [Spark: Web UI](https://spark.apache.org/docs/latest/web-ui.html) — Apache Spark. Diagnóstico de stages lentos, skew e spill
5. [High Performance Spark](https://github.com/high-performance-spark/high-performance-spark-examples) — Holden Karau, Rachel Warren. Tuning em profundidade


## ETL / ELT

### Idempotência e backfills

`etl.idempotency-backfills` · 11 min · 2 exemplos

O princípio que separa pipelines que você dorme tranquilo de pipelines que duplicam dados a cada retry.

**Leve para a entrevista:**

- Idempotente = rodar N vezes dá o mesmo estado que rodar uma.
- Cada execução reconstrói a sua partição inteira.
- Receba o intervalo como parâmetro; nunca dependa de 'hoje'.
- Planeje backfill: parâmetro de data, lotes, custo e troca atômica.

**Pratique:** `etl.idempotent-partition`, `etl.incremental-watermark`, `design.batch-orchestration`

**Referências:**

1. [Making retries safe with idempotent APIs](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-apis/) — Malcolm Featonby (Amazon Builders' Library). Por que idempotência torna retries seguros
2. [Airflow: boas práticas](https://airflow.apache.org/docs/apache-airflow/stable/best-practices.html) — Apache Airflow. Tarefas idempotentes e reprocessáveis
3. [Apache Airflow: DAG runs, data interval e catchup](https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/dag-run.html) — Apache Airflow. Data interval, catchup e backfill
4. [Fundamentals of Data Engineering](https://www.amazon.com/Fundamentals-Data-Engineering-Robust-Systems/dp/1098108302) — Joe Reis, Matt Housley. Ciclo de vida dos dados e reprocessamento

### Cargas incrementais e CDC

`etl.incremental-and-cdc` · 12 min · 2 exemplos

Watermarks, dados atrasados e captura de mudanças por log, incluindo deletes.

**Leve para a entrevista:**

- Incremental precisa de uma coluna monotônica confiável e de uma tabela de controle.
- Grave dados e watermark na mesma transação.
- Lookback + upsert idempotente absorve registros atrasados.
- CDC por log pega deletes e preserva ordem; aplique pelo último LSN.

**Pratique:** `etl.cdc-apply`, `etl.incremental-watermark`, `py.dedupe-latest`

**Referências:**

1. [Five Advantages of Log-Based Change Data Capture](https://debezium.io/blog/2018/07/19/advantages-of-log-based-change-data-capture/) — Gunnar Morling (Debezium, 2018). CDC por log x consultas por timestamp, do líder do Debezium
2. [Designing Data-Intensive Applications](https://dataintensive.net/) — Martin Kleppmann. Designing Data-Intensive Applications, 1ª ed., cap. 11, seção Change Data Capture
3. [Debezium: documentação](https://debezium.io/documentation/reference/stable/index.html) — Debezium (Red Hat). Snapshot inicial, deletes e mudanças de schema
4. [dbt: modelos incrementais](https://docs.getdbt.com/docs/build/incremental-models) — dbt Labs. Modelos incrementais e estratégias de merge
5. [Turning the database inside-out](https://martin.kleppmann.com/2015/03/04/turning-the-database-inside-out.html) — Martin Kleppmann. O log de mudanças como fonte da verdade

### MERGE e dimensões que mudam (SCD)

`etl.merge-and-scd` · 13 min · 2 exemplos

Upsert com MERGE e os tipos de SCD na prática, com detecção de mudança e chaves substitutas.

**Leve para a entrevista:**

- MERGE exige staging com uma linha por chave.
- SCD1 sobrescreve; SCD2 versiona com vigência; SCD3 guarda o anterior.
- Detecte mudança real (hash, IS DISTINCT FROM) antes de versionar.
- A fato guarda a surrogate key da versão vigente no evento.

**Pratique:** `etl.merge-upsert`, `etl.scd2-customers`, `spark.delta-merge`, `spark.delta-scd2-merge`

**Referências:**

1. [Kimball: SCD Type 2 (Add New Row)](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/type-2/) — Kimball Group. SCD tipo 2 na fonte
2. [Kimball: Surrogate Keys](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/surrogate-key/) — Kimball Group. Chaves substitutas na dimensão
3. [Delta Lake: updates, deletes e MERGE](https://docs.delta.io/latest/delta-update.html) — Delta Lake (Linux Foundation). MERGE e SCD2 em Delta Lake
4. [dbt: snapshots (SCD tipo 2)](https://docs.getdbt.com/docs/build/snapshots) — dbt Labs. SCD2 automatizado com snapshots do dbt
5. [The Data Warehouse Toolkit (3ª ed.)](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/books/data-warehouse-dw-toolkit/) — Ralph Kimball, Margy Ross. As técnicas de SCD, tipos 0 a 7

### Qualidade de dados e contratos

`etl.data-quality` · 11 min · 2 exemplos

Os testes que todo pipeline deveria ter, contratos com produtores e o que fazer com registros ruins.

**Leve para a entrevista:**

- Cheque freshness, volume, schema e conteúdo.
- Cada teste é uma query que conta violações.
- Decida por severidade: bloquear, quarentenar ou alertar.
- Contratos de dados tornam mudanças de schema explícitas e versionadas.

**Pratique:** `etl.data-quality-report`, `py.validate-schema`, `py.reconcile-datasets`, `sql.dup-emails`, `design.clickstream-logging`

**Referências:**

1. [Data Contract Specification](https://datacontract.com/) — datacontract.com. Formato de contrato com schema e checagens
2. [dbt: data tests](https://docs.getdbt.com/docs/build/data-tests) — dbt Labs. Testes declarativos junto dos modelos
3. [Site Reliability Engineering: Monitoring Distributed Systems](https://sre.google/sre-book/monitoring-distributed-systems/) — Rob Ewaschuk (Google). Alertar por sintoma, não por causa
4. [Fundamentals of Data Engineering](https://www.amazon.com/Fundamentals-Data-Engineering-Robust-Systems/dp/1098108302) — Joe Reis, Matt Housley. Gestão de dados e DataOps como partes do ciclo de vida
5. [Snowplow: failed events](https://docs.snowplow.io/docs/fundamentals/failed-events/) — Snowplow. Como guardar, classificar e reprocessar eventos que falharam na validação.

### Orquestração com Airflow

`etl.orchestration` · 12 min · 2 exemplos

DAGs, data interval, catchup, sensores, retries com backoff e SLAs; o vocabulário que toda vaga de DE assume.

**Leve para a entrevista:**

- O orquestrador coordena; o processamento pesado roda fora dele.
- Tarefas filtram pelo data interval, não por 'hoje'.
- Catchup e backfill exigem tarefas idempotentes.
- Retry com backoff exponencial e jitter só para erros transitórios.

**Pratique:** `etl.retry-backoff`, `py.topological-sort`, `etl.idempotent-partition`, `design.batch-orchestration`

**Referências:**

1. [Apache Airflow: DAGs](https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/dags.html) — Apache Airflow. Conceitos de DAG e dependências
2. [Apache Airflow: DAG runs, data interval e catchup](https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/dag-run.html) — Apache Airflow. Data interval, catchup e backfill
3. [Airflow: boas práticas](https://airflow.apache.org/docs/apache-airflow/stable/best-practices.html) — Apache Airflow. Boas práticas oficiais do Airflow
4. [Timeouts, retries, and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/) — Marc Brooker (Amazon Builders' Library). Timeouts, retries e jitter como a Amazon faz
5. [Exponential Backoff And Jitter](https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/) — Marc Brooker (AWS Architecture Blog, 2015). A simulação clássica de backoff com jitter
6. [Airflow: asset-aware scheduling](https://airflow.apache.org/docs/apache-airflow/stable/authoring-and-scheduling/asset-scheduling.html) — Apache Airflow. Assets e DAGs disparados por atualização de dados, em vez de horário fixo.

### ELT moderno, camadas e dbt

`etl.elt-and-dbt` · 11 min · 1 exemplos

Bronze, silver e gold, onde colocar lógica de negócio e como o dbt organiza transformações em SQL.

**Leve para a entrevista:**

- ELT guarda o bruto e transforma no destino, permitindo reprocessar.
- Bronze é fiel à fonte; silver é limpa; gold é o modelo de negócio.
- A definição de cada métrica mora em um só lugar.
- dbt organiza SELECTs com ref, testes, incrementais e snapshots.

**Pratique:** `etl.dedupe-payments`, `etl.data-quality-report`, `etl.asof-fx`

**Referências:**

1. [How we structure our dbt projects](https://docs.getdbt.com/best-practices/how-we-structure/1-guide-overview) — dbt Labs. Camadas staging, intermediate e marts
2. [Medallion architecture](https://www.databricks.com/glossary/medallion-architecture) — Databricks. Bronze, silver e gold
3. [Lakehouse: A New Generation of Open Platforms](https://www.cidrdb.org/cidr2021/papers/cidr2021_paper17.pdf) — Michael Armbrust, Ali Ghodsi, Reynold Xin, Matei Zaharia (CIDR 2021). Por que transformar dentro do lakehouse
4. [dbt: modelos incrementais](https://docs.getdbt.com/docs/build/incremental-models) — dbt Labs. Incrementais no dbt
5. [Fundamentals of Data Engineering](https://www.amazon.com/Fundamentals-Data-Engineering-Robust-Systems/dp/1098108302) — Joe Reis, Matt Housley. Ingestão, transformação e serving no ciclo de vida


## Modelagem

### Modelagem dimensional (Kimball)

`modeling.kimball-basics` · 13 min · 1 exemplos

Processo de negócio, grão, fatos, dimensões e star schema; o roteiro da rodada de data modeling.

**Leve para a entrevista:**

- Processo, grão, dimensões, fatos, nessa ordem.
- O grão é a decisão mais importante do modelo.
- Star schema com dimensões desnormalizadas é o padrão em warehouses colunares.
- Fatos usam surrogate keys; a dimensão de data é gerada.

**Pratique:** `model.star-bookings`, `model.airbnb-star-whiteboard`, `model.design-engagement`

**Referências:**

1. [The 10 Essential Rules of Dimensional Modeling](https://www.kimballgroup.com/2009/05/the-10-essential-rules-of-dimensional-modeling/) — Margy Ross (Kimball Group, 2009). As 10 regras: grão, datas, chaves substitutas e dimensões conformadas
2. [Kimball: Grain](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/grain/) — Kimball Group. Declarar o grão
3. [The Data Warehouse Toolkit (3ª ed.)](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/books/data-warehouse-dw-toolkit/) — Ralph Kimball, Margy Ross. Caps. 1-3: primer, técnicas e o caso de varejo
4. [Kimball: Surrogate Keys](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/surrogate-key/) — Kimball Group. Chaves substitutas
5. [Kimball Group: técnicas de modelagem dimensional](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/) — Kimball Group. Índice de todas as técnicas dimensionais

### Tipos de fato e de medida

`modeling.fact-types` · 11 min · 2 exemplos

Transacional, snapshot periódico e snapshot acumulado, e por que saldo não se soma no tempo.

**Leve para a entrevista:**

- Transacional para eventos, periódico para estado no tempo, acumulado para processos com etapas.
- Saldos e estoques são semi-aditivos: não se somam no tempo.
- Razões são não aditivas: guarde numerador e denominador.

**Pratique:** `model.accumulating-snapshot`, `model.periodic-snapshot`, `model.design-rides-marketplace`

**Referências:**

1. [Kimball: Periodic Snapshot Fact Tables](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/periodic-snapshot-fact-table/) — Kimball Group. Snapshot periódico
2. [Kimball: Accumulating Snapshot Fact Tables](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/accumulating-snapshot-fact-table/) — Kimball Group. Snapshot acumulado
3. [Kimball: Additive, Semi-Additive, and Non-Additive Facts](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/additive-semi-additive-non-additive-fact/) — Kimball Group. Medidas aditivas, semi-aditivas e não aditivas
4. [The Data Warehouse Toolkit (3ª ed.)](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/books/data-warehouse-dw-toolkit/) — Ralph Kimball, Margy Ross. O caso de inventário: snapshots periódicos e acumulados

### Dimensões a fundo

`modeling.dimensions-deep` · 12 min · 2 exemplos

Dimensões conformadas, junk, degenerate, role-playing e bridge tables para relações N:N.

**Leve para a entrevista:**

- Dimensões conformadas permitem comparar fatos diferentes.
- Degenerate fica na fato; junk agrupa flags.
- Role-playing reutiliza a mesma dimensão com aliases.
- Bridge resolve N:N, mas multiplica a fato se juntada sem cuidado.

**Pratique:** `model.bridge-amenities`, `model.design-rides-marketplace`, `sql.org-headcount`

**Referências:**

1. [Kimball: Conformed Dimensions](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/conformed-dimension/) — Kimball Group. Dimensões conformadas
2. [Kimball: Role-Playing Dimensions](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/role-playing-dimension/) — Kimball Group. Dimensões com vários papéis
3. [Kimball: Junk Dimensions](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/junk-dimension/) — Kimball Group. Junk dimensions
4. [Kimball: Degenerate Dimensions](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/degenerate-dimension/) — Kimball Group. Degenerate dimensions
5. [Kimball: Multivalued Dimensions and Bridge Tables](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/multivalued-dimension-bridge-table/) — Kimball Group. Bridge tables e fator de alocação

### One Big Table, Data Vault e camada semântica

`modeling.modern-approaches` · 10 min · 1 exemplos

Alternativas ao star schema, quando cada uma faz sentido e como defender a escolha.

**Leve para a entrevista:**

- OBT é ótima para consumo e ruim como única fonte da verdade.
- Data Vault prioriza integração e auditoria; marts continuam necessários.
- Camada semântica define cada métrica uma vez.
- Escolha pelo contexto e explique os trade-offs.

**Pratique:** `model.design-engagement`, `model.airbnb-star-whiteboard`

**Referências:**

1. [Data Mesh Principles and Logical Architecture](https://martinfowler.com/articles/data-mesh-principles.html) — Zhamak Dehghani (martinfowler.com, 2020). Domínios e dados como produto
2. [How we structure our dbt projects](https://docs.getdbt.com/best-practices/how-we-structure/1-guide-overview) — dbt Labs. Camadas de um projeto dbt
3. [Lakehouse: A New Generation of Open Platforms](https://www.cidrdb.org/cidr2021/papers/cidr2021_paper17.pdf) — Michael Armbrust, Ali Ghodsi, Reynold Xin, Matei Zaharia (CIDR 2021). Modelagem sobre lakehouse
4. [The 10 Essential Rules of Dimensional Modeling](https://www.kimballgroup.com/2009/05/the-10-essential-rules-of-dimensional-modeling/) — Margy Ross (Kimball Group, 2009). Por que o star schema continua sendo a base


## Streaming

### Kafka em 12 minutos

`streaming.kafka-fundamentals` · 12 min · 2 exemplos

Tópicos, partições, chaves, consumer groups e offsets; o suficiente para qualquer system design com eventos.

**Leve para a entrevista:**

- Ordem só dentro da partição; a chave decide a partição.
- Paralelismo de consumo é limitado pelo número de partições.
- Commit depois de processar dá at-least-once; o consumidor precisa ser idempotente.
- Compaction guarda o último valor por chave.

**Pratique:** `py.rate-limiter`, `py.event-windows`

**Referências:**

1. [Kafka: a Distributed Messaging System for Log Processing](https://www.microsoft.com/en-us/research/wp-content/uploads/2017/09/Kafka.pdf) — Jay Kreps, Neha Narkhede, Jun Rao (NetDB 2011). O desenho original: log particionado e consumo por offset
2. [Apache Kafka: introdução](https://kafka.apache.org/intro) — Apache Kafka. Tópicos, partições, produtores e consumidores
3. [Kafka: The Definitive Guide (2ª ed.)](https://www.confluent.io/resources/kafka-the-definitive-guide-v2/) — Shapira, Palino, Sivaram, Petty. Capítulos de produtores, consumidores e replicação
4. [Designing Data-Intensive Applications](https://dataintensive.net/) — Martin Kleppmann. Designing Data-Intensive Applications, 1ª ed., cap. 11 (Stream Processing): logs particionados e brokers
5. [Turning the database inside-out](https://martin.kleppmann.com/2015/03/04/turning-the-database-inside-out.html) — Martin Kleppmann. O log como centro da arquitetura

### Event time, janelas e watermarks

`streaming.event-time` · 12 min · 2 exemplos

Por que o horário do evento importa mais que o do processamento, e como watermarks decidem quando uma janela fecha.

**Leve para a entrevista:**

- Métricas de negócio usam event time.
- Watermark = maior event time visto menos o atraso tolerado.
- Janela emite quando a watermark passa do seu fim; o estado é liberado.
- Tolerância maior dá completude e custa latência e memória.

**Pratique:** `spark.event-time-tumbling-10m`, `py.event-windows`, `py.sessionize`, `spark.sessionize`, `streaming.tumbling-counts`, `streaming.late-data`, `streaming.deduplicate-events`, `streaming.session-windows`

**Referências:**

1. [The Dataflow Model](https://www.vldb.org/pvldb/vol8/p1792-Akidau.pdf) — Tyler Akidau et al. (VLDB 2015). O quê, onde, quando e como: janelas, watermarks e triggers
2. [Streaming Systems](https://www.amazon.com/Streaming-Systems-Where-Large-Scale-Processing/dp/1491983876) — Tyler Akidau, Slava Chernyak, Reuven Lax. Caps. 1-3: Streaming 101, janelas e watermarks
3. [Apache Flink: tempo e watermarks](https://nightlies.apache.org/flink/flink-docs-stable/docs/concepts/time/) — Apache Flink. Event time e watermarks no Flink
4. [Spark: Structured Streaming Programming Guide](https://spark.apache.org/docs/latest/streaming/index.html) — Apache Spark. Janelas por event time e withWatermark no Spark

### At-least-once, exactly-once e idempotência

`streaming.delivery-guarantees` · 11 min · 1 exemplos

O que cada garantia significa de verdade e por que idempotência é o que torna exactly-once possível na prática.

**Leve para a entrevista:**

- Exactly-once na prática é efeito único: at-least-once + idempotência.
- Sinks idempotentes escrevem por chave determinística.
- Dedupe por id precisa de watermark para limitar estado.
- Checkpoints guardam offsets e estado para retomar após falha.

**Pratique:** `etl.dedupe-payments`, `spark.dedupe-payments`, `py.dedupe-latest`, `etl.retry-backoff`, `streaming.deduplicate-events`, `streaming.merge-upserts`, `streaming.checkpoint-restart`

**Referências:**

1. [Exactly-once Semantics is Possible: Here is How Apache Kafka Does it](https://www.confluent.io/blog/exactly-once-semantics-are-possible-heres-how-apache-kafka-does-it/) — Neha Narkhede (Confluent, 2017). Produtor idempotente e transações, por uma das criadoras do Kafka
2. [Transactions in Apache Kafka](https://www.confluent.io/blog/transactions-apache-kafka/) — Apurva Mehta, Jason Gustafson (Confluent). Consumir-processar-produzir de forma atômica
3. [Structured Streaming: A Declarative API for Real-Time Applications in Apache Spark](https://people.eecs.berkeley.edu/~matei/papers/2018/sigmod_structured_streaming.pdf) — Michael Armbrust et al. (SIGMOD 2018). Exactly-once com checkpoints e sinks idempotentes
4. [Streaming Systems](https://www.amazon.com/Streaming-Systems-Where-Large-Scale-Processing/dp/1491983876) — Tyler Akidau, Slava Chernyak, Reuven Lax. Cap. 5: exactly-once e efeitos colaterais
5. [Making retries safe with idempotent APIs](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-apis/) — Malcolm Featonby (Amazon Builders' Library). Idempotência como padrão de engenharia

### Arquiteturas batch, streaming e híbridas

`streaming.architecture` · 10 min · 0 exemplos

Lambda, Kappa, micro-batch, Flink x Spark, e quando NÃO usar streaming.

**Leve para a entrevista:**

- Escolha streaming pela latência que o negócio exige, não por moda.
- Lambda duplica lógica; Kappa exige log reprocessável.
- Spark micro-batch para lakehouse; Flink para latência de milissegundos.
- Reconciliação batch continua valendo para dinheiro.

**Pratique:** `design.ride-metrics-streaming`, `design.ad-click-aggregation`, `design.netflix-viewing-history`, `streaming.file-to-delta`, `streaming.enrich-users`, `streaming.checkpoint-restart`, `design.clickstream-logging`

**Referências:**

1. [Designing Data-Intensive Applications](https://dataintensive.net/) — Martin Kleppmann. Designing Data-Intensive Applications, 1ª ed., caps. 10-12: batch, stream e o futuro dos sistemas de dados
2. [The Dataflow Model](https://www.vldb.org/pvldb/vol8/p1792-Akidau.pdf) — Tyler Akidau et al. (VLDB 2015). Batch e streaming unificados no mesmo modelo
3. [Structured Streaming: A Declarative API for Real-Time Applications in Apache Spark](https://people.eecs.berkeley.edu/~matei/papers/2018/sigmod_structured_streaming.pdf) — Michael Armbrust et al. (SIGMOD 2018). Streaming com a mesma API do batch
4. [Lakehouse: A New Generation of Open Platforms](https://www.cidrdb.org/cidr2021/papers/cidr2021_paper17.pdf) — Michael Armbrust, Ali Ghodsi, Reynold Xin, Matei Zaharia (CIDR 2021). Streaming gravando em tabelas do lakehouse
5. [Turning the database inside-out](https://martin.kleppmann.com/2015/03/04/turning-the-database-inside-out.html) — Martin Kleppmann. Kappa na prática: o log como fonte da verdade


## AWS

### Fundamentos de AWS para plataformas de dados

`aws.foundations` · 10 min · 1 exemplos

Contas, regiões, identidades e responsabilidades organizadas em uma plataforma de dados que você consegue explicar.

**Leve para a entrevista:**

- Desenhe fluxo, requisitos e responsáveis antes de escolher serviços.
- Conta, região e AZ representam fronteiras diferentes.
- Roles assumidas usam credenciais temporárias e políticas de confiança.
- Privilégio mínimo parte das ações e dos recursos necessários.
- A responsabilidade do cliente muda com o serviço, mas não desaparece.

**Pratique:** `aws.iam-policy-evaluator`

**Referências:**

1. [AWS Shared Responsibility Model](https://aws.amazon.com/compliance/shared-responsibility-model/) — Amazon Web Services. Understanding the AWS Shared Responsibility Model; AWS responsibility e Customer responsibility.
2. [IAM roles](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles.html) — Amazon Web Services. IAM roles; When to create an IAM user (instead of a role); Roles terms and concepts.
3. [AWS Regions and Availability Zones](https://docs.aws.amazon.com/global-infrastructure/latest/regions/aws-regions-availability-zones.html) — Amazon Web Services. AWS Regions and Availability Zones, definição das duas fronteiras geográficas.
4. [AWS Well-Architected Data Analytics Lens](https://docs.aws.amazon.com/wellarchitected/latest/analytics-lens/analytics-lens.html) — Amazon Web Services. How to use this lens, avaliação das decisões arquiteturais e responsabilidades operacionais.
5. [Data discovery and cataloging in AWS Glue](https://docs.aws.amazon.com/glue/latest/dg/catalog-and-crawler.html) — Amazon Web Services. Key features of the Data Catalog, Metadata repository e Integration with other AWS services.

### S3 como data lake, do layout à proteção

`aws.s3-data-lake` · 12 min · 1 exemplos

Organize objetos para leitura eficiente e diferencie consistência, retenção, versionamento e criptografia.

**Leve para a entrevista:**

- Prefixos organizam chaves de objetos; não são diretórios POSIX.
- Consistência forte por objeto não garante atomicidade de uma tabela com vários arquivos.
- Parquet, filtros e compactação reduzem trabalho de leitura.
- Lifecycle precisa respeitar versões e arquivos ainda referenciados.
- Versioning, Object Lock e criptografia resolvem problemas distintos.

**Pratique:** `aws.s3-partition-keys`, `aws.s3-lifecycle-plan`, `aws.s3-access-hot-prefixes`

**Referências:**

1. [What is Amazon S3?](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html) — Amazon Web Services. How Amazon S3 works; Amazon S3 data consistency model; Features of Amazon S3.
2. [Amazon S3: optimizing performance](https://docs.aws.amazon.com/AmazonS3/latest/userguide/optimizing-performance.html) — Amazon Web Services. Best practices design patterns: optimizing Amazon S3 performance, taxas por prefixo e escalabilidade gradual.
3. [Managing the lifecycle of objects](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lifecycle-mgmt.html) — Amazon Web Services. Managing the lifecycle of objects, Transition actions e Expiration actions.
4. [Locking objects with Object Lock](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html) — Amazon Web Services. How S3 Object Lock works; Retention periods; Retention modes; Legal holds.
5. [Using server-side encryption with AWS KMS keys (SSE-KMS)](https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingKMSEncryption.html) — Amazon Web Services. Using server-side encryption with AWS KMS keys (SSE-KMS); Permissions; S3 Bucket Keys.

### Glue Data Catalog e ETL com contratos claros

`aws.glue-catalog` · 11 min · 1 exemplos

Diferencie metadados, descoberta e processamento; use partições e bookmarks sem atribuir garantias que eles não oferecem.

**Leve para a entrevista:**

- O Data Catalog descreve os dados; não armazena os registros da tabela externa.
- Crawler descobre estrutura; contrato precisa de controle explícito.
- Partition projection é interpretada pelo Athena e não substitui metadados para todos os motores.
- Dimensione workers pela família e pelo comportamento do job.
- Bookmarks acompanham entradas e não limpam o destino de um backfill.

**Pratique:** `aws.glue-schema-merge`

**Referências:**

1. [Data discovery and cataloging in AWS Glue](https://docs.aws.amazon.com/glue/latest/dg/catalog-and-crawler.html) — Amazon Web Services. Data discovery and cataloging in AWS Glue; Key features of the Data Catalog.
2. [Configuring job properties for Spark jobs in AWS Glue](https://docs.aws.amazon.com/glue/latest/dg/add-job.html) — Amazon Web Services. Defining job properties for Spark jobs, Worker type e Number of workers.
3. [Tracking processed data using job bookmarks](https://docs.aws.amazon.com/glue/latest/dg/monitor-continuations.html) — Amazon Web Services. Using job bookmarks in AWS Glue; Operational details; Best practices.
4. [Use partition projection with Amazon Athena](https://docs.aws.amazon.com/athena/latest/ug/partition-projection.html) — Amazon Web Services. Understand partition pruning vs. partition projection; Considerations and limitations.
5. [What is Amazon EMR Serverless?](https://docs.aws.amazon.com/emr/latest/EMR-Serverless-UserGuide/emr-serverless.html) — Amazon Web Services. What is Amazon EMR Serverless?; Concepts, Application e Workers.

### Athena e Redshift, escolha pelo padrão de consulta

`aws.athena-redshift` · 12 min · 1 exemplos

Compare SQL sobre o lake com um warehouse MPP, incluindo layout, capacidade, concorrência e modelo de cobrança.

**Leve para a entrevista:**

- Escolha o motor pelo conjunto de consultas e sua concorrência.
- Athena SQL sob demanda cobra por bytes examinados; há outros modelos de capacidade.
- CTAS materializa uma tabela; UNLOAD exporta resultados em arquivos.
- Distribuição e ordenação no Redshift resolvem problemas diferentes.
- RA3, Serverless e Spectrum precisam ser distinguidos na arquitetura.

**Pratique:** `aws.athena-cost`, `aws.athena-partition-pruning`, `aws.design-warehouse-choice`

**Referências:**

1. [Amazon Athena pricing](https://aws.amazon.com/athena/pricing/) — Amazon Web Services. SQL queries; SQL queries with Capacity Reservations; Additional costs; Example 1 – SQL query.
2. [Athena engine version 3](https://docs.aws.amazon.com/athena/latest/ug/engine-versions-reference-0003.html) — Amazon Web Services. Athena engine version 3, introdução; Breaking changes, Query syntax changes e Data processing changes.
3. [Use partition projection with Amazon Athena](https://docs.aws.amazon.com/athena/latest/ug/partition-projection.html) — Amazon Web Services. Understand partition pruning vs. partition projection, redução das partições examinadas.
4. [Amazon Redshift architecture](https://docs.aws.amazon.com/redshift/latest/dg/c_redshift_system_overview.html) — Amazon Web Services. Amazon Redshift architecture, introdução sobre MPP; tópico Columnar storage.
5. [Amazon Redshift provisioned clusters](https://docs.aws.amazon.com/redshift/latest/mgmt/working-with-clusters.html) — Amazon Web Services. Clusters and nodes in Amazon Redshift, parágrafos sobre RA3 e managed storage; Determining the number of nodes.
6. [What is Amazon Redshift Serverless?](https://docs.aws.amazon.com/redshift/latest/mgmt/serverless-whatis.html) — Amazon Web Services. What is Amazon Redshift Serverless?, organização por workgroups e namespaces e acesso ao lake.

### Spark na AWS com EMR

`aws.emr-spark` · 11 min · 1 exemplos

Compare EC2, Serverless e EKS, dimensione pelo gargalo e trate armazenamento e interrupções como decisões de arquitetura.

**Leve para a entrevista:**

- O diagnóstico começa pelo plano e pelo stage, mesmo em serviço gerenciado.
- EC2, Serverless e EKS oferecem graus diferentes de controle e operação.
- Fleets diversificam capacidade; várias subnets não tornam o cluster multi-AZ.
- Spot precisa de tolerância a interrupção e recuperação dentro do prazo.
- Desde EMR 7.10.0, S3A é o conector S3 padrão no lugar de EMRFS.

**Pratique:** `aws.design-batch-platform`

**Referências:**

1. [Planning and configuring instance fleets for your Amazon EMR cluster](https://docs.aws.amazon.com/emr/latest/ManagementGuide/emr-instance-fleet.html) — Amazon Web Services. Instance fleet options; Setting target capacities; Multiple subnet (Availability Zones) options; Allocation strategy.
2. [What is Amazon EMR Serverless?](https://docs.aws.amazon.com/emr/latest/EMR-Serverless-UserGuide/emr-serverless.html) — Amazon Web Services. Concepts, Release version, Job run, Workers e Pre-initialized capacity.
3. [What is Amazon EMR on EKS?](https://docs.aws.amazon.com/emr/latest/EMR-on-EKS-DevelopmentGuide/emr-eks.html) — Amazon Web Services. What is Amazon EMR on EKS?, implantação dos frameworks e compartilhamento da plataforma Kubernetes.
4. [EMR File System (EMRFS)](https://docs.aws.amazon.com/emr/latest/ReleaseGuide/emr-fs.html) — Amazon Web Services. EMR File System (EMRFS), nota inicial sobre S3A desde 7.10.0 e aviso sobre speculative execution e committers.

### Streaming com Kinesis, Firehose, MSK e Flink

`aws.streaming` · 12 min · 1 exemplos

Separe transporte, entrega e processamento com estado; dimensione shards e planeje retenção e replay.

**Leve para a entrevista:**

- Dimensione escrita por bytes e registros, usando a restrição mais exigente.
- GetRecords compartilha vazão; enhanced fan-out dedica vazão por consumidor e shard.
- On-demand não elimina chaves quentes nem quotas.
- Retenção deve cobrir atraso e tempo de recuperação do backlog.
- Firehose entrega dados; Flink implementa processamento contínuo com estado.

**Pratique:** `aws.kinesis-shard-sizing`, `aws.design-kinesis-pipeline`

**Referências:**

1. [Amazon Kinesis Data Streams: quotas and limits](https://docs.aws.amazon.com/streams/latest/dev/service-sizes-and-limits.html) — Amazon Web Services. Quotas and limits, Data stream throughput, GetRecords transaction size e Data read rate per shard.
2. [Amazon Kinesis Data Streams terminology and concepts](https://docs.aws.amazon.com/streams/latest/dev/key-concepts.html) — Amazon Web Services. Capacity Mode; Retention Period; Shard; Partition Key.
3. [What is Amazon Data Firehose?](https://docs.aws.amazon.com/firehose/latest/dev/what-is-this-service.html) — Amazon Web Services. Learn key concepts, Buffer size and buffer interval; Understand data flow in Amazon Data Firehose.
4. [What is Amazon MSK?](https://docs.aws.amazon.com/msk/latest/developerguide/what-is-msk.html) — Amazon Web Services. What is Amazon MSK?, gerenciamento da infraestrutura e compatibilidade com Apache Kafka.
5. [What is Amazon Managed Service for Apache Flink?](https://docs.aws.amazon.com/managed-flink/latest/java/what-is.html) — Amazon Web Services. What is Amazon Managed Service for Apache Flink?, aplicações Apache Flink e processamento de streaming.

### Orquestração de dados com Step Functions e MWAA

`aws.orchestration` · 10 min · 1 exemplos

Separe eventos, agendamento, coordenação e execução; escolha a ferramenta pelo ciclo de vida do pipeline.

**Leve para a entrevista:**

- O workflow coordena; o motor adequado processa os dados.
- Janela lógica e identidade da execução precisam sobreviver a retries.
- MWAA gerencia Airflow; Step Functions descreve estados e integrações.
- EventBridge dispara ou roteia eventos, sem representar todo o estado do pipeline.
- Lambda tem limite por invocação; Glue workflows atende dependências centradas em Glue.

**Pratique:** `aws.design-batch-platform`

**Referências:**

1. [Choosing workflow type in Step Functions](https://docs.aws.amazon.com/step-functions/latest/dg/choosing-workflow-type.html) — Amazon Web Services. Choosing workflow type; Express Workflow types; Execution guarantees.
2. [What is Amazon Managed Workflows for Apache Airflow?](https://docs.aws.amazon.com/mwaa/latest/userguide/what-is-mwaa.html) — Amazon Web Services. Features; Architecture; Integration, componentes e responsabilidades do ambiente Airflow.
3. [What is Amazon EventBridge?](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-what-is.html) — Amazon Web Services. What Is Amazon EventBridge?, distinção entre event buses, pipes e EventBridge Scheduler.
4. [AWS Lambda quotas](https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html) — Amazon Web Services. Function configuration, deployment, and execution, Memory allocation e Function timeout; nota sobre contas novas.
5. [Overview of workflows in AWS Glue](https://docs.aws.amazon.com/glue/latest/dg/workflows_overview.html) — Amazon Web Services. Overview of workflows in AWS Glue, componentes e mecanismos de início por triggers.

### Segurança e governança do acesso aos dados

`aws.security-governance` · 12 min · 1 exemplos

Investigue autorização em camadas, proteja chaves e caminhos de rede e audite acesso real aos dados.

**Leve para a entrevista:**

- Explicit deny aplicável prevalece; ausência de autorização mantém a negação implícita.
- O principal e o tipo de concessão afetam a avaliação das policies.
- Permissões sobre dados e sobre chaves KMS precisam ser examinadas separadamente.
- Filtros Lake Formation dependem do caminho governado e do motor integrado.
- Endpoints privados não substituem autorização; data events precisam de configuração.

**Pratique:** `aws.cloudtrail-access-denied`, `aws.design-data-lake`

**Referências:**

1. [IAM policy evaluation logic](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html) — Amazon Web Services. Policy evaluation logic; Evaluating identity-based policies with resource-based policies, boundaries e Organizations SCPs/RCPs.
2. [Key policies in AWS KMS](https://docs.aws.amazon.com/kms/latest/developerguide/key-policies.html) — Amazon Web Services. Key policies in AWS KMS, relação entre key policies e IAM policies.
3. [Data filtering and cell-level security in Lake Formation](https://docs.aws.amazon.com/lake-formation/latest/dg/data-filtering.html) — Amazon Web Services. Data filtering and cell-level security in Lake Formation, Column-level, Row-level e Cell-level security.
4. [Gateway endpoints for Amazon S3](https://docs.aws.amazon.com/vpc/latest/privatelink/vpc-endpoints-s3.html) — Amazon Web Services. Considerations; Control access using bucket policies; Edit the VPC endpoint policy.
5. [Logging data events with AWS CloudTrail](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/logging-data-events-with-cloudtrail.html) — Amazon Web Services. Logging data events with AWS CloudTrail; Data events, operações de objetos S3 e seleção de eventos.
6. [IAM roles](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles.html) — Amazon Web Services. Roles terms and concepts, Trust policy e acesso por roles entre contas.

### Custos, operação e preparação para DEA-C01

`aws.cost-operations` · 11 min · 1 exemplos

Relacione consumo ao valor entregue, monitore sinais acionáveis e conecte a trilha aos quatro domínios do exame.

**Leve para a entrevista:**

- Meça custo por entrega confiável, incluindo reprocessamento.
- Armazenamento, requisições, computação e transferência precisam de análise separada.
- Tags de custo exigem convenção e ativação para a análise de cobrança.
- Alarmes devem ter dono, ação e tratamento explícito de dados ausentes.
- O mapa DEA-C01 orienta prioridades, mas não representa cobertura integral do exame.

**Pratique:** `aws.athena-cost`, `aws.s3-lifecycle-plan`

**Referências:**

1. [Organizing and tracking costs using AWS cost allocation tags](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/cost-alloc-tags.html) — Amazon Web Services. Organizing and tracking costs using AWS cost allocation tags, ativação e tipos de tags.
2. [Using Amazon CloudWatch alarms](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch_Alarms.html) — Amazon Web Services. Using Amazon CloudWatch alarms, definição de metric alarm; Common features of CloudWatch alarms, nota sobre missing data.
3. [AWS Well-Architected Data Analytics Lens](https://docs.aws.amazon.com/wellarchitected/latest/analytics-lens/analytics-lens.html) — Amazon Web Services. How to use this lens, revisão de arquiteturas confiáveis, seguras, eficientes e sustentáveis.
4. [AWS Certified Data Engineer - Associate (DEA-C01) exam guide](https://docs.aws.amazon.com/aws-certification/latest/data-engineer-associate-01/data-engineer-associate-01.html) — Amazon Web Services. Content outline, os quatro domínios e seus pesos; Introduction; AWS Services for the Exam.
5. [Amazon Athena pricing](https://aws.amazon.com/athena/pricing/) — Amazon Web Services. SQL queries; SQL queries with Capacity Reservations; Additional costs.


## System Design

### O roteiro de 45 minutos de system design

`design.interview-framework` · 12 min · 0 exemplos

Como dividir o tempo, o que dizer em cada fase e os sinais que separam pleno de sênior.

**Leve para a entrevista:**

- Esclareça requisitos e escreva as suposições antes de desenhar.
- Estime volume e custo com ordens de grandeza.
- Cada componente responde a um requisito.
- Reserve tempo para qualidade, falhas e backfill: é onde o sênior aparece.

**Pratique:** `design.ad-click-aggregation`, `design.airbnb-lakehouse`, `design.cdc-to-lakehouse`, `design.llm-document-pipeline`

**Referências:**

1. [System Design Interview (vol. 1 e 2) / ByteByteGo](https://bytebytego.com/) — Alex Xu. O framework de 4 passos para entrevistas de system design (vol. 1)
2. [The System Design Primer](https://github.com/donnemartin/system-design-primer) — Donne Martin. Como abordar uma entrevista de system design
3. [Designing Data-Intensive Applications](https://dataintensive.net/) — Martin Kleppmann. Designing Data-Intensive Applications, 1ª ed., cap. 1: confiabilidade, escalabilidade e manutenibilidade
4. [System Design 101](https://github.com/ByteByteGoHq/system-design-101) — Alex Xu (ByteByteGo). Conceitos de system design em diagramas
5. [Exponent: guia de entrevista de data engineering](https://www.tryexponent.com/blog/data-engineering-interview) — Exponent. Formato das rodadas de data engineering

### Estimativas de guardanapo

`design.back-of-envelope` · 10 min · 1 exemplos

Os números de referência e o método para estimar throughput, armazenamento e custo em dois minutos.

**Leve para a entrevista:**

- 1 bilhão por dia é ~12 mil por segundo; o pico é 2x a 10x.
- Ordem de grandeza importa mais que precisão.
- Diga as suposições de tamanho, pico e compressão.
- Converta sempre em número de partições/nós com folga.

**Pratique:** `design.ad-click-aggregation`, `design.netflix-viewing-history`, `design.ride-metrics-streaming`

**Referências:**

1. [Latency numbers every programmer should know](https://gist.github.com/jboner/2841832) — Jeff Dean, Peter Norvig (compilado por Jonas Bonér). A tabela de latências atribuída a Jeff Dean e Peter Norvig
2. [System Design Interview (vol. 1 e 2) / ByteByteGo](https://bytebytego.com/) — Alex Xu. Estimativas de back-of-the-envelope (vol. 1)
3. [The System Design Primer](https://github.com/donnemartin/system-design-primer) — Donne Martin. Seção de números de referência e potências de dois

### Onde guardar os dados

`design.storage-choices` · 12 min · 0 exemplos

OLTP x OLAP, data lake, warehouse e lakehouse, table formats e armazenamento online de baixa latência.

**Leve para a entrevista:**

- OLTP serve a aplicação; OLAP serve a análise.
- Lakehouse = object storage barato + table format com ACID.
- Parquet para analytics, Avro para eventos em trânsito.
- Latência de milissegundos por chave pede key-value, não warehouse.

**Pratique:** `design.airbnb-lakehouse`, `design.feature-store`, `design.netflix-viewing-history`

**Referências:**

1. [Designing Data-Intensive Applications](https://dataintensive.net/) — Martin Kleppmann. Designing Data-Intensive Applications, 1ª ed., cap. 3 (Storage and Retrieval): OLTP x OLAP e armazenamento colunar
2. [Lakehouse: A New Generation of Open Platforms](https://www.cidrdb.org/cidr2021/papers/cidr2021_paper17.pdf) — Michael Armbrust, Ali Ghodsi, Reynold Xin, Matei Zaharia (CIDR 2021). Lake, warehouse e lakehouse comparados pelos autores
3. [Dremel: Interactive Analysis of Web-Scale Datasets](https://static.googleusercontent.com/media/research.google.com/en//pubs/archive/36632.pdf) — Sergey Melnik et al. (VLDB 2010). Armazenamento colunar aninhado
4. [Apache Iceberg: especificação da tabela](https://iceberg.apache.org/spec/) — Apache Iceberg. Como um table format guarda snapshots
5. [Please stop calling databases CP or AP](https://martin.kleppmann.com/2015/05/11/please-stop-calling-databases-cp-or-ap.html) — Martin Kleppmann (2015). Falar de consistência sem cair na armadilha do CAP

### Batch ou streaming?

`design.batch-vs-streaming` · 10 min · 0 exemplos

Os critérios para escolher, o meio-termo do micro-batch e como reconciliar os dois mundos.

**Leve para a entrevista:**

- A freshness exigida decide, não a moda.
- Micro-batch resolve a maioria dos "tempo real" com menos complexidade.
- Streaming para lakehouse permite reusar o código em backfills.
- Dinheiro pede reconciliação batch mesmo com streaming.

**Pratique:** `design.ride-metrics-streaming`, `design.ad-click-aggregation`

**Referências:**

1. [Designing Data-Intensive Applications](https://dataintensive.net/) — Martin Kleppmann. Designing Data-Intensive Applications, 1ª ed., caps. 10 (Batch Processing) e 11 (Stream Processing)
2. [The Dataflow Model](https://www.vldb.org/pvldb/vol8/p1792-Akidau.pdf) — Tyler Akidau et al. (VLDB 2015). Correção, latência e custo como eixos de decisão
3. [Streaming Systems](https://www.amazon.com/Streaming-Systems-Where-Large-Scale-Processing/dp/1491983876) — Tyler Akidau, Slava Chernyak, Reuven Lax. Cap. 1: Streaming 101
4. [Turning the database inside-out](https://martin.kleppmann.com/2015/03/04/turning-the-database-inside-out.html) — Martin Kleppmann. O log unificando batch e streaming

### Confiabilidade de pipelines

`design.reliability` · 11 min · 1 exemplos

Idempotência, retries, DLQ, backpressure, observabilidade e SLOs, e como falar de falhas com confiança.

**Leve para a entrevista:**

- Para cada componente, diga como falha e como se recupera.
- Idempotência, retry com backoff, DLQ e checkpoints são o kit básico.
- Alerte por sintoma (freshness, volume) com runbook.
- Defina SLOs medidos por SLIs.

**Pratique:** `design.data-quality-platform`, `design.llm-document-pipeline`, `etl.retry-backoff`

**Referências:**

1. [Site Reliability Engineering: Service Level Objectives](https://sre.google/sre-book/service-level-objectives/) — Chris Jones, John Wilkes, Niall Murphy, Cody Smith (Google). SLI, SLO e SLA
2. [Site Reliability Engineering: Monitoring Distributed Systems](https://sre.google/sre-book/monitoring-distributed-systems/) — Rob Ewaschuk (Google). Alertas por sintoma e sinais de ouro
3. [Site Reliability Engineering: Handling Overload](https://sre.google/sre-book/handling-overload/) — Alejandro Forero Cuervo (Google). Proteção contra sobrecarga e backpressure
4. [Timeouts, retries, and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/) — Marc Brooker (Amazon Builders' Library). Timeouts, retries e jitter
5. [Making retries safe with idempotent APIs](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-apis/) — Malcolm Featonby (Amazon Builders' Library). Retries seguros com idempotência

### O cardápio de componentes

`design.platform-components` · 11 min · 0 exemplos

Para que serve cada peça comum de uma plataforma de dados e quando ela entra no seu desenho.

**Leve para a entrevista:**

- Nomeie a função da caixa antes da ferramenta.
- Kafka desacopla e absorve picos; Spark e Flink processam; dbt transforma no warehouse.
- Key-value para servir; OLAP de tempo real para dashboards de eventos recentes.
- Catálogo, lineage e qualidade fazem parte do desenho, não são extra.

**Pratique:** `design.cdc-to-lakehouse`, `design.feature-store`, `design.data-quality-platform`, `design.airbnb-lakehouse`

**Referências:**

1. [Fundamentals of Data Engineering](https://www.amazon.com/Fundamentals-Data-Engineering-Robust-Systems/dp/1098108302) — Joe Reis, Matt Housley. O ciclo de vida da engenharia de dados e suas ferramentas
2. [Designing Data-Intensive Applications](https://dataintensive.net/) — Martin Kleppmann. Designing Data-Intensive Applications, 1ª ed., cap. 12: combinando sistemas especializados
3. [Real-time machine learning: challenges and solutions](https://huyenchip.com/2022/01/02/real-time-machine-learning-challenges-and-solutions.html) — Chip Huyen (2022). Feature stores e ML em tempo real
4. [Data Mesh Principles and Logical Architecture](https://martinfowler.com/articles/data-mesh-principles.html) — Zhamak Dehghani (martinfowler.com, 2020). Plataforma de dados e responsabilidade por domínio
5. [Lakehouse: A New Generation of Open Platforms](https://www.cidrdb.org/cidr2021/papers/cidr2021_paper17.pdf) — Michael Armbrust, Ali Ghodsi, Reynold Xin, Matei Zaharia (CIDR 2021). A camada de armazenamento aberta que liga os componentes

### Formatos de tabela: Delta, Iceberg e Hudi

`design.table-formats` · 12 min · 2 exemplos

Como um formato de tabela transforma arquivos Parquet num banco com transações, e o que muda entre Delta, Iceberg e Hudi.

**Leve para a entrevista:**

- Formato de tabela = arquivos imutáveis + metadados versionados publicados de forma atômica.
- Time travel, isolamento e concorrência otimista saem do mesmo log de versões.
- Copy-on-write favorece leitura; merge-on-read favorece escrita e precisa de compactação.
- Compactação e expiração de versões são parte do design, não um detalhe operacional.
- Escolha pelo ecossistema de motores, catálogo e padrão de escrita, não pela marca.

**Pratique:** `design.warehouse-migration`, `design.airbnb-lakehouse`, `design.cdc-to-lakehouse`, `spark.delta-merge`, `spark.delta-scd2-merge`

**Referências:**

1. [Delta Lake transaction protocol (PROTOCOL.md)](https://github.com/delta-io/delta/blob/master/PROTOCOL.md) — Delta Lake project. Seções Actions (add/remove), Checkpoints e Deletion Vectors.
2. [Apache Iceberg: especificação da tabela](https://iceberg.apache.org/spec/) — Apache Iceberg. Overview e as seções Snapshots, Manifests e Row-level deletes.
3. [Apache Hudi: table and query types](https://hudi.apache.org/docs/table_types/) — Apache Software Foundation. Table Types: quando usar Copy on Write e quando usar Merge on Read, e os tipos de consulta de cada um.
4. [Apache Iceberg: maintenance](https://iceberg.apache.org/docs/latest/maintenance/) — Apache Software Foundation. Expire snapshots, delete orphan files, compact data files e rewrite manifests.
5. [Delta Lake: High-Performance ACID Table Storage over Cloud Object Stores](https://www.vldb.org/pvldb/vol13/p3411-armbrust.pdf) — Michael Armbrust et al. (VLDB 2020). Seção 3 (log de transações) e seção 4 (recursos que ele habilita).
6. [Apache Iceberg: Spark procedures](https://iceberg.apache.org/docs/latest/spark-procedures/) — Apache Software Foundation. Procedures snapshot, migrate e add_files: migrar uma tabela Hive sem copiar os dados.

### Privacidade e exclusão de dados (LGPD e GDPR)

`design.privacy-deletion` · 11 min · 2 exemplos

Como apagar um usuário de verdade num ecossistema de dados, com prazo legal, prova de exclusão e sem quebrar os pipelines.

**Leve para a entrevista:**

- Exclusão começa por um inventário de PII com a chave do titular em cada tabela.
- Separe PII do analítico com pseudônimos; apagar o mapeamento ou a chave desliga o histórico.
- No lakehouse, DELETE sem expirar versões (VACUUM, expire_snapshots) deixa o dado no disco.
- Backups precisam de retenção menor que o prazo, crypto-shredding ou reaplicação das exclusões.
- Guarde prova de exclusão por sistema e verifique que o dado não volta em backfills.

**Pratique:** `design.gdpr-deletion`, `design.cdc-to-lakehouse`

**Referências:**

1. [Lei Geral de Proteção de Dados (Lei nº 13.709/2018, L13709)](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm) — Presidência da República (Brasil). Art. 16 (eliminação após o tratamento e exceções) e art. 18, inciso VI (direito à eliminação).
2. [GDPR Art. 17: right to erasure (right to be forgotten)](https://gdpr-info.eu/art-17-gdpr/) — União Europeia (Regulamento 2016/679). Parágrafo 1 (quando o apagamento é obrigatório) e parágrafo 3 (exceções).
3. [Prepare your data for GDPR compliance](https://docs.databricks.com/aws/en/ldp/gdpr) — Databricks. O fluxo completo: DELETE, tabelas derivadas e VACUUM.
4. [Delta Lake: table utility commands (VACUUM, history)](https://docs.delta.io/delta-utility/) — Delta Lake project. Seção Remove files no longer referenced by a Delta table (VACUUM) e o período de retenção.
5. [Delta Lake: deletion vectors](https://docs.delta.io/delta-deletion-vectors/) — Delta Lake project. Como deletion vectors marcam linhas e quando os arquivos são reescritos.
6. [Apache Kafka design: log compaction](https://kafka.apache.org/43/design/design/) — Apache Software Foundation. Seção Log Compaction: tombstones por chave e o que um consumidor atrasado ainda vê.
7. [Right to erasure (UK GDPR guidance)](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/individual-rights/individual-rights/right-to-erasure/) — Information Commissioner's Office (UK). As partes sobre backups e sobre quando o pedido pode ser recusado.

### Experimentos A/B e métricas confiáveis

`design.experimentation` · 12 min · 2 exemplos

O que um engenheiro de dados precisa garantir numa plataforma de experimentos, de logging de exposição a SRM e CUPED.

**Leve para a entrevista:**

- Atribuição determinística e log de exposição são responsabilidade da engenharia de dados.
- Uma camada de métricas garante que scorecard e dashboards usem a mesma definição.
- SRM é um alarme de qualidade de dados: com SRM, o resultado não vale.
- CUPED precisa da métrica pré-experimento por unidade, com o mesmo grão.
- Randomize numa unidade que evite interferência entre variantes.

**Pratique:** `design.experimentation-platform`, `design.metrics-layer`, `sql.platform-funnel`, `sql.new-user-retention`

**Referências:**

1. [Trustworthy Online Controlled Experiments (A Practical Guide to A/B Testing)](https://experimentguide.com/) — Ron Kohavi, Diane Tang, Ya Xu (Cambridge University Press, 2020). Os capítulos sobre sample ratio mismatch e guardrails de confiança, e sobre estimativa de variância e sensibilidade.
2. [Diagnosing Sample Ratio Mismatch in Online Controlled Experiments](https://www.microsoft.com/en-us/research/publication/diagnosing-sample-ratio-mismatch-in-online-controlled-experiments-a-taxonomy-and-rules-of-thumb-for-practitioners/) — Aleksander Fabijan et al. (KDD 2019, Microsoft Research). A taxonomia de causas de SRM e as regras práticas no fim do artigo.
3. [Diagnosing Sample Ratio Mismatch in A/B Testing](https://www.microsoft.com/en-us/research/articles/diagnosing-sample-ratio-mismatch-in-a-b-testing/) — Microsoft Research (ExP). O artigo curto inteiro: SRM como trava antes de ler qualquer resultado.
4. [Improving the Sensitivity of Online Controlled Experiments by Utilizing Pre-Experiment Data (CUPED)](https://exp-platform.com/Documents/2013-02-CUPED-ImprovingSensitivityOfControlledExperiments.pdf) — Alex Deng, Ya Xu, Ron Kohavi, Toby Walker (WSDM 2013). A apresentação do método (covariável pré-experimento como control variate) e a discussão de qual covariável escolher.
5. [dbt Semantic Layer](https://docs.getdbt.com/docs/use-dbt-semantic-layer/dbt-sl) — dbt Labs. Como semantic models e métricas são definidos uma vez e reutilizados.

### Custo de pipelines: para onde vai o dinheiro

`design.pipeline-cost` · 10 min · 1 exemplos

Como estimar, atribuir e reduzir o custo de um pipeline de dados, e como falar disso numa entrevista.

**Leve para a entrevista:**

- Custo vem de computação, bytes lidos, armazenamento e transferência.
- Atribua custo por time e pipeline antes de otimizar (showback/chargeback).
- Processar menos (incremental, partição, colunas) rende mais que qualquer ajuste fino.
- Leve para a entrevista o antes e o depois em números.

**Pratique:** `design.warehouse-migration`, `beh.frugality-cloud-cost`, `spark.partitioned-write`, `etl.idempotent-partition`

**Referências:**

1. [AWS Well-Architected Framework: Cost Optimization Pillar](https://docs.aws.amazon.com/wellarchitected/latest/cost-optimization-pillar/welcome.html) — Amazon Web Services. Design principles e as seções Expenditure and usage awareness e Cost-effective resources.
2. [BigQuery: estimate and control costs](https://docs.cloud.google.com/bigquery/docs/best-practices-costs) — Google Cloud. As recomendações para consultas: ler só as colunas necessárias, partições, clustering e estimar o custo antes de rodar.
3. [Best practices for cost optimization](https://docs.databricks.com/aws/en/lakehouse-architecture/cost-optimization/best-practices) — Databricks. Choose optimal resources, dynamically allocate resources e monitor and control cost.
4. [FinOps Framework](https://www.finops.org/framework/) — FinOps Foundation. As fases Inform, Optimize e Operate e os domínios do framework.


## Comportamental

### STAR sem enrolação

`behavioral.star-method` · 9 min · 0 exemplos

Como estruturar uma história de 2 minutos que responde a pergunta, mostra o seu papel e termina com números.

**Leve para a entrevista:**

- Metade do tempo na ação; situação curta.
- Fale 'eu' para o que foi seu.
- Termine com números e um aprendizado.
- 2 a 3 minutos, treinado em voz alta.

**Pratique:** `beh.ownership-pipeline-failure`, `beh.dive-deep-discrepancy`, `beh.impactful-project`

**Referências:**

1. [Interviewing at Amazon](https://www.amazon.jobs/content/en/how-we-hire/interviewing-at-amazon) — Amazon. O método STAR descrito pela própria Amazon
2. [Tech Interview Handbook: entrevista comportamental](https://www.techinterviewhandbook.org/behavioral-interview/) — Yangshun Tay (Tech Interview Handbook). Como estruturar e preparar respostas
3. [The 30 most common behavioral interview questions](https://www.techinterviewhandbook.org/behavioral-interview-questions/) — Yangshun Tay (Tech Interview Handbook). As perguntas mais comuns

### Leadership Principles da Amazon para DE

`behavioral.amazon-lps` · 11 min · 0 exemplos

Os princípios que mais aparecem para engenheiros de dados, o que cada um quer ouvir e que história usar.

**Leve para a entrevista:**

- Cada entrevistador avalia alguns LPs; tenha histórias para os principais.
- Uma boa história cobre dois ou três princípios.
- Erros e conflitos reais valem mais que histórias perfeitas.

**Pratique:** `beh.customer-obsession`, `beh.ownership-pipeline-failure`, `beh.dive-deep-discrepancy`, `beh.bias-for-action`, `beh.disagree-and-commit`, `beh.frugality-cloud-cost`, `beh.earn-trust-mistake`

**Referências:**

1. [Amazon: Leadership Principles](https://www.amazon.jobs/content/en/our-workplace/leadership-principles) — Amazon. Texto oficial dos Leadership Principles
2. [Interviewing at Amazon](https://www.amazon.jobs/content/en/how-we-hire/interviewing-at-amazon) — Amazon. Como os princípios entram no loop
3. [Tech Interview Handbook: entrevista comportamental](https://www.techinterviewhandbook.org/behavioral-interview/) — Yangshun Tay (Tech Interview Handbook). Preparação de histórias por competência

### Seu banco de histórias

`behavioral.story-bank` · 9 min · 0 exemplos

Como montar 6 a 8 histórias reutilizáveis que cobrem quase todas as perguntas comportamentais.

**Leve para a entrevista:**

- 6 a 8 histórias cobrem quase todas as perguntas.
- Monte a matriz história x pergunta e tenha dois candidatos por pergunta.
- Anote números, a decisão difícil e o que faria diferente.
- Treine em voz alta, em inglês, com tempo.

**Pratique:** `beh.impactful-project`, `beh.conflict-teammate-stakeholder`, `beh.earn-trust-mistake`, `beh.learn-new-technology-fast`, `beh.invent-and-simplify`

**Referências:**

1. [The 30 most common behavioral interview questions](https://www.techinterviewhandbook.org/behavioral-interview-questions/) — Yangshun Tay (Tech Interview Handbook). Lista de perguntas para montar a matriz
2. [Tech Interview Handbook: entrevista comportamental](https://www.techinterviewhandbook.org/behavioral-interview/) — Yangshun Tay (Tech Interview Handbook). Como preparar e treinar as histórias
3. [Ace the Data Science Interview](https://www.acethedatascienceinterview.com/) — Nick Singh, Kevin Huo. Parte comportamental de entrevistas de dados

### Inglês para a entrevista

`behavioral.english-for-interviews` · 10 min · 0 exemplos

Frases prontas para esclarecer, pensar em voz alta, pedir tempo, discordar e fechar, mais vocabulário de DE.

**Leve para a entrevista:**

- Comece com perguntas de esclarecimento.
- Narre o raciocínio em frases curtas.
- Admitir e corrigir um erro com calma é bem visto.
- Feche com um resumo e o que faria com mais tempo.

**Pratique:** `beh.conflict-teammate-stakeholder`, `beh.disagree-and-commit`, `beh.learn-new-technology-fast`

**Referências:**

1. [Tech Interview Handbook: entrevista comportamental](https://www.techinterviewhandbook.org/behavioral-interview/) — Yangshun Tay (Tech Interview Handbook). Estrutura das respostas em inglês
2. [Exponent: guia de entrevista de data engineering](https://www.tryexponent.com/blog/data-engineering-interview) — Exponent. Como as rodadas de DE são conduzidas
3. [Interviewing at Amazon](https://www.amazon.jobs/content/en/how-we-hire/interviewing-at-amazon) — Amazon. O que a Amazon espera ouvir

### Comportamental na Meta e no Google

`behavioral.big-tech-signals` · 9 min · 0 exemplos

O que Meta e Google procuram nas perguntas comportamentais e como adaptar o banco de histórias que você montou para a Amazon.

**Leve para a entrevista:**

- Google avalia com entrevistas estruturadas e rubrica; liderança sem cargo e ambiguidade pesam.
- Meta procura impacto em números, ambiguidade, conflito, colaboração e crescimento.
- Para sênior, a história precisa ter alcance além do seu próprio código.
- Uma boa história cobre vários sinais; mude a ênfase conforme a pergunta.

**Pratique:** `beh.influence-without-authority`, `beh.ambiguous-requirements`, `beh.develop-others`, `beh.conflict-teammate-stakeholder`, `beh.think-big`

**Referências:**

1. [How we hire](https://www.google.com/about/careers/applications/how-we-hire/) — Google Careers. A seção sobre como avaliam candidatos e os atributos que procuram.
2. [How are interviews at Google different?](https://students.googleblog.com/2015/06/how-are-interviews-at-google-different.html) — Google Students Blog (2015). O post inteiro: entrevistas estruturadas e perguntas sobre situações reais.
3. [Get that job at Facebook](https://engineering.fb.com/2012/07/20/uncategorized/get-that-job-at-facebook/) — Engineering at Meta (2012). A parte sobre o que as entrevistas buscam além do código.
4. [Amazon: Leadership Principles](https://www.amazon.jobs/content/en/our-workplace/leadership-principles) — Amazon. Compare os 16 princípios com os sinais de Meta e Google para montar sua matriz de histórias.
5. [Tech Interview Handbook: entrevista comportamental](https://www.techinterviewhandbook.org/behavioral-interview/) — Yangshun Tay (Tech Interview Handbook). As listas de perguntas por empresa e a seção sobre como estruturar respostas.
