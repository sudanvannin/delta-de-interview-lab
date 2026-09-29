<!-- Arquivo gerado por `python -m studio.docs`. Edite o conteudo em studio/content e rode de novo. -->

# Catálogo de exercícios

154 exercícios em 9 trilhas. Os enunciados estão em inglês, como na entrevista, com tradução para português no app (botão PT). Cada exercício tem solução de referência, dicas e a explicação "Como pensar".


## SQL (40)

Window functions, CTEs, joins, coortes, sessionizacao. O filtro numero 1 de toda entrevista de DE.  
Fácil 9 · Médio 18 · Difícil 13

| Exercício | Nível | Motor | Empresas | Min | Assuntos |
|---|---|---|---|---|---|
| `sql.monthly-revenue`<br>Monthly revenue<br><sub>Receita mensal</sub> | Fácil | SQL (DuckDB) | Amazon | 10 | GROUP BY, date_trunc, fan-out |
| `sql.dup-emails`<br>Duplicate e-mails<br><sub>E-mails duplicados</sub> | Fácil | SQL (DuckDB) | Amazon, Google | 8 | data quality, GROUP BY, HAVING, string functions |
| `sql.customers-no-orders`<br>Customers who never ordered<br><sub>Clientes que nunca fizeram um pedido</sub> | Fácil | SQL (DuckDB) | Amazon, Google | 6 | anti-join, LEFT JOIN, NOT EXISTS |
| `sql.acceptance-rate`<br>Friend request acceptance rate<br><sub>Taxa de aceitação de solicitações de amizade</sub> | Fácil | SQL (DuckDB) | Meta | 8 | conditional aggregation, COUNT, division |
| `sql.ctr-by-ad`<br>Click-through rate by ad<br><sub>Taxa de cliques por anúncio</sub> | Fácil | SQL (DuckDB) | Meta, Google | 10 | FILTER, conditional aggregation, HAVING |
| `sql.channel-revenue-share`<br>Revenue share by channel<br><sub>Participação da receita por canal</sub> | Fácil | SQL (DuckDB) | Amazon, Uber | 12 | window functions, SUM OVER, percent of total, fan-out |
| `sql.platform-funnel`<br>Event funnel by platform<br><sub>Funil de eventos por plataforma</sub> | Fácil | SQL (DuckDB) | Meta, Google | 15 | funnel, self-join, conditional aggregation, conversion |
| `sql.trip-distance-buckets`<br>Trip distance histogram<br><sub>Histograma de distância das viagens</sub> | Fácil | SQL (DuckDB) | Uber | 10 | histogram, CASE, conditional aggregation, bucketing |
| `sql.above-company-average`<br>Employees above company average<br><sub>Funcionários acima da média da empresa</sub> | Fácil | SQL (DuckDB) | Google, Amazon | 10 | scalar aggregate, LEFT JOIN, company average |
| `sql.second-salary`<br>Second highest salary per department<br><sub>Segundo maior salário por departamento</sub> | Médio | SQL (DuckDB) | Google, Amazon | 12 | DENSE_RANK, LEFT JOIN, NULL handling |
| `sql.top3-products`<br>Top 3 products per category<br><sub>3 principais produtos por categoria</sub> | Médio | SQL (DuckDB) | Amazon | 12 | window functions, DENSE_RANK, top-N per group |
| `sql.dau-rolling`<br>DAU with 7-day rolling average<br><sub>DAU com média móvel de 7 dias</sub> | Médio | SQL (DuckDB) | Meta | 15 | window frame, ROWS BETWEEN, metrics |
| `sql.cancel-rate-city`<br>Cancellation rate by city<br><sub>Taxa de cancelamento por cidade</sub> | Médio | SQL (DuckDB) | Uber | 10 | conditional aggregation, AVG with NULLs |
| `sql.fare-percentiles`<br>Median and p90 fare by city<br><sub>Tarifa mediana e p90 por cidade</sub> | Médio | SQL (DuckDB) | Uber, Netflix | 8 | percentile_cont, ordered-set aggregates |
| `sql.crossed-1000`<br>When did each customer cross $1,000?<br><sub>Quando cada cliente ultrapassou $1,000?</sub> | Médio | SQL (DuckDB) | Amazon | 15 | running total, window frame, first row per group |
| `sql.yoy-bookings`<br>Year-over-year bookings<br><sub>Reservas ano a ano</sub> | Médio | SQL (DuckDB) | Airbnb | 10 | conditional aggregation, YoY, pivot |
| `sql.top-host-ratings`<br>Best rated hosts<br><sub>Hosts mais bem avaliados</sub> | Médio | SQL (DuckDB) | Airbnb | 10 | multi-join, HAVING, grain |
| `sql.genre-top-title`<br>Top title per genre and its share<br><sub>Título principal por gênero e sua participação</sub> | Médio | SQL (DuckDB) | Netflix | 15 | window over aggregate, share of total |
| `sql.movie-completion`<br>Movie completion rate by genre<br><sub>Taxa de conclusão de filmes por gênero</sub> | Médio | SQL (DuckDB) | Netflix | 10 | conditional aggregation, ratios |
| `sql.cross-platform`<br>Mobile-only cross-platform users<br><sub>Usuários multiplataforma apenas no mobile</sub> | Médio | SQL (DuckDB) | Meta | 8 | HAVING, set logic |
| `sql.monthly-trip-growth`<br>Month-over-month trip revenue<br><sub>Receita de viagens mês a mês</sub> | Médio | SQL (DuckDB) | Uber | 15 | LAG, monthly metrics, growth rate, date_trunc |
| `sql.first-latest-order-channel`<br>First and latest order channel<br><sub>Canal do primeiro e do último pedido</sub> | Médio | SQL (DuckDB) | Amazon | 18 | FIRST_VALUE, LAST_VALUE, window frame, tie-breaking |
| `sql.median-order-gap`<br>Median time between orders<br><sub>Tempo mediano entre pedidos</sub> | Médio | SQL (DuckDB) | Amazon, Google | 18 | LAG, median, percentile_cont, date arithmetic |
| `sql.activity-drop`<br>Users whose activity dropped<br><sub>Usuários cuja atividade caiu</sub> | Médio | SQL (DuckDB) | Meta | 15 | conditional aggregation, COUNT DISTINCT, churn signal, date ranges |
| `sql.top-listings-by-city`<br>Top listings per city with ties<br><sub>Principais anúncios por cidade, com empates</sub> | Médio | SQL (DuckDB) | Airbnb | 15 | RANK, top-N per group, ties, aggregation |
| `sql.reaction-pivot`<br>Pivot reactions by post type<br><sub>Pivot de reações por tipo de publicação</sub> | Médio | SQL (DuckDB) | Meta | 12 | pivot, FILTER, conditional aggregation, percentages |
| `sql.cumulative-new-users`<br>Cumulative distinct users by day<br><sub>Usuários distintos acumulados por dia</sub> | Médio | SQL (DuckDB) | Meta, Google | 18 | running distinct, calendar, window SUM, first occurrence |
| `sql.new-user-retention`<br>D1 and D7 retention of new users<br><sub>Retenção D1 e D7 de novos usuários</sub> | Difícil | SQL (DuckDB) | Meta | 20 | retention, cohorts, LEFT JOIN, date arithmetic |
| `sql.cohort-matrix`<br>Monthly cohort retention matrix<br><sub>Matriz mensal de retenção por coorte</sub> | Difícil | SQL (DuckDB) | Amazon, Airbnb | 20 | cohorts, date_diff, pivot |
| `sql.sessionize`<br>Sessionize clickstream<br><sub>Criar sessões no clickstream</sub> | Difícil | SQL (DuckDB) | Meta, Netflix | 20 | LAG, gaps and islands, running sum |
| `sql.consecutive-days`<br>Customers with 3+ consecutive order days<br><sub>Clientes com 3+ dias consecutivos de pedidos</sub> | Difícil | SQL (DuckDB) | Amazon | 20 | gaps and islands, ROW_NUMBER, date arithmetic |
| `sql.org-headcount`<br>Total headcount under each manager<br><sub>Total de subordinados de cada gestor</sub> | Difícil | SQL (DuckDB) | Google, Amazon | 20 | recursive CTE, hierarchy |
| `sql.max-concurrent-trips`<br>Peak concurrent trips<br><sub>Pico de viagens simultâneas</sub> | Difícil | SQL (DuckDB) | Uber | 20 | event sweep, running sum, intervals |
| `sql.occupancy`<br>June occupancy rate by city<br><sub>Taxa de ocupação de junho por cidade</sub> | Difícil | SQL (DuckDB) | Airbnb | 20 | interval overlap, GREATEST/LEAST, denominators |
| `sql.mutual-friends`<br>People you may know<br><sub>Pessoas que você talvez conheça</sub> | Difícil | SQL (DuckDB) | Meta | 20 | graph, self-join, UNION ALL, top-N |
| `sql.order-date-gaps`<br>Days with no orders<br><sub>Dias sem pedidos</sub> | Difícil | SQL (DuckDB) | Amazon | 18 | generate_series, calendar, anti-join, gaps |
| `sql.booking-overlap-pairs`<br>Cancelled bookings overlapping confirmed stays<br><sub>Reservas canceladas sobrepostas a estadias confirmadas</sub> | Difícil | SQL (DuckDB) | Airbnb | 20 | self-join, interval overlap, GREATEST, LEAST |
| `sql.power-user-streaks`<br>Power users and activity streaks<br><sub>Power users e sequências de atividade</sub> | Difícil | SQL (DuckDB) | Meta | 22 | gaps and islands, ROW_NUMBER, DAU, power users |
| `sql.latest-order-status`<br>Latest status per order<br><sub>Status mais recente por pedido</sub> | Difícil | SQL (DuckDB) | Amazon | 18 | deduplication, ROW_NUMBER, latest record, tie-breaking |
| `sql.ad-last-touch`<br>Last impression before a click<br><sub>Última impressão antes de um clique</sub> | Difícil | SQL (DuckDB) | Meta, Google | 22 | attribution, ASOF join, ROW_NUMBER, time window |

