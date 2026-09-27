# Arquitetura

O delta é um app local: um servidor FastAPI que serve uma interface em JavaScript puro (sem build) e executa código
em três motores. Tudo roda na máquina do usuário; a única dependência de rede é o CDN do editor Monaco e das fontes.

```mermaid
flowchart LR
    UI["Interface<br/>app.js · views.js · study.js<br/>Monaco"] -->|HTTP JSON| API["FastAPI<br/>studio/server.py"]
    API --> SQL["DuckDB em memória<br/>sql_runner.py"]
    API --> PY["Subprocesso Python<br/>py_runner.py + py_harness.py"]
    API --> SM["SparkManager<br/>spark_runner.py"]
    SM <-->|multiprocessing.connection| SW["Worker Spark 4 + Delta<br/>spark_worker.py"]
    SQL --> DB[("onsite.duckdb<br/>28 tabelas mockadas")]
    SW --> PQ[("Parquet<br/>mesmas tabelas")]
    API --> ST[("onsite.db (SQLite)<br/>progresso, rascunhos, plano")]
    API --> CT["Conteúdo YAML<br/>studio/content"]
    API --> LAB["Spark Lab<br/>curriculum.yaml + progress.db"]
```

## Componentes

| Arquivo | Papel |
|---|---|
| `studio/server.py` | API: bootstrap, exercícios, execução e correção, quiz, plano do dia, progresso, simulados, estudo, traduções (`?lang=pt`) |
| `studio/content.py` | carrega e valida o conteúdo (trilhas, extras `*.extra.yaml`, traduções, guias, biblioteca) |
| `studio/runners/sql_runner.py` | cada execução abre um DuckDB **em memória** com as tabelas anexadas como views somente leitura; o aluno pode criar e alterar tabelas sem estragar nada |
| `studio/runners/py_runner.py` | roda o código do aluno num processo separado com timeout; os testes são trechos Python executados no namespace dele |
| `studio/runners/spark_worker.py` | processo que mantém uma SparkSession quente (com Delta); recebe jobs, executa, coleta o resultado e restaura configurações |
| `studio/runners/spark_runner.py` | sobe o worker em segundo plano, reinicia se cair ou travar e mata a árvore de processos (Python + JVM) no timeout |
| `studio/runners/common.py` | normalização e comparação de resultados (tolerância numérica, ordem opcional) |
| `studio/planner.py` | plano de 4 semanas e escolha diária de exercícios e do guia de estudo |
| `studio/store.py` | SQLite com tentativas, rascunhos, textos, respostas do quiz, plano do dia, leituras de guias e simulados |
| `studio/datagen.py` | gera os dados mockados com seed fixa em DuckDB e Parquet |
| `studio/validate_content.py` | validação do conteúdo (ver [Conteúdo e qualidade](conteudo.md)) |
| `studio/docs.py` | gera os catálogos desta pasta |
| `studio/static/` | interface: `app.js` (núcleo, roteador, editor, exercícios, Hoje), `views.js` (quiz, simulados, dados, progresso, Spark Lab, DataCamp), `study.js` (guias e biblioteca), `app.css` (tema Grafite) |

## Como a correção funciona

- **SQL (modo resultado)**: roda a solução de referência e o código do aluno no mesmo banco limpo e compara o último
  `SELECT`. Nomes de coluna não importam; quantidade e ordem das colunas sim; a ordem das linhas só quando o exercício
  pede; números com tolerância de 0,01. Em caso de erro, mostra a primeira diferença e as duas tabelas.
- **SQL (modo estado)**: para exercícios de ETL e modelagem, roda o script e depois consultas de verificação sobre as
  tabelas criadas. Com `runs: 2`, o script roda duas vezes para provar idempotência.
- **Python**: testes escondidos; `eq(recebido, esperado)` mostra o diff.
- **Spark**: compara o DataFrame `result` com o da referência e, quando o exercício pede, inspeciona o **plano físico**
  (por exemplo, exige `BroadcastHashJoin` ou proíbe `BatchEvalPython`). Há também os modos estado (tabelas Delta) e
  asserções (arquivos escritos, número de partições).
- **Texto** (system design, comportamental): autoavaliação pela rubrica e resposta modelo.

As referências de correção ficam em cache: a primeira verificação calcula, as seguintes comparam direto.

## Plano do dia

O plano é gerado na primeira abertura do dia e congelado no banco, para não mudar enquanto você resolve. A fase vem da
data de início. Os exercícios são os próximos não resolvidos de cada trilha (ou revisão, se a trilha acabou). O guia de
estudo vem, nesta ordem, de um exercício reprovado nos últimos três dias, de um deck do quiz com erros recentes ou da
base da semana.

## Integração com o Spark Lab

A trilha original de notebooks (`notebooks/`, `curriculum.yaml`, `sparklab/`) continua funcionando no JupyterLab. O
delta lê o progresso dela (`data/progress.db`) para mostrar os módulos na tela Spark Lab e para contar dias ativos.
