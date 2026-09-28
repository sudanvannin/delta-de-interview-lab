<!-- Arquivo gerado por `python -m studio.docs`. Edite o conteudo em studio/content e rode de novo. -->

# Biblioteca

200 recursos curados, todos com o link testado (HTTP 200 e título conferido) antes de entrar. 188 são gratuitos. Os marcados como **essencial** são o mínimo recomendado.

| Tipo | Quantidade |
|---|---|
| Documentação | 99 |
| Guia | 30 |
| Artigo | 22 |
| Livro | 17 |
| Artigo científico | 12 |
| Prática | 7 |
| Curso | 5 |
| Vídeo | 4 |
| Ferramenta | 4 |

## Artigo científico

| Recurso | Autor | Trilhas | Por que ler |
|---|---|---|---|
| [Architecture of a Database System](https://dsf.berkeley.edu/papers/fntdb07-architecture.pdf) | Joseph Hellerstein, Michael Stonebraker, James Hamilton (2007) | SQL, System Design | Como um banco processa e otimiza uma query, escrito por três referências da área. |
| [Delta Lake: High-Performance ACID Table Storage over Cloud Object Stores](https://www.vldb.org/pvldb/vol13/p3411-armbrust.pdf) | Michael Armbrust et al. (VLDB 2020) | Spark, ETL / ELT, System Design | O transaction log do Delta explicado pelos criadores. |
| [Diagnosing Sample Ratio Mismatch in Online Controlled Experiments](https://www.microsoft.com/en-us/research/publication/diagnosing-sample-ratio-mismatch-in-online-controlled-experiments-a-taxonomy-and-rules-of-thumb-for-practitioners/) | Aleksander Fabijan et al. (KDD 2019, Microsoft Research) | System Design | Por que a proporção de usuários por variante sai errada (logging, redirecionamento, bots) e como detectar; é um problema de pipeline, não de estatística. |
| [Dremel: Interactive Analysis of Web-Scale Datasets](https://static.googleusercontent.com/media/research.google.com/en//pubs/archive/36632.pdf) | Sergey Melnik et al. (VLDB 2010) | System Design, Spark | O formato colunar aninhado que inspirou o Parquet e o BigQuery. |
| [Improving the Sensitivity of Online Controlled Experiments by Utilizing Pre-Experiment Data (CUPED)](https://exp-platform.com/Documents/2013-02-CUPED-ImprovingSensitivityOfControlledExperiments.pdf) | Alex Deng, Ya Xu, Ron Kohavi, Toby Walker (WSDM 2013) | System Design | O artigo do CUPED, a redução de variância com dados de antes do experimento que quase toda plataforma de A/B usa. |
| [Kafka: a Distributed Messaging System for Log Processing](https://www.microsoft.com/en-us/research/wp-content/uploads/2017/09/Kafka.pdf) | Jay Kreps, Neha Narkhede, Jun Rao (NetDB 2011) | Streaming | O artigo original do Kafka no LinkedIn: por que um log particionado. |
| [Lakehouse: A New Generation of Open Platforms](https://www.cidrdb.org/cidr2021/papers/cidr2021_paper17.pdf) **essencial** | Michael Armbrust, Ali Ghodsi, Reynold Xin, Matei Zaharia (CIDR 2021) | System Design, ETL / ELT | O argumento original do lakehouse contra a arquitetura lake + warehouse. |
| [MapReduce: Simplified Data Processing on Large Clusters](https://research.google/pubs/mapreduce-simplified-data-processing-on-large-clusters/) **essencial** | Jeffrey Dean, Sanjay Ghemawat (OSDI 2004) | Spark, System Design | O artigo que definiu map, shuffle e reduce; a base conceitual do Spark e de toda pergunta sobre shuffle. |
| [Resilient Distributed Datasets (RDDs)](https://www.usenix.org/conference/nsdi12/technical-sessions/presentation/zaharia) | Matei Zaharia et al. (NSDI 2012) | Spark | O artigo que criou o Spark: lineage, lazy evaluation e tolerância a falhas. |
| [Spark SQL: Relational Data Processing in Spark](https://people.csail.mit.edu/matei/papers/2015/sigmod_spark_sql.pdf) | Michael Armbrust et al. (SIGMOD 2015) | Spark, SQL | Como a DataFrame API e o otimizador Catalyst funcionam por dentro. |
| [Structured Streaming: A Declarative API for Real-Time Applications in Apache Spark](https://people.eecs.berkeley.edu/~matei/papers/2018/sigmod_structured_streaming.pdf) | Michael Armbrust et al. (SIGMOD 2018) | Streaming, Spark | Como o Spark trata streaming como uma tabela sem fim e garante exactly-once. |
| [The Dataflow Model](https://www.vldb.org/pvldb/vol8/p1792-Akidau.pdf) **essencial** | Tyler Akidau et al. (VLDB 2015) | Streaming, System Design | O artigo do Google que formalizou event time, janelas, watermarks e triggers. |

## Livro

| Recurso | Autor | Trilhas | Por que ler |
|---|---|---|---|
| [Ace the Data Science Interview](https://www.acethedatascienceinterview.com/) (pago) | Nick Singh, Kevin Huo | SQL, Comportamental | Dos autores do DataLemur: SQL, métricas de produto e entrevistas de dados. |
| [Big Book of Data Engineering](https://www.databricks.com/resources/ebook/big-book-of-data-engineering) | Databricks | Spark, ETL / ELT, System Design | E-book gratuito com padrões reais de pipelines em lakehouse. |
| [Designing Data-Intensive Applications](https://dataintensive.net/) **essencial** (pago) | Martin Kleppmann | System Design, Streaming, ETL / ELT | O livro mais citado em system design de dados; cobre armazenamento, replicação, batch e streaming. |
| [Fluent Python (2ª ed.)](https://www.amazon.com/Fluent-Python-Concise-Effective-Programming/dp/1492056359) **essencial** (pago) | Luciano Ramalho | Python | O livro de Python idiomático mais respeitado, escrito por um brasileiro. |
| [Fundamentals of Data Engineering](https://www.amazon.com/Fundamentals-Data-Engineering-Robust-Systems/dp/1098108302) **essencial** (pago) | Joe Reis, Matt Housley | System Design, ETL / ELT | Visão completa do ciclo de vida de dados; ótimo para organizar respostas de design. |
| [High Performance Spark](https://github.com/high-performance-spark/high-performance-spark-examples) (pago) | Holden Karau, Rachel Warren | Spark | Exemplos oficiais do livro: joins, skew e partições em profundidade, bom para vagas sêniores. |
| [Kafka: The Definitive Guide (2ª ed.)](https://www.confluent.io/resources/kafka-the-definitive-guide-v2/) | Shapira, Palino, Sivaram, Petty | Streaming | E-book gratuito (com cadastro) na Confluent: Kafka por dentro, das partições às transações. |
| [Learning Spark (2ª ed.)](https://github.com/databricks/LearningSparkV2) **essencial** (pago) | Damji, Wenig, Das, Lee | Spark | Repositório oficial da 2ª edição, com notebooks de Spark 3, Delta e Structured Streaming. |
| [Site Reliability Engineering: Handling Overload](https://sre.google/sre-book/handling-overload/) | Alejandro Forero Cuervo (Google) | System Design | Como sistemas reais se protegem de sobrecarga; base para falar de backpressure. |
| [Site Reliability Engineering: Monitoring Distributed Systems](https://sre.google/sre-book/monitoring-distributed-systems/) | Rob Ewaschuk (Google) | System Design, ETL / ELT | Alertar por sintoma e os quatro sinais de ouro; vale igual para pipelines. |
| [Site Reliability Engineering: Service Level Objectives](https://sre.google/sre-book/service-level-objectives/) **essencial** | Chris Jones, John Wilkes, Niall Murphy, Cody Smith (Google) | System Design, ETL / ELT | SLI, SLO e SLA definidos por quem criou a disciplina de SRE. |
| [Spark: The Definitive Guide](https://github.com/databricks/Spark-The-Definitive-Guide) (pago) | Bill Chambers, Matei Zaharia | Spark | Repositório oficial do livro, com o código e os dados de todos os capítulos; o livro cobre API estruturada e execução. |
| [Streaming Systems](https://www.amazon.com/Streaming-Systems-Where-Large-Scale-Processing/dp/1491983876) **essencial** (pago) | Tyler Akidau, Slava Chernyak, Reuven Lax | Streaming | O livro dos criadores do Dataflow/Beam sobre watermarks, janelas e exactly-once. |
| [System Design Interview (vol. 1 e 2) / ByteByteGo](https://bytebytego.com/) (pago) | Alex Xu | System Design | Roteiro de system design e estimativas; o vol. 2 tem ad click aggregation, pergunta clássica de DE. |
| [The Data Warehouse Toolkit (3ª ed.)](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/books/data-warehouse-dw-toolkit/) **essencial** (pago) | Ralph Kimball, Margy Ross | Modelagem | A referência de modelagem dimensional que as rodadas de data modeling assumem. |
| [Trustworthy Online Controlled Experiments (A Practical Guide to A/B Testing)](https://experimentguide.com/) **essencial** (pago) | Ron Kohavi, Diane Tang, Ya Xu (Cambridge University Press, 2020) | System Design | O livro de referência de experimentação online, escrito por quem montou as plataformas da Microsoft, Google e LinkedIn. |
| [Use The Index, Luke!](https://use-the-index-luke.com/) **essencial** | Markus Winand | SQL | Livro gratuito sobre índices e planos; ótimo para perguntas de performance de SQL. |

## Documentação

| Recurso | Autor | Trilhas | Por que ler |
|---|---|---|---|
| [Airflow: asset-aware scheduling](https://airflow.apache.org/docs/apache-airflow/stable/authoring-and-scheduling/asset-scheduling.html) | Apache Airflow | ETL / ELT, System Design | DAGs disparados pela atualização de um dado (asset) em vez de horário fixo; a base para dependências entre times. |
| [Airflow: boas práticas](https://airflow.apache.org/docs/apache-airflow/stable/best-practices.html) | Apache Airflow | ETL / ELT | Idempotência, código no topo do DAG e testes, da documentação oficial. |
| [Amazon Athena pricing](https://aws.amazon.com/athena/pricing/) **essencial** | Amazon Web Services | AWS, System Design | Fonte do modelo por bytes examinados, arredondamentos, reservas de capacidade e custos adicionais. |
| [Amazon Kinesis Data Streams terminology and concepts](https://docs.aws.amazon.com/streams/latest/dev/key-concepts.html) **essencial** | Amazon Web Services | AWS, Streaming | Define retenção, produtores, consumidores, shards e partition keys; limites de payload devem ser conferidos na página específica de quotas. |
| [Amazon Kinesis Data Streams: quotas and limits](https://docs.aws.amazon.com/streams/latest/dev/service-sizes-and-limits.html) **essencial** | Amazon Web Services | AWS, Streaming | Fonte para limites sustentados por shard, chamadas de API e diferenças entre modos de capacidade. |
| [Amazon Redshift architecture](https://docs.aws.amazon.com/redshift/latest/dg/c_redshift_system_overview.html) **essencial** | Amazon Web Services | AWS, System Design | Introduz MPP e armazenamento colunar para explicar execução de consultas no warehouse. |
| [Amazon Redshift provisioned clusters](https://docs.aws.amazon.com/redshift/latest/mgmt/working-with-clusters.html) **essencial** | Amazon Web Services | AWS, System Design | Apresenta tipos de nós, RA3, managed storage e critérios de dimensionamento de clusters. |
| [Amazon S3: optimizing performance](https://docs.aws.amazon.com/AmazonS3/latest/userguide/optimizing-performance.html) **essencial** | Amazon Web Services | AWS, Spark | Contextualiza as taxas por prefixo, a escalabilidade gradual e os erros temporários de sobrecarga. |
| [Apache Airflow: DAG runs, data interval e catchup](https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/dag-run.html) | Apache Airflow | ETL / ELT | Data interval, catchup e backfill: onde nascem muitos bugs de pipeline. |
| [Apache Airflow: DAGs](https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/dags.html) **essencial** | Apache Airflow | ETL / ELT | Conceitos de DAG, dependências e execução no orquestrador mais cobrado. |
| [Apache Flink: tempo e watermarks](https://nightlies.apache.org/flink/flink-docs-stable/docs/concepts/time/) **essencial** | Apache Flink | Streaming | A melhor explicação de event time e watermarks, independente de ferramenta. |
| [Apache Hudi overview](https://hudi.apache.org/docs/overview/) | Apache Software Foundation | System Design | Visão geral do Hudi, o formato nascido na Uber para upserts incrementais, com os modos copy-on-write e merge-on-read. |
| [Apache Hudi: table and query types](https://hudi.apache.org/docs/table_types/) **essencial** | Apache Software Foundation | System Design | Copy on Write contra Merge on Read explicados por quem popularizou os dois modos, com os tipos de consulta (snapshot, incremental, read optimized). |
| [Apache Iceberg: documentação](https://iceberg.apache.org/docs/latest/) | Apache Iceberg | System Design, Spark | O outro table format dominante; útil para comparar com Delta em system design. |
| [Apache Iceberg: especificação da tabela](https://iceberg.apache.org/spec/) | Apache Iceberg | System Design, Spark | Snapshots, manifests e metadados de um table format em detalhe. |
| [Apache Iceberg: maintenance](https://iceberg.apache.org/docs/latest/maintenance/) **essencial** | Apache Software Foundation | System Design, Spark | Expirar snapshots, remover arquivos órfãos, compactar e reescrever manifests; a manutenção que ninguém lembra até o custo explodir. |
| [Apache Iceberg: Spark procedures](https://iceberg.apache.org/docs/latest/spark-procedures/) | Apache Software Foundation | System Design, Spark | Procedures de manutenção e de migração (snapshot, migrate, add_files) que separam migrar metadados de copiar dados. |
| [Apache Kafka design: log compaction](https://kafka.apache.org/43/design/design/) | Apache Software Foundation | Streaming, System Design | A seção de log compaction explica tombstones por chave e por que um consumidor atrasado ainda pode ver o valor apagado. |
| [Apache Kafka: design](https://kafka.apache.org/documentation/#design) | Apache Kafka | Streaming, System Design | Por que o Kafka é rápido e como ele garante entrega e ordenação. |
| [Apache Kafka: introdução](https://kafka.apache.org/intro) **essencial** | Apache Kafka | Streaming | Tópicos, partições e consumer groups explicados pelos autores. |
| [Apache Parquet: formato do arquivo](https://parquet.apache.org/docs/file-format/) | Apache Parquet | Spark, System Design | Row groups, páginas e metadados: por que o Parquet pula dados. |
| [Athena engine version 3](https://docs.aws.amazon.com/athena/latest/ug/engine-versions-reference-0003.html) | Amazon Web Services | AWS | Documenta a integração com Trino e mudanças de comportamento que exigem validação de consultas. |
| [AWS Lambda quotas](https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html) **essencial** | Amazon Web Services | AWS | Fonte para timeout, memória e quotas efetivas que limitam o uso de funções em pipelines. |
| [AWS Regions and Availability Zones](https://docs.aws.amazon.com/global-infrastructure/latest/regions/aws-regions-availability-zones.html) **essencial** | Amazon Web Services | AWS, System Design | Define regiões e zonas de disponibilidade para discutir isolamento e recuperação. |
| [AWS Shared Responsibility Model](https://aws.amazon.com/compliance/shared-responsibility-model/) **essencial** | Amazon Web Services | AWS, System Design | Distingue responsabilidades da AWS e do cliente conforme o serviço escolhido. |
| [AWS Well-Architected Framework: Cost Optimization Pillar](https://docs.aws.amazon.com/wellarchitected/latest/cost-optimization-pillar/welcome.html) **essencial** | Amazon Web Services | System Design | Os princípios de custo da AWS (medir, atribuir dono, ajustar capacidade, pagar pelo que usa) que servem para qualquer nuvem. |
| [Best practices for cost optimization](https://docs.databricks.com/aws/en/lakehouse-architecture/cost-optimization/best-practices) | Databricks | System Design, Spark | Clusters certos para cada carga, autoscaling, instâncias spot, Photon e monitoramento de custo em Spark/Delta. |
| [BigQuery: estimate and control costs](https://docs.cloud.google.com/bigquery/docs/best-practices-costs) | Google Cloud | System Design, SQL | Como o custo segue os bytes lidos, e o que reduz a conta (SELECT só das colunas, partição, cluster, prévia de custo e limites por query). |
| [Choosing workflow type in Step Functions](https://docs.aws.amazon.com/step-functions/latest/dg/choosing-workflow-type.html) **essencial** | Amazon Web Services | AWS, System Design | Compara Standard e Express e diferencia garantias de execução síncrona e assíncrona. |
| [Configuring job properties for Spark jobs in AWS Glue](https://docs.aws.amazon.com/glue/latest/dg/add-job.html) **essencial** | Amazon Web Services | AWS, Spark | Referência para runtime, tipos de worker, DPUs e configuração de jobs Spark. |
| [Confluent: semânticas de entrega](https://docs.confluent.io/kafka/design/delivery-semantics.html) **essencial** | Confluent | Streaming | At-least-once, at-most-once e exactly-once sem mistério. |
| [Data discovery and cataloging in AWS Glue](https://docs.aws.amazon.com/glue/latest/dg/catalog-and-crawler.html) **essencial** | Amazon Web Services | AWS, Spark | Explica o papel do catálogo, a descoberta com crawlers e o compartilhamento de metadados. |
| [Data filtering and cell-level security in Lake Formation](https://docs.aws.amazon.com/lake-formation/latest/dg/data-filtering.html) **essencial** | Amazon Web Services | AWS, System Design | Detalha permissões com filtros por coluna, linha e célula nos motores integrados. |
| [Databricks: Adaptive Query Execution](https://docs.databricks.com/aws/en/optimizations/aqe) | Databricks | Spark | O que o AQE muda em tempo de execução e quando ele não resolve sozinho. |
| [Databricks: liquid clustering](https://docs.databricks.com/aws/en/delta/clustering) | Databricks | Spark, System Design | O sucessor do Z-order e de particionamento rígido em tabelas Delta. |
| [dbt Semantic Layer](https://docs.getdbt.com/docs/use-dbt-semantic-layer/dbt-sl) | dbt Labs | System Design, Modelagem | Métricas definidas uma vez, em código versionado, e servidas para todas as ferramentas; o padrão por trás de uma camada de métricas. |
| [dbt: data tests](https://docs.getdbt.com/docs/build/data-tests) | dbt Labs | ETL / ELT | Testes de unicidade, not null e relacionamento declarados junto do modelo. |
| [dbt: modelos incrementais](https://docs.getdbt.com/docs/build/incremental-models) **essencial** | dbt Labs | ETL / ELT, Modelagem | Como o dbt faz cargas incrementais e quais estratégias existem. |
| [dbt: snapshots (SCD tipo 2)](https://docs.getdbt.com/docs/build/snapshots) | dbt Labs | ETL / ELT, Modelagem | SCD2 automatizado; ótimo para comparar com o MERGE manual. |
| [Debezium: documentação](https://debezium.io/documentation/reference/stable/index.html) | Debezium (Red Hat) | ETL / ELT, Streaming | CDC por log de verdade: snapshot inicial, deletes e evolução de schema. |
| [Delta Lake transaction protocol (PROTOCOL.md)](https://github.com/delta-io/delta/blob/master/PROTOCOL.md) **essencial** | Delta Lake project | System Design, Spark | A especificação do log de transações do Delta (actions, checkpoints, deletion vectors); a fonte primária para explicar como um formato de tabela garante ACID sobre arquivos. |
| [Delta Lake: deletion vectors](https://docs.delta.io/delta-deletion-vectors/) | Delta Lake project | System Design, Spark | Como DELETE, UPDATE e MERGE marcam linhas removidas sem reescrever arquivos, e por que isso não apaga o dado fisicamente até a reescrita. |
| [Delta Lake: leituras, escritas e time travel](https://docs.delta.io/latest/delta-batch.html) | Delta Lake (Linux Foundation) | Spark, ETL / ELT | Time travel, schema enforcement e evolução de schema. |
| [Delta Lake: liquid clustering](https://docs.delta.io/delta-clustering/) | Delta Lake project | System Design, Spark | Clustering incremental no lugar de particionamento fixo e Z-order; útil para discutir layout de dados e custo de leitura. |
| [Delta Lake: table utility commands (VACUUM, history)](https://docs.delta.io/delta-utility/) **essencial** | Delta Lake project | System Design, Spark | VACUUM, retenção e histórico; o passo que realmente remove arquivos antigos (e com eles o time travel) depois de um DELETE. |
| [Delta Lake: updates, deletes e MERGE](https://docs.delta.io/latest/delta-update.html) **essencial** | Delta Lake (Linux Foundation) | Spark, ETL / ELT | MERGE, SCD2 e deduplicação em Delta, com exemplos em Python e SQL. |
| [DuckDB: ASOF JOIN](https://duckdb.org/docs/current/guides/sql_features/asof_join) | DuckDB Labs | SQL, ETL / ELT | Explica o join 'valor vigente na data', comum em conversão de moeda e preços. |
| [DuckDB: QUALIFY](https://duckdb.org/docs/current/sql/query_syntax/qualify) | DuckDB Labs | SQL | O atalho para filtrar por window function que Snowflake, Databricks e BigQuery também têm. |
| [DuckDB: window functions](https://duckdb.org/docs/current/sql/functions/window_functions) **essencial** | DuckDB Labs | SQL | Referência objetiva de ranking, LAG/LEAD e frames, no mesmo dialeto dos exercícios do app. |
| [EMR File System (EMRFS)](https://docs.aws.amazon.com/emr/latest/ReleaseGuide/emr-fs.html) **essencial** | Amazon Web Services | AWS, Spark | Registra a mudança do padrão para S3A no EMR 7.10.0 e cuidados com escrita e committers. |
| [FinOps Framework](https://www.finops.org/framework/) | FinOps Foundation | System Design | O vocabulário de FinOps (informar, otimizar, operar; showback e chargeback) para falar de custo com negócio e finanças. |
| [Gateway endpoints for Amazon S3](https://docs.aws.amazon.com/vpc/latest/privatelink/vpc-endpoints-s3.html) | Amazon Web Services | AWS, System Design | Explica acesso privado, limites de conectividade e combinação de endpoint policies com bucket policies. |
| [GDPR Art. 17: right to erasure (right to be forgotten)](https://gdpr-info.eu/art-17-gdpr/) **essencial** | União Europeia (Regulamento 2016/679) | System Design | O texto do direito ao apagamento, com as exceções; a base legal de todo design de exclusão de usuário. |
| [IAM policy evaluation logic](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html) **essencial** | Amazon Web Services | AWS, System Design | Explica negações, concessões e combinação de políticas de identidade, recurso e organização. |
| [IAM roles](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles.html) **essencial** | Amazon Web Services | AWS | Explica credenciais temporárias, confiança e permissões ao assumir uma role. |
| [Key policies in AWS KMS](https://docs.aws.amazon.com/kms/latest/developerguide/key-policies.html) **essencial** | Amazon Web Services | AWS | Mostra por que policies IAM e permissões na chave precisam ser avaliadas em conjunto. |
| [Lei Geral de Proteção de Dados (Lei nº 13.709/2018, L13709)](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm) **essencial** | Presidência da República (Brasil) | System Design | O texto oficial da LGPD; os direitos do titular (art. 18) incluem eliminação e anonimização de dados. |
| [Locking objects with Object Lock](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html) | Amazon Web Services | AWS, System Design | Detalha proteção de versões, governance, compliance e legal holds. |
| [Logging data events with AWS CloudTrail](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/logging-data-events-with-cloudtrail.html) **essencial** | Amazon Web Services | AWS | Diferencia auditoria de operações em dados e explicita sua configuração e cobrança próprias. |
| [Managing the lifecycle of objects](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lifecycle-mgmt.html) **essencial** | Amazon Web Services | AWS | Diferencia transição e expiração e ajuda a planejar retenção e custo do lake. |
| [Medallion architecture](https://www.databricks.com/glossary/medallion-architecture) | Databricks | ETL / ELT, System Design | Bronze, silver e gold explicados pela Databricks. |
| [Organizing and tracking costs using AWS cost allocation tags](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/cost-alloc-tags.html) **essencial** | Amazon Web Services | AWS, System Design | Explica ativação e uso de tags para atribuir custos a ambientes, equipes e produtos. |
| [Overview of workflows in AWS Glue](https://docs.aws.amazon.com/glue/latest/dg/workflows_overview.html) | Amazon Web Services | AWS | Apresenta a coordenação de jobs, crawlers e triggers dentro do Glue. |
| [Planning and configuring instance fleets for your Amazon EMR cluster](https://docs.aws.amazon.com/emr/latest/ManagementGuide/emr-instance-fleet.html) **essencial** | Amazon Web Services | AWS, Spark | Detalha capacidade alvo, combinações On-Demand e Spot e seleção de AZ na criação do cluster. |
| [PostgreSQL: expressões de subconsulta (IN, EXISTS, NOT IN)](https://www.postgresql.org/docs/current/functions-subquery.html) | PostgreSQL Global Development Group | SQL | Documenta por que NOT IN com NULL devolve vazio, uma pegadinha clássica. |
| [PostgreSQL: funções de janela](https://www.postgresql.org/docs/current/functions-window.html) | PostgreSQL Global Development Group | SQL | Lista completa das funções de janela e do comportamento do frame padrão. |
| [PostgreSQL: tutorial de window functions](https://www.postgresql.org/docs/current/tutorial-window.html) **essencial** | PostgreSQL Global Development Group | SQL | A introdução mais clara a janelas; curta e com exemplos pequenos. |
| [PostgreSQL: usando EXPLAIN](https://www.postgresql.org/docs/current/using-explain.html) **essencial** | PostgreSQL Global Development Group | SQL | Como ler um plano de execução; a base para qualquer conversa de performance de query. |
| [Prepare your data for GDPR compliance](https://docs.databricks.com/aws/en/ldp/gdpr) | Databricks | System Design | Um roteiro prático de exclusão em lakehouse (DELETE, propagação para tabelas derivadas e VACUUM para remover os arquivos antigos). |
| [PySpark: referência de pyspark.sql](https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/index.html) | Apache Spark | Spark | Todas as funções de F e da Window API em um lugar. |
| [Python Wiki: TimeComplexity](https://wiki.python.org/moin/TimeComplexity) **essencial** | Python Software Foundation | Python | Tabela de custo das operações de list, dict e set para justificar Big-O na entrevista. |
| [Python: bisect](https://docs.python.org/3/library/bisect.html) | Python Software Foundation | Python | Busca binária pronta para inserir e consultar listas ordenadas. |
| [Python: collections](https://docs.python.org/3/library/collections.html) **essencial** | Python Software Foundation | Python | Counter, defaultdict e deque resolvem metade dos problemas de phone screen. |
| [Python: Functional Programming HOWTO](https://docs.python.org/3/howto/functional.html) | A. M. Kuchling | Python | Iteradores, generators e itertools explicados em profundidade. |
| [Python: heapq](https://docs.python.org/3/library/heapq.html) | Python Software Foundation | Python | Heaps para top-K e mediana móvel, com exemplos da própria documentação. |
| [Python: itertools](https://docs.python.org/3/library/itertools.html) | Python Software Foundation | Python | Ferramentas para processar dados grandes em streaming, sem carregar tudo na memória. |
| [Python: Sorting HOWTO](https://docs.python.org/3/howto/sorting.html) | Andrew Dalke, Raymond Hettinger | Python | Ordenação estável, chaves compostas e desempates, direto da documentação oficial. |
| [Remove unused data files with vacuum](https://docs.databricks.com/aws/en/tables/operations/vacuum) | Databricks | System Design, Spark | Retenção, deletion vectors e reescrita de arquivos; o detalhe que decide se um DELETE apagou mesmo o dado. |
| [Snowplow: failed events](https://docs.snowplow.io/docs/fundamentals/failed-events/) | Snowplow | System Design, Streaming | O que fazer com eventos que falham na validação (guardar, classificar e reprocessar) em vez de descartá-los em silêncio. |
| [Snowplow: structuring your data with schemas](https://docs.snowplow.io/docs/fundamentals/schemas/) | Snowplow | System Design, Streaming | Eventos definidos por schema e validados na coleta; o modelo de governança de clickstream que muitas empresas copiam. |
| [Spark: hints de join e particionamento](https://spark.apache.org/docs/latest/sql-ref-syntax-qry-select-hints.html) | Apache Spark | Spark | BROADCAST, MERGE, SHUFFLE_HASH, REPARTITION e REBALANCE. |
| [Spark: Performance Tuning (AQE, joins, partições)](https://spark.apache.org/docs/latest/sql-performance-tuning.html) **essencial** | Apache Spark | Spark | Explica AQE, hints de join e skew join direto da fonte. |
| [Spark: SQL, DataFrames and Datasets Guide](https://spark.apache.org/docs/latest/sql-programming-guide.html) **essencial** | Apache Spark | Spark | O guia oficial da API que você usa nos exercícios de Spark. |
| [Spark: Structured Streaming Programming Guide](https://spark.apache.org/docs/latest/streaming/index.html) **essencial** | Apache Spark | Spark, Streaming | Janelas por event time, watermarks e garantias de entrega no Spark. |
| [Spark: Tuning (memória e serialização)](https://spark.apache.org/docs/latest/tuning.html) | Apache Spark | Spark | Como o Spark usa memória e por que jobs estouram; base para perguntas de OOM. |
| [Spark: Web UI](https://spark.apache.org/docs/latest/web-ui.html) | Apache Spark | Spark | Aprenda a ler jobs, stages e o SQL tab para diagnosticar skew e spill. |
| [Tracking processed data using job bookmarks](https://docs.aws.amazon.com/glue/latest/dg/monitor-continuations.html) **essencial** | Amazon Web Services | AWS, Spark | Explica o estado de progresso e por que resetar bookmarks não remove saídas antigas. |
| [Use partition projection with Amazon Athena](https://docs.aws.amazon.com/athena/latest/ug/partition-projection.html) **essencial** | Amazon Web Services | AWS | Distingue pruning e projection e documenta limitações para outros motores e caminhos vazios. |
| [Using Amazon CloudWatch alarms](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch_Alarms.html) **essencial** | Amazon Web Services | AWS | Documenta avaliação, estados e tratamento de dados ausentes em alarmes operacionais. |
| [Using server-side encryption with AWS KMS keys (SSE-KMS)](https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingKMSEncryption.html) **essencial** | Amazon Web Services | AWS | Mostra a relação entre criptografia S3, permissões KMS e custo de requisições de chaves. |
| [What is Amazon Data Firehose?](https://docs.aws.amazon.com/firehose/latest/dev/what-is-this-service.html) **essencial** | Amazon Web Services | AWS, Streaming | Explica entrega gerenciada, buffering e diferenças no caminho até cada destino. |
| [What is Amazon EMR on EKS?](https://docs.aws.amazon.com/emr/latest/EMR-on-EKS-DevelopmentGuide/emr-eks.html) | Amazon Web Services | AWS, Spark | Explica a execução de aplicações EMR na plataforma Kubernetes e o compartilhamento de recursos. |
| [What is Amazon EMR Serverless?](https://docs.aws.amazon.com/emr/latest/EMR-Serverless-UserGuide/emr-serverless.html) **essencial** | Amazon Web Services | AWS, Spark | Define aplicações, releases, runtime roles, workers e capacidade pré-inicializada. |
| [What is Amazon EventBridge?](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-what-is.html) **essencial** | Amazon Web Services | AWS, System Design | Diferencia roteamento por event buses, integrações com Pipes e agendamento com Scheduler. |
| [What is Amazon Managed Service for Apache Flink?](https://docs.aws.amazon.com/managed-flink/latest/java/what-is.html) **essencial** | Amazon Web Services | AWS, Streaming | Apresenta processamento contínuo com APIs Flink e as capacidades administradas pelo serviço. |
| [What is Amazon Managed Workflows for Apache Airflow?](https://docs.aws.amazon.com/mwaa/latest/userguide/what-is-mwaa.html) **essencial** | Amazon Web Services | AWS | Explica componentes, integrações e operação de um ambiente Airflow gerenciado. |
| [What is Amazon MSK?](https://docs.aws.amazon.com/msk/latest/developerguide/what-is-msk.html) **essencial** | Amazon Web Services | AWS, Streaming | Define o papel gerenciado do MSK e a compatibilidade com aplicações e operações Apache Kafka. |
| [What is Amazon Redshift Serverless?](https://docs.aws.amazon.com/redshift/latest/mgmt/serverless-whatis.html) **essencial** | Amazon Web Services | AWS | Explica capacidade administrada, workgroups, namespaces e acesso ao armazenamento gerenciado e ao lake. |
| [What is Amazon S3?](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html) **essencial** | Amazon Web Services | AWS, System Design | Apresenta objetos, buckets, versionamento, classes e o modelo de consistência do S3. |

## Artigo

| Recurso | Autor | Trilhas | Por que ler |
|---|---|---|---|
| [Adaptive Query Execution: Speeding Up Spark SQL at Runtime](https://www.databricks.com/blog/2020/05/29/adaptive-query-execution-speeding-up-spark-sql-at-runtime.html) | Databricks Engineering (2020) | Spark | O anúncio técnico do AQE, com os três mecanismos explicados com diagramas. |
| [Data Mesh Principles and Logical Architecture](https://martinfowler.com/articles/data-mesh-principles.html) | Zhamak Dehghani (martinfowler.com, 2020) | System Design, Modelagem | Os quatro princípios do data mesh, direto da autora do conceito. |
| [Diagnosing Sample Ratio Mismatch in A/B Testing](https://www.microsoft.com/en-us/research/articles/diagnosing-sample-ratio-mismatch-in-a-b-testing/) **essencial** | Microsoft Research (ExP) | System Design | Versão curta e prática do artigo de SRM, com o SRM como trava de interpretação e como achar a população que sumiu. |
| [Engineering at Meta](https://engineering.fb.com/) | Meta Engineering | System Design | Posts sobre infraestrutura de dados da Meta. |
| [Exactly-once Semantics is Possible: Here is How Apache Kafka Does it](https://www.confluent.io/blog/exactly-once-semantics-are-possible-heres-how-apache-kafka-does-it/) | Neha Narkhede (Confluent, 2017) | Streaming | Produtor idempotente e transações explicados por uma das criadoras do Kafka. |
| [Exponential Backoff And Jitter](https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/) | Marc Brooker (AWS Architecture Blog, 2015) | ETL / ELT | A simulação clássica que mostra por que jitter reduz a disputa entre clientes. |
| [Five Advantages of Log-Based Change Data Capture](https://debezium.io/blog/2018/07/19/advantages-of-log-based-change-data-capture/) | Gunnar Morling (Debezium, 2018) | ETL / ELT, Streaming | Por que CDC por log supera consultas por timestamp, do líder do projeto Debezium. |
| [Get that job at Facebook](https://engineering.fb.com/2012/07/20/uncategorized/get-that-job-at-facebook/) | Engineering at Meta (2012) | Comportamental | Post oficial de engenharia da Meta sobre o que as entrevistas procuram; antigo, mas os sinais (impacto, iniciativa, comunicação) seguem os mesmos. |
| [How are interviews at Google different?](https://students.googleblog.com/2015/06/how-are-interviews-at-google-different.html) | Google Students Blog (2015) | Comportamental | Do próprio Google, explica as entrevistas estruturadas e por que perguntas sobre situações reais pesam mais que charadas. |
| [How the dbt Semantic Layer works with MetricFlow](https://www.getdbt.com/blog/how-the-dbt-semantic-layer-works) | dbt Labs | System Design, Modelagem | Como semantic models e entidades viram SQL gerado sem fan-out; o mecanismo por trás de uma camada de métricas. |
| [Latency numbers every programmer should know](https://gist.github.com/jboner/2841832) **essencial** | Jeff Dean, Peter Norvig (compilado por Jonas Bonér) | System Design | A tabela de latências que sustenta qualquer estimativa de back-of-the-envelope. |
| [Making retries safe with idempotent APIs](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-apis/) | Malcolm Featonby (Amazon Builders' Library) | ETL / ELT, System Design, Streaming | Idempotência na prática, com os padrões usados dentro da Amazon. |
| [Microsoft Experimentation Platform (ExP)](https://www.microsoft.com/en-us/research/group/experimentation-platform-exp/) | Microsoft Research | System Design | Publicações e lições de uma das maiores plataformas de experimentação, com foco em métricas confiáveis. |
| [Modern SQL (Markus Winand)](https://modern-sql.com/) | Markus Winand | SQL | Recursos modernos do SQL explicados com a compatibilidade de cada banco. |
| [Modernizing Uber's Batch Data Infrastructure with Google Cloud Platform](https://www.uber.com/se/en/blog/modernizing-ubers-data-infrastructure-with-gcp/) | Uber Engineering | System Design | Um relato real de migração de um data lake gigante para a nuvem com camadas de compatibilidade e roteamento de consultas. |
| [Please stop calling databases CP or AP](https://martin.kleppmann.com/2015/05/11/please-stop-calling-databases-cp-or-ap.html) | Martin Kleppmann (2015) | System Design | Por que o teorema CAP é mal usado em entrevistas e o que dizer no lugar. |
| [Real-time machine learning: challenges and solutions](https://huyenchip.com/2022/01/02/real-time-machine-learning-challenges-and-solutions.html) | Chip Huyen (2022) | System Design | Features online x offline e os desafios de ML em tempo real. |
| [Start Data Engineering](https://www.startdataengineering.com/) **essencial** | Joseph Machado | ETL / ELT, Modelagem, System Design | Artigos práticos de pipelines, modelagem e preparação para entrevista. |
| [The 10 Essential Rules of Dimensional Modeling](https://www.kimballgroup.com/2009/05/the-10-essential-rules-of-dimensional-modeling/) **essencial** | Margy Ross (Kimball Group, 2009) | Modelagem | As regras de modelagem dimensional em uma página, da coautora do Toolkit. |
| [Timeouts, retries, and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/) **essencial** | Marc Brooker (Amazon Builders' Library) | ETL / ELT, System Design | Como a Amazon desenha timeouts e retries sem derrubar os próprios serviços. |
| [Transactions in Apache Kafka](https://www.confluent.io/blog/transactions-apache-kafka/) | Apurva Mehta, Jason Gustafson (Confluent) | Streaming | Como funciona a transação consumir-processar-produzir no Kafka. |
| [Turning the database inside-out](https://martin.kleppmann.com/2015/03/04/turning-the-database-inside-out.html) **essencial** | Martin Kleppmann | Streaming, System Design | Por que o log de eventos no centro da arquitetura muda o jeito de pensar CDC e streaming. |

## Guia

| Recurso | Autor | Trilhas | Por que ler |
|---|---|---|---|
| [Amazon: Leadership Principles](https://www.amazon.jobs/content/en/our-workplace/leadership-principles) **essencial** | Amazon | Comportamental | O texto oficial dos LPs, que aparecem em quase toda rodada da Amazon. |
| [AWS Certified Data Engineer - Associate (DEA-C01) exam guide](https://docs.aws.amazon.com/aws-certification/latest/data-engineer-associate-01/data-engineer-associate-01.html) **essencial** | Amazon Web Services | AWS | Fonte oficial dos domínios, pesos e competências que orientam o roteiro de preparação. |
| [AWS Well-Architected Data Analytics Lens](https://docs.aws.amazon.com/wellarchitected/latest/analytics-lens/analytics-lens.html) **essencial** | Amazon Web Services | AWS, System Design | Orienta revisões de arquitetura analítica considerando operação, segurança, custo e valor entregue. |
| [Data Contract Specification](https://datacontract.com/) | datacontract.com | ETL / ELT | Um formato aberto de contrato de dados, com exemplos. |
| [DataDriven: perguntas de DE por empresa](https://datadriven.io/faang-data-engineer-interview-questions) |  | SQL, System Design | O que cada big tech enfatiza na entrevista de DE. |
| [Exponent: guia de entrevista de data engineering](https://www.tryexponent.com/blog/data-engineering-interview) **essencial** | Exponent | System Design, SQL | Formato das rodadas e um plano de estudo de 4 semanas (o mesmo que o app segue). |
| [How we hire](https://www.google.com/about/careers/applications/how-we-hire/) **essencial** | Google Careers | Comportamental | O processo oficial do Google e o que ele avalia (habilidade, liderança, "Googleyness"); ajuda a mapear histórias para os sinais certos. |
| [How we structure our dbt projects](https://docs.getdbt.com/best-practices/how-we-structure/1-guide-overview) | dbt Labs | ETL / ELT, Modelagem | Staging, intermediate e marts: a organização de camadas recomendada pelo dbt. |
| [Interviewing at Amazon](https://www.amazon.jobs/content/en/how-we-hire/interviewing-at-amazon) | Amazon | Comportamental | Como a própria Amazon descreve o loop e o método STAR. |
| [Kimball Group: técnicas de modelagem dimensional](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/) **essencial** | Kimball Group | Modelagem | Cada técnica dimensional em uma página curta, direto dos autores. |
| [Kimball: Accumulating Snapshot Fact Tables](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/accumulating-snapshot-fact-table/) | Kimball Group | Modelagem | Fatos que acompanham um processo com etapas, atualizados a cada marco. |
| [Kimball: Additive, Semi-Additive, and Non-Additive Facts](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/additive-semi-additive-non-additive-fact/) | Kimball Group | Modelagem | Por que saldo não se soma no tempo e taxa não se soma nunca. |
| [Kimball: Conformed Dimensions](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/conformed-dimension/) | Kimball Group | Modelagem | Dimensões compartilhadas entre fatos, a base de um warehouse integrado. |
| [Kimball: Degenerate Dimensions](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/degenerate-dimension/) | Kimball Group | Modelagem | Identificadores que ficam na fato sem dimensão própria. |
| [Kimball: Grain](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/grain/) | Kimball Group | Modelagem, SQL | A definição de grão e por que ele vem antes de tudo. |
| [Kimball: Junk Dimensions](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/junk-dimension/) | Kimball Group | Modelagem | Como agrupar flags de baixa cardinalidade. |
| [Kimball: Multivalued Dimensions and Bridge Tables](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/multivalued-dimension-bridge-table/) | Kimball Group | Modelagem | Relações N:N entre fato e dimensão, com fator de alocação. |
| [Kimball: Periodic Snapshot Fact Tables](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/periodic-snapshot-fact-table/) | Kimball Group | Modelagem | Estado de uma entidade em intervalos regulares. |
| [Kimball: Role-Playing Dimensions](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/role-playing-dimension/) | Kimball Group | Modelagem | Uma dimensão, vários papéis (várias datas na mesma fato). |
| [Kimball: SCD Type 2 (Add New Row)](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/type-2/) | Kimball Group | Modelagem, ETL / ELT | O SCD tipo 2 na fonte, com vigência e chave substituta. |
| [Kimball: Surrogate Keys](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/surrogate-key/) | Kimball Group | Modelagem, ETL / ELT | Por que a fato usa chaves substitutas e não as chaves da origem. |
| [Modern SQL: a cláusula FILTER](https://modern-sql.com/feature/filter) | Markus Winand | SQL | Agregação condicional com FILTER e o equivalente portátil com CASE. |
| [Modern SQL: QUALIFY](https://modern-sql.com/caniuse/qualify) | Markus Winand | SQL | Quais bancos suportam QUALIFY e como escrever sem ele. |
| [Right to erasure (UK GDPR guidance)](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/individual-rights/individual-rights/right-to-erasure/) | Information Commissioner's Office (UK) | System Design | Orientação prática da autoridade de proteção de dados do Reino Unido, inclusive o que fazer com dados em backups. |
| [System Design 101](https://github.com/ByteByteGoHq/system-design-101) | Alex Xu (ByteByteGo) | System Design | Conceitos de system design em diagramas curtos, gratuito. |
| [Tech Interview Handbook: entrevista comportamental](https://www.techinterviewhandbook.org/behavioral-interview/) **essencial** | Yangshun Tay (Tech Interview Handbook) | Comportamental | Guia prático de STAR com perguntas comuns e como se preparar. |
| [The 30 most common behavioral interview questions](https://www.techinterviewhandbook.org/behavioral-interview-questions/) | Yangshun Tay (Tech Interview Handbook) | Comportamental | Lista das perguntas mais comuns para montar o banco de histórias. |
| [The System Design Primer](https://github.com/donnemartin/system-design-primer) **essencial** | Donne Martin | System Design | Fundamentos de system design e estimativas, gratuito e muito completo. |
| [Use The Index, Luke: funções no WHERE](https://use-the-index-luke.com/sql/where-clause/functions) **essencial** | Markus Winand | SQL | Por que envolver a coluna numa função desliga o índice, e como contornar. |
| [Use The Index, Luke: lendo planos de execução](https://use-the-index-luke.com/sql/explain-plan) | Markus Winand | SQL | Como ler o plano de execução em cada banco. |

## Curso

| Recurso | Autor | Trilhas | Por que ler |
|---|---|---|---|
| [Confluent Developer: cursos](https://developer.confluent.io/courses/) | Confluent | Streaming | Cursos curtos e gratuitos de Kafka e processamento de streams. |
| [Data Engineering Zoomcamp (DataTalksClub)](https://github.com/DataTalksClub/data-engineering-zoomcamp) **essencial** | DataTalksClub | ETL / ELT, Spark, Streaming | Curso gratuito completo: orquestração, warehouse, Spark e Kafka com projeto final. |
| [Databricks Academy](https://www.databricks.com/learn/training/home) | Databricks | Spark | Trilhas oficiais de Spark e Delta, várias gratuitas. |
| [dbt Learn](https://learn.getdbt.com/) | dbt Labs | ETL / ELT, Modelagem | Cursos oficiais e gratuitos de dbt. |
| [Select Star SQL](https://selectstarsql.com/) | Zi Chong Kao | SQL | Livro interativo que ensina SQL analisando um dataset real. |

## Prática

| Recurso | Autor | Trilhas | Por que ler |
|---|---|---|---|
| [Advent of Code](https://adventofcode.com/) | Eric Wastl | Python | Treino divertido de parsing e manipulação de dados em Python. |
| [DataLemur](https://datalemur.com/) **essencial** | Nick Singh | SQL | Perguntas de SQL de entrevistas reais de big techs, com dificuldade marcada. |
| [HackerRank: SQL](https://www.hackerrank.com/domains/sql) | HackerRank | SQL | Muitos exercícios curtos, bons para aquecimento. |
| [NeetCode](https://neetcode.io/) | NeetCode | Python | Padrões de algoritmos organizados; bom complemento para o screen de Python. |
| [PostgreSQL Exercises](https://pgexercises.com/) | Alisdair Owens | SQL | Exercícios em um schema único que vão até recursão e janelas. |
| [SQLBolt](https://sqlbolt.com/) | SQLBolt | SQL | Revisão interativa rápida do básico de SQL. |
| [StrataScratch](https://www.stratascratch.com/) **essencial** (pago) | StrataScratch | SQL, Python | Banco grande de perguntas de SQL e Python por empresa. |

## Vídeo

| Recurso | Autor | Trilhas | Por que ler |
|---|---|---|---|
| [ByteByteGo (YouTube)](https://www.youtube.com/@ByteByteGo) | Alex Xu | System Design | Conceitos de system design em vídeos curtos e bem desenhados. |
| [Data with Zach (YouTube)](https://www.youtube.com/@EcZachly_) | Zach Wilson | Modelagem, Spark | Modelagem e Spark na visão de quem foi DE na Meta e na Netflix. |
| [Seattle Data Guy (YouTube)](https://www.youtube.com/@SeattleDataGuy) | Benjamin Rogojan | ETL / ELT, System Design | Carreira e entrevistas de DE por quem trabalhou em big tech. |
| [Transforming Code into Beautiful, Idiomatic Python (PyCon 2013)](https://www.youtube.com/watch?v=OSGv2VnC0go) | Raymond Hettinger | Python | A palestra clássica de um core developer do Python sobre escrever código idiomático. |

## Ferramenta

| Recurso | Autor | Trilhas | Por que ler |
|---|---|---|---|
| [Apache XTable (incubating)](https://xtable.apache.org/) | Apache Software Foundation | System Design | Tradução de metadados entre Delta, Iceberg e Hudi sem copiar dados; mostra que a disputa de formatos virou interoperabilidade. |
| [dbdiagram.io](https://dbdiagram.io/) | Holistics | Modelagem | Desenhe star schemas rapidamente para treinar a rodada de modelagem. |
| [DuckDB](https://duckdb.org/) | DuckDB Labs | SQL, Python | O motor dos exercícios de SQL do app; use no seu computador para treinar com qualquer CSV/Parquet. |
| [Excalidraw](https://excalidraw.com/) **essencial** | Excalidraw | System Design | Quadro branco usado em muitas entrevistas remotas; pratique desenhar nele. |