## Python (23)

Manipulacao de dados sem pandas, estilo phone screen da Meta/Amazon.  
Fácil 7 · Médio 13 · Difícil 3

| Exercício | Nível | Motor | Empresas | Min | Assuntos |
|---|---|---|---|---|---|
| `py.dau`<br>Daily active users from raw events<br><sub>Usuários ativos diariamente a partir de eventos brutos</sub> | Fácil | Python | Meta | 8 | dict, set, grouping |
| `py.top-k-words`<br>Top K words<br><sub>Top K palavras</sub> | Fácil | Python | Amazon, Google | 8 | Counter, sorting, regex |
| `py.dedupe-latest`<br>Keep the latest record per key<br><sub>Manter o registro mais recente por chave</sub> | Fácil | Python | Amazon, Uber | 8 | deduplication, CDC |
| `py.revenue-join`<br>Join and aggregate without pandas<br><sub>Fazer join e agregação sem pandas</sub> | Fácil | Python | Amazon, Meta | 10 | hash join, aggregation |
| `py.group-incidents`<br>Group consecutive log lines into incidents<br><sub>Agrupar linhas consecutivas de log em incidentes</sub> | Fácil | Python | Amazon, Meta, Netflix | 12 | sorting, log processing, sessionization, grouping |
| `py.week-over-week-change`<br>Compute weekly change from daily records<br><sub>Calcular a variação semanal a partir de registros diários</sub> | Fácil | Python | Meta, Amazon, Netflix | 12 | dates, aggregation, time series, missing data |
| `py.schema-diff`<br>Detect schema changes<br><sub>Detectar mudanças de schema</sub> | Fácil | Python | Airbnb, Amazon, Databricks | 10 | schema evolution, data quality, dictionaries |
| `py.merge-intervals`<br>Merge overlapping intervals<br><sub>Mesclar intervalos sobrepostos</sub> | Médio | Python | Google, Meta | 12 | sorting, intervals |
| `py.sessionize`<br>Sessionize events<br><sub>Criar sessões a partir de eventos</sub> | Médio | Python | Meta, Netflix | 15 | grouping, sorting, gaps |
| `py.flatten-json`<br>Flatten nested JSON<br><sub>Achatar JSON aninhado</sub> | Médio | Python | Amazon, Airbnb | 15 | recursion, JSON, semi-structured |
| `py.parse-logs`<br>Summarize access logs<br><sub>Resumir logs de acesso</sub> | Médio | Python | Amazon, Netflix | 20 | parsing, validation, percentiles |
| `py.validate-schema`<br>Validate records against a schema<br><sub>Validar registros conforme um schema</sub> | Médio | Python | Airbnb, Amazon | 15 | data quality, isinstance, validation |
| `py.rate-limiter`<br>Sliding window rate limiter<br><sub>Rate limiter de janela deslizante</sub> | Médio | Python | Uber, Netflix | 15 | deque, class design, streaming |
| `py.mapreduce`<br>Word count, MapReduce style<br><sub>Contagem de palavras no estilo MapReduce</sub> | Médio | Python | Google, Databricks | 15 | MapReduce, shuffle, Spark concepts |
| `py.friend-recs`<br>Friend recommendations<br><sub>Recomendações de amizade</sub> | Médio | Python | Meta, LinkedIn | 15 | graph, adjacency list, ranking |
| `py.lru-cache`<br>Build an LRU API lookup cache<br><sub>Criar um cache LRU para consultas de API</sub> | Médio | Python | Amazon, Meta, Uber | 20 | class design, caching, hash map, linked list |
| `py.top-k-frequent`<br>Top K frequent items from a stream<br><sub>Top K itens mais frequentes de um stream</sub> | Médio | Python | Google, Amazon, Databricks | 15 | heapq, streaming, frequency counting, ranking |
| `py.parse-csv-lines`<br>Parse CSV lines and report bad rows<br><sub>Analisar linhas CSV e reportar linhas inválidas</sub> | Médio | Python | Amazon, Airbnb, Databricks | 18 | parsing, state machine, data quality, CSV |
| `py.event-windows`<br>Count events in tumbling and sliding windows<br><sub>Contar eventos em janelas tumbling e sliding</sub> | Médio | Python | Uber, Meta, Databricks | 20 | windowing, streaming, aggregation, event time |
| `py.reconcile-datasets`<br>Reconcile two datasets by key<br><sub>Reconciliar dois datasets por chave</sub> | Médio | Python | Amazon, Airbnb, Uber | 18 | full outer join, reconciliation, data quality, hash map |
| `py.running-median`<br>Running median of a stream<br><sub>Mediana acumulada de um stream</sub> | Difícil | Python | Google, Amazon | 20 | heapq, streaming, two heaps |
| `py.merge-join-iterators`<br>Merge join two sorted iterators<br><sub>Merge join de dois iteradores ordenados</sub> | Difícil | Python | Amazon, Google, Databricks | 25 | merge join, iterators, streaming, duplicate keys |
| `py.topological-sort`<br>Topologically sort pipeline tasks<br><sub>Ordenar tarefas de pipeline topologicamente</sub> | Difícil | Python | Amazon, Google, Databricks | 22 | DAG, heapq, cycle detection, orchestration |

## Spark (20)

PySpark DataFrame API, windows, joins, planos fisicos, Delta. Roda num Spark local de verdade.  
Fácil 4 · Médio 12 · Difícil 4

| Exercício | Nível | Motor | Empresas | Min | Assuntos |
|---|---|---|---|---|---|
| `spark.revenue-by-category`<br>Revenue by category (DataFrame API)<br><sub>Receita por categoria (API de DataFrame)</sub> | Fácil | PySpark | Amazon, Databricks | 10 | groupBy, agg, join, countDistinct |
| `spark.sql-median`<br>Spark SQL over temp views<br><sub>Spark SQL sobre temp views</sub> | Fácil | PySpark | Databricks, Netflix | 8 | spark.sql, temp views, median |
| `spark.approx-distinct-platform`<br>Approximate distinct users by platform<br><sub>Usuários distintos aproximados por plataforma</sub> | Fácil | PySpark | Meta, Databricks | 10 | approx_count_distinct, HyperLogLog, aggregation |
| `spark.reactions-post-type`<br>Reaction coverage by post type<br><sub>Cobertura de reações por tipo de post</sub> | Fácil | PySpark | Meta, Airbnb | 12 | explode, pivot, collect_set, many-to-many |
| `spark.top-drivers`<br>Top 3 drivers per city (Window)<br><sub>Top 3 motoristas por cidade (Window)</sub> | Médio | PySpark | Uber | 12 | Window, row_number, top-N |
| `spark.sessionize`<br>Sessionize clickstream (lag + running sum)<br><sub>Criar sessões no clickstream (lag + soma acumulada)</sub> | Médio | PySpark | Meta, Netflix | 20 | Window, lag, sessionization |
| `spark.dedupe-payments`<br>Deduplicate an at-least-once feed<br><sub>Deduplicar um feed at-least-once</sub> | Médio | PySpark | Amazon, Uber | 12 | dedupe, Window, row_number |
| `spark.broadcast-join`<br>Force a broadcast join<br><sub>Forçar um broadcast join</sub> | Médio | PySpark | Databricks, Netflix | 12 | broadcast, join strategies, explain |
| `spark.avoid-udf`<br>Replace a Python UDF with built-ins<br><sub>Substituir uma Python UDF por funções built-in</sub> | Médio | PySpark | Databricks, Meta | 12 | UDF, performance, built-in functions |
| `spark.pivot-vehicles`<br>Pivot trips by vehicle type<br><sub>Fazer pivot das viagens por tipo de veículo</sub> | Médio | PySpark | Uber | 12 | pivot, join, na.fill |
| `spark.amenity-arrays`<br>Arrays and collections<br><sub>Arrays e coleções</sub> | Médio | PySpark | Airbnb | 12 | collect_set, array functions |
| `spark.parse-json`<br>Parse and explode nested JSON<br><sub>Analisar e explodir JSON aninhado</sub> | Médio | PySpark | Airbnb, Uber | 15 | from_json, explode, semi-structured, corrupt records |
| `spark.partitioned-write`<br>Write a partitioned dataset<br><sub>Escrever um dataset particionado</sub> | Médio | PySpark | Databricks, Amazon | 12 | partitionBy, write modes, Parquet |
| `spark.event-time-tumbling-10m`<br>Event-time tumbling windows<br><sub>Janelas tumbling no event time</sub> | Médio | PySpark | Meta, Uber, Netflix | 15 | window, event time, tumbling window, batch |
| `spark.cache-reused-aggregates`<br>Cache a reused filtered DataFrame<br><sub>Fazer cache de um DataFrame filtrado reutilizado</sub> | Médio | PySpark | Databricks, Netflix | 15 | cache, persist, storageLevel, reuse |
| `spark.repartition-five-by-city`<br>Repartition an output for parallelism<br><sub>Reparticionar uma saída para obter paralelismo</sub> | Médio | PySpark | Databricks, Amazon | 12 | repartition, coalesce, shuffle, partitions |
| `spark.rolling-7d`<br>7-day rolling revenue (rangeBetween)<br><sub>Receita móvel de 7 dias (rangeBetween)</sub> | Difícil | PySpark | Amazon, Netflix | 20 | Window, rangeBetween, time series |
| `spark.delta-merge`<br>Upsert into Delta with MERGE<br><sub>Fazer upsert no Delta com MERGE</sub> | Difícil | PySpark | Databricks, Airbnb | 20 | Delta Lake, MERGE, upsert, lakehouse |
| `spark.salted-city-join`<br>Salt a skewed city join<br><sub>Adicionar salt a um join de cidade com skew</sub> | Difícil | PySpark | Uber, Databricks | 22 | salting, skew, join, AQE |
| `spark.delta-scd2-merge`<br>Maintain a Delta SCD2 dimension with MERGE<br><sub>Manter uma dimensão Delta SCD2 com MERGE</sub> | Difícil | PySpark | Databricks, Airbnb | 25 | Delta Lake, MERGE, SCD2, slowly changing dimension |

## Streaming (8)

Structured Streaming: janelas, watermark, dados atrasados, dedupe e sinks idempotentes. Spark local.  
Fácil 2 · Médio 4 · Difícil 2

| Exercício | Nível | Motor | Empresas | Min | Assuntos |
|---|---|---|---|---|---|
| `streaming.file-to-delta`<br>Land valid events in Delta<br><sub>Grave eventos válidos no Delta</sub> | Fácil | PySpark | Amazon, Databricks | 15 | streaming, json, filter, delta lake |
| `streaming.enrich-users`<br>Enrich a stream with a user dimension<br><sub>Enriqueça um stream com uma dimensão de usuários</sub> | Fácil | PySpark | Meta, Amazon | 20 | streaming, join, aggregation, delta lake |
| `streaming.tumbling-counts`<br>Publish closed event-time windows<br><sub>Publique janelas de event time encerradas</sub> | Médio | PySpark | Netflix, Meta | 20 | streaming, window, watermark, event time |
| `streaming.late-data`<br>Prove that an expired event is dropped<br><sub>Comprove o descarte de um evento expirado</sub> | Médio | PySpark | Uber, Netflix | 25 | streaming, watermark, late arriving data, window |
| `streaming.deduplicate-events`<br>Deduplicate retries across micro-batches<br><sub>Remova reenvios duplicados entre micro-batches</sub> | Médio | PySpark | Meta, Airbnb | 20 | streaming, watermark, deduplication, idempotency |
| `streaming.checkpoint-restart`<br>Resume a file stream from its checkpoint<br><sub>Retome um stream de arquivos pelo checkpoint</sub> | Médio | PySpark | Amazon, Databricks | 25 | streaming, reliability, incremental loads, delta lake |
| `streaming.merge-upserts`<br>Make foreachBatch upserts replay-safe<br><sub>Torne upserts em foreachBatch seguros para replay</sub> | Difícil | PySpark | Databricks, Uber | 35 | streaming, merge, upsert, idempotency, delta lake |
| `streaming.session-windows`<br>Merge sessions across micro-batches<br><sub>Una sessões entre micro-batches</sub> | Difícil | PySpark | Netflix, Airbnb | 35 | streaming, sessionization, window, watermark |

## ETL / ELT (10)

Dedupe, MERGE, SCD2, CDC, idempotencia, cargas incrementais e qualidade de dados.  
Fácil 1 · Médio 7 · Difícil 2

| Exercício | Nível | Motor | Empresas | Min | Assuntos |
|---|---|---|---|---|---|
| `etl.dedupe-payments`<br>Deduplicate payment events<br><sub>Deduplicar eventos de pagamento</sub> | Fácil | SQL (DuckDB) | Amazon, Uber | 12 | deduplication, window functions, late arriving data |
| `etl.merge-upsert`<br>Apply a product merge-upsert<br><sub>Aplicar um merge-upsert de produtos</sub> | Médio | SQL (DuckDB) | Amazon, Databricks | 18 | MERGE, upsert, soft delete |
| `etl.idempotent-partition`<br>Reload one daily partition idempotently<br><sub>Recarregar uma partição diária de forma idempotente</sub> | Médio | SQL (DuckDB) | Amazon, Uber, Netflix | 18 | idempotency, partition loads, aggregation |
| `etl.cdc-apply`<br>Apply a log-based CDC stream<br><sub>Aplicar um fluxo de CDC baseado em log</sub> | Médio | SQL (DuckDB) | Amazon, Uber, Databricks | 16 | CDC, latest state, tombstones |
| `etl.data-quality-report`<br>Build a data quality report<br><sub>Criar um relatório de qualidade de dados</sub> | Médio | SQL (DuckDB) | Amazon, Google, Databricks | 18 | data quality, rule metrics, NULL handling |
| `etl.incremental-watermark`<br>Load an incremental watermark batch<br><sub>Carregar um batch incremental com watermark</sub> | Médio | SQL (DuckDB) | Google, Amazon, Databricks | 20 | incremental loads, watermark, idempotency |
| `etl.retry-backoff`<br>Implement retry with exponential backoff<br><sub>Implementar retentativas com backoff exponencial</sub> | Médio | Python | Amazon, Google, Databricks | 15 | retries, exponential backoff, reliability |
| `etl.schema-drift`<br>Normalize records under schema drift<br><sub>Normalizar registros com schema drift</sub> | Médio | Python | Airbnb, Amazon, Databricks | 20 | schema drift, type casting, ingestion |
| `etl.scd2-customers`<br>Maintain a customer SCD Type 2 dimension<br><sub>Manter uma dimensão de clientes SCD Tipo 2</sub> | Difícil | SQL (DuckDB) | Amazon, Airbnb, Databricks | 25 | SCD Type 2, dimensions, surrogate keys |
| `etl.asof-fx`<br>Convert payments with an as-of FX join<br><sub>Converter pagamentos com um join as-of de câmbio</sub> | Difícil | SQL (DuckDB) | Amazon, Airbnb, Uber | 22 | ASOF JOIN, time validity, currency conversion |

## Modelagem (8)

Star schema, grao, fatos e dimensoes, bridge tables, armadilhas de fan-out.  
Fácil 0 · Médio 4 · Difícil 4

| Exercício | Nível | Motor | Empresas | Min | Assuntos |
|---|---|---|---|---|---|
| `model.fanout-trap`<br>Fix a fan-out revenue query<br><sub>Corrigir uma consulta de receita com fan-out</sub> | Médio | SQL (DuckDB) | Amazon, Airbnb, Google | 20 | fan-out, grain, pre-aggregation |
| `model.bridge-amenities`<br>Model a many-to-many amenity bridge<br><sub>Modelar uma tabela ponte muitos-para-muitos de comodidades</sub> | Médio | SQL (DuckDB) | Airbnb, Meta | 20 | bridge table, many-to-many, surrogate keys |
| `model.accumulating-snapshot`<br>Build an accumulating order snapshot<br><sub>Criar um snapshot acumulativo de pedidos</sub> | Médio | SQL (DuckDB) | Amazon, Uber | 20 | accumulating snapshot, lifecycle, conditional aggregation |
| `model.design-engagement`<br>Design a social engagement warehouse<br><sub>Projetar um warehouse de engajamento social</sub> | Médio | Texto | Meta, Google | 30 | star schema, engagement, SCD, aggregates |
| `model.star-bookings`<br>Build a booking star schema<br><sub>Criar um esquema estrela de reservas</sub> | Difícil | SQL (DuckDB) | Airbnb, Amazon, Meta | 30 | star schema, surrogate keys, snapshot date |
| `model.periodic-snapshot`<br>Build a daily inventory snapshot<br><sub>Criar um snapshot diário de inventário</sub> | Difícil | SQL (DuckDB) | Airbnb, Amazon | 30 | periodic snapshot, calendar, occupancy |
| `model.design-rides-marketplace`<br>Design an Uber marketplace model<br><sub>Projetar um modelo de marketplace da Uber</sub> | Difícil | Texto | Uber, Lyft | 45 | marketplace, lifecycle, SCD2, supply and demand |
| `model.airbnb-star-whiteboard`<br>Airbnb booking, search, and review star schema<br><sub>Esquema estrela de reservas, buscas e avaliações do Airbnb</sub> | Difícil | Texto | Airbnb, Amazon, Google | 60 | star schema, whiteboard, search funnel, reviews |

## AWS (13)

AWS para engenharia de dados: S3, Glue, Athena, Redshift, EMR, Kinesis, IAM e custo, sem precisar de conta.  
Fácil 2 · Médio 7 · Difícil 4

| Exercício | Nível | Motor | Empresas | Min | Assuntos |
|---|---|---|---|---|---|
| `aws.s3-partition-keys`<br>Build and prune hourly S3 partitions<br><sub>Criar e podar partições horárias no S3</sub> | Fácil | Python | Amazon, Airbnb | 20 | Amazon S3, partitions, date ranges |
| `aws.athena-cost`<br>Estimate Athena scan cost and layout savings<br><sub>Estimar custo do Athena e economia de layout</sub> | Fácil | Python | Amazon, Airbnb | 20 | Amazon Athena, cloud cost, parquet |
| `aws.kinesis-shard-sizing`<br>Size provisioned Kinesis shards<br><sub>Dimensionar shards provisionados do Kinesis</sub> | Médio | Python | Amazon, Netflix | 20 | Amazon Kinesis, streaming, fan-out |
| `aws.s3-lifecycle-plan`<br>Choose storage classes without early-deletion commitments<br><sub>Escolher classes de armazenamento considerando permanência mínima</sub> | Médio | Python | Amazon, Netflix | 25 | Amazon S3, lifecycle, cloud cost |
| `aws.glue-schema-merge`<br>Merge sampled JSON schemas and flag incompatible types<br><sub>Mesclar schemas de JSON e sinalizar tipos incompatíveis</sub> | Médio | Python | Amazon, Databricks | 35 | AWS Glue, schema evolution, recursion, json |
| `aws.cloudtrail-access-denied`<br>Detect rolling-hour CloudTrail denial bursts<br><sub>Detectar rajadas de negações do CloudTrail em uma hora móvel</sub> | Médio | SQL (DuckDB) | Amazon, Databricks | 30 | AWS CloudTrail, window functions, time window, tie-breaking |
| `aws.s3-access-hot-prefixes`<br>Measure S3 prefix request pressure and errors<br><sub>Medir pressão de requisições e erros por prefixo no S3</sub> | Médio | SQL (DuckDB) | Amazon, Netflix | 25 | Amazon S3, log processing, conditional aggregation, metrics |
| `aws.design-warehouse-choice`<br>Choose Redshift, Athena, and Spectrum for BI<br><sub>Escolher Redshift, Athena e Spectrum para BI</sub> | Médio | Texto | Amazon, Airbnb | 35 | Amazon Redshift, Amazon Athena, Amazon Redshift Spectrum, star schema, trade-offs, cloud cost |
| `aws.design-batch-platform`<br>Reliable nightly batch with Glue and EMR<br><sub>Batch noturno confiável com Glue e EMR</sub> | Médio | Texto | Amazon, Netflix, Databricks | 35 | AWS Glue, Amazon EMR, AWS Step Functions, Amazon MWAA, batch, backfill, orchestration |
| `aws.iam-policy-evaluator`<br>Evaluate simplified identity policies<br><sub>Avaliar políticas de identidade simplificadas</sub> | Difícil | Python | Amazon, Databricks | 35 | AWS IAM, set logic, regex |
| `aws.athena-partition-pruning`<br>Estimate scanned Glue partitions and Athena cost<br><sub>Estimar partições do Glue lidas e custo do Athena</sub> | Difícil | SQL (DuckDB) | Amazon, Airbnb, Databricks | 35 | Amazon Athena, AWS Glue, partitions, interval overlap, cloud cost |
| `aws.design-data-lake`<br>Governed retail lake on S3 and Iceberg<br><sub>Lake de varejo governado com S3 e Iceberg</sub> | Difícil | Texto | Amazon, Airbnb, Databricks | 45 | Amazon S3, AWS Glue, AWS Lake Formation, Amazon Athena, lakehouse, architecture |
| `aws.design-kinesis-pipeline`<br>Replayable clickstream with Kinesis and Flink<br><sub>Clickstream com replay usando Kinesis e Flink</sub> | Difícil | Texto | Amazon, Netflix, Uber | 45 | Amazon Kinesis, Amazon MSK, Amazon Data Firehose, Amazon Managed Service for Apache Flink, streaming, idempotency |

## System Design (14)

Pipelines batch e streaming, lakehouse, CDC, LLM pipelines. Com rubrica e resposta modelo.  
Fácil 0 · Médio 2 · Difícil 12

| Exercício | Nível | Motor | Empresas | Min | Assuntos |
|---|---|---|---|---|---|
| `design.metrics-layer`<br>Company-wide metrics and semantic layer<br><sub>Camada corporativa de métricas e semântica</sub> | Médio | Texto | Airbnb, Uber, Databricks | 40 | metrics, grain, dimensions, pre-aggregation, lineage |
| `design.batch-orchestration`<br>Operating two thousand daily dependent jobs<br><sub>Operação de dois mil jobs diários dependentes</sub> | Médio | Texto | Airbnb, Amazon, Google | 40 | orchestration, dag, retries, idempotency, backfill, ownership |
| `design.ad-click-aggregation`<br>Billing-grade real-time ad click aggregation<br><sub>Agregação de cliques em anúncios em tempo real com precisão para faturamento</sub> | Difícil | Texto | Meta, Google | 45 | streaming, ads, deduplication, accuracy |
| `design.ride-metrics-streaming`<br>Real-time ride supply, demand, and surge metrics<br><sub>Métricas em tempo real de oferta, demanda e tarifa dinâmica de corridas</sub> | Difícil | Texto | Uber | 45 | streaming, geospatial, windows, batch |
| `design.netflix-viewing-history`<br>Viewing history for playback and analytics<br><sub>Histórico de visualização para reprodução e análise</sub> | Difícil | Texto | Netflix | 45 | low-latency, event-sourcing, GDPR, streaming |
| `design.airbnb-lakehouse`<br>Booking and search-funnel lakehouse<br><sub>Lakehouse de reservas e funil de busca</sub> | Difícil | Texto | Airbnb | 45 | lakehouse, medallion, batch, backfill |
| `design.cdc-to-lakehouse`<br>CDC replication from Postgres to a lakehouse<br><sub>Replicação CDC do Postgres para um lakehouse</sub> | Difícil | Texto | Amazon, Databricks, Uber | 45 | CDC, Debezium, schema evolution, lakehouse |
| `design.llm-document-pipeline`<br>Reliable LLM document extraction pipeline<br><sub>Pipeline confiável de extração de documentos com LLM</sub> | Difícil | Texto | Google, Amazon, Databricks | 45 | LLM, orchestration, evaluation, human-in-the-loop |
| `design.data-quality-platform`<br>Data quality and observability platform<br><sub>Plataforma de qualidade de dados e observabilidade</sub> | Difícil | Texto | Databricks, Google, Amazon | 45 | data quality, observability, contracts, lineage |
| `design.feature-store`<br>Consistent offline and online feature store<br><sub>Feature store consistente entre offline e online</sub> | Difícil | Texto | Uber, Airbnb, Databricks | 45 | ML platform, feature store, point-in-time, serving |
| `design.experimentation-platform`<br>Trustworthy daily experimentation scorecards<br><sub>Scorecards diários confiáveis de experimentação</sub> | Difícil | Texto | Netflix, Uber, Airbnb, Microsoft | 45 | metrics, cohorts, data quality, point-in-time, batch |
| `design.clickstream-logging`<br>Governed mobile and web event logging<br><sub>Registro governado de eventos mobile e web</sub> | Difícil | Texto | Meta, Google, Amazon | 45 | ingestion, schema evolution, deduplication, sessionization, event time |
| `design.gdpr-deletion`<br>Auditable deletion across the data estate<br><sub>Exclusão auditável em todo o ambiente de dados</sub> | Difícil | Texto | Uber, Databricks, Amazon | 45 | gdpr, tombstones, lineage, retention, state machine |
| `design.warehouse-migration`<br>Zero-downtime warehouse migration to a cloud lakehouse<br><sub>Migração de warehouse para lakehouse na nuvem sem indisponibilidade</sub> | Difícil | Texto | Uber, Netflix, Airbnb | 45 | lakehouse, reconciliation, cloud cost, schema evolution, backfill |

## Comportamental (18)

Historias STAR para Leadership Principles da Amazon e perguntas de conflito/impacto da Meta.  
Fácil 0 · Médio 10 · Difícil 8

| Exercício | Nível | Motor | Empresas | Min | Assuntos |
|---|---|---|---|---|---|
| `beh.customer-obsession`<br>Tell me about a time you improved the customer experience<br><sub>Conte sobre uma vez em que você melhorou a experiência do cliente</sub> | Médio | Texto | Amazon, Meta, Airbnb | 5 | Customer Obsession, customer impact, prioritization |
| `beh.ownership-pipeline-failure`<br>Tell me about a time you took ownership of a pipeline failure<br><sub>Conte sobre uma vez em que você assumiu a responsabilidade por uma falha de pipeline</sub> | Médio | Texto | Amazon, Netflix, Databricks | 5 | Ownership, incident response, reliability |
| `beh.deliver-results-deadline`<br>Tell me about delivering a result under a tight deadline<br><sub>Conte sobre a entrega de um resultado com prazo apertado</sub> | Médio | Texto | Amazon, Meta, Netflix | 5 | Deliver Results, deadline, prioritization |
| `beh.earn-trust-mistake`<br>Tell me about a mistake you made<br><sub>Conte sobre um erro que você cometeu</sub> | Médio | Texto | Amazon, Google, Airbnb | 5 | Earn Trust, accountability, learning |
| `beh.frugality-cloud-cost`<br>Tell me about a time you reduced data infrastructure cost<br><sub>Conte sobre uma vez em que você reduziu o custo da infraestrutura de dados</sub> | Médio | Texto | Amazon, Databricks, Uber | 5 | Frugality, Spark, cloud cost |
| `beh.conflict-teammate-stakeholder`<br>Tell me about a conflict with a teammate or stakeholder<br><sub>Conte sobre um conflito com um colega ou uma parte interessada</sub> | Médio | Texto | Meta, Amazon, Google, Airbnb | 5 | conflict, communication, collaboration |
| `beh.learn-new-technology-fast`<br>Tell me about a time you learned something new quickly<br><sub>Conte sobre uma vez em que você aprendeu algo novo rapidamente</sub> | Médio | Texto | Google, Meta, Databricks, Netflix | 5 | learning, adaptability, technical depth |
| `beh.insist-highest-standards`<br>Tell me about a time you raised the quality bar when good enough was tempting<br><sub>Conte sobre uma vez em que voce elevou o padrao de qualidade quando o suficiente parecia tentador</sub> | Médio | Texto | Amazon, Google, Databricks | 15 | data quality, validation, reliability, reviews |
| `beh.develop-others`<br>Tell me about a time you helped another engineer grow<br><sub>Conte sobre uma vez em que voce ajudou outro engenheiro a crescer</sub> | Médio | Texto | Amazon, Meta, Google | 16 | leadership, learning, collaboration, technical depth |
| `beh.ambiguous-requirements`<br>Tell me about a time you delivered despite ambiguous requirements<br><sub>Conte sobre uma vez em que voce entregou apesar de requisitos ambiguos</sub> | Médio | Texto | Meta, Google, Netflix | 17 | adaptability, prioritization, metrics, validation |
| `beh.dive-deep-discrepancy`<br>Tell me about a time you debugged a data discrepancy<br><sub>Conte sobre uma vez em que você investigou uma divergência de dados</sub> | Difícil | Texto | Amazon, Google, Uber | 5 | Dive Deep, data quality, debugging |
| `beh.bias-for-action`<br>Tell me about a decision you made with incomplete data<br><sub>Conte sobre uma decisão que você tomou com dados incompletos</sub> | Difícil | Texto | Amazon, Airbnb, Uber | 5 | Bias for Action, incomplete data, risk |
| `beh.disagree-and-commit`<br>Tell me about a time you disagreed with a decision<br><sub>Conte sobre uma vez em que você discordou de uma decisão</sub> | Difícil | Texto | Amazon, Meta, Google | 5 | Disagree and Commit, influence, trade-offs |
| `beh.invent-and-simplify`<br>Tell me about a complex pipeline you simplified<br><sub>Conte sobre um pipeline complexo que você simplificou</sub> | Difícil | Texto | Amazon, Databricks, Netflix | 5 | Invent and Simplify, architecture, maintainability |
| `beh.impactful-project`<br>What was your most impactful data project<br><sub>Qual foi seu projeto de dados de maior impacto</sub> | Difícil | Texto | Meta, Amazon, Uber, Netflix | 5 | impact, metrics, leadership |
| `beh.influence-without-authority`<br>Tell me about a time you influenced another team without formal authority<br><sub>Conte sobre uma vez em que voce influenciou outro time sem autoridade formal</sub> | Difícil | Texto | Meta, Google, Airbnb | 18 | influence, contracts, schema evolution, collaboration |
| `beh.say-no-prioritize`<br>Tell me about a time you said no to a senior stakeholder to protect a critical deliverable<br><sub>Conte sobre uma vez em que voce disse nao a um stakeholder senior para proteger uma entrega critica</sub> | Difícil | Texto | Amazon, Meta, Uber | 18 | prioritization, trade-offs, deadline, reliability |
| `beh.think-big`<br>Tell me about a time you proposed and funded a bigger data-platform vision<br><sub>Conte sobre uma vez em que voce propôs e financiou uma visao maior para a plataforma de dados</sub> | Difícil | Texto | Amazon, Databricks, Netflix | 20 | architecture, impact, maintainability, leadership |

## Simulados

| Simulado | Empresa | Tempo | Itens |
|---|---|---|---|
| Meta DE tech screen | Meta | 50 min | `sql.acceptance-rate`<br>`sql.dau-rolling`<br>`sql.cross-platform`<br>`py.dau`<br>`py.top-k-words`<br>`py.sessionize` |
| Amazon DE loop (compacto) | Amazon | 90 min | `sql.top3-products`<br>`sql.crossed-1000`<br>`model.fanout-trap`<br>`etl.scd2-customers`<br>`beh.ownership-pipeline-failure` |
| Airbnb modeling round | Airbnb | 75 min | `model.airbnb-star-whiteboard`<br>`sql.occupancy` |
| Uber streaming + Spark | Uber | 90 min | `spark.top-drivers`<br>`spark.sessionize`<br>`sql.max-concurrent-trips`<br>`design.ride-metrics-streaming` |
| Netflix data platform | Netflix | 80 min | `design.netflix-viewing-history`<br>`spark.broadcast-join`<br>`sql.genre-top-title` |
| Google SQL deep dive | Google | 45 min | `sql.second-salary`<br>`sql.org-headcount`<br>`sql.consecutive-days` |
