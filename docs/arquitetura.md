# Arquitetura

O delta é um aplicativo nativo do Windows: o `Delta.exe` (WinForms) abre uma janela com a interface num WebView2 e
sobe, sem janela, um servidor FastAPI que serve essa interface em JavaScript puro (sem build) e executa código em
três motores. Tudo roda na máquina do usuário; a única dependência de rede é o CDN do editor Monaco e das fontes.

```mermaid
flowchart LR
    APP["Delta.exe<br/>janela nativa + WebView2<br/>Job Object"] -->|sobe e desliga| API
    APP -->|mostra| UI
    UI["Interface<br/>app.js · views.js · study.js<br/>Monaco"] -->|HTTP JSON| API["FastAPI<br/>studio/server.py + studio/api/*"]
    API --> ENG{{"studio/engines<br/>registro de motores"}}
    ENG --> SQL["SqlEngine<br/>DuckDB em memória"]
    ENG --> PY["PythonEngine<br/>subprocesso isolado"]
    ENG --> SPK["SparkEngine<br/>SparkManager"]
    ENG --> TXT["TextEngine<br/>rubrica"]
    SPK <-->|multiprocessing.connection| SW["Worker Spark 4 + Delta<br/>spark_worker.py"]
    SQL --> DB[("onsite.duckdb<br/>28 tabelas mockadas")]
    SW --> PQ[("Parquet<br/>mesmas tabelas")]
    API --> PL["planner + plan_items<br/>plano do dia"]
    API --> ST[("onsite.db (SQLite)<br/>progresso, rascunhos, plano")]
    API --> CT["Conteúdo YAML<br/>studio/content"]
    API --> LAB["Spark Lab<br/>curriculum.yaml + progress.db"]
```

## Componentes

| Arquivo | Papel |
|---|---|
| `studio/server.py` | fábrica do app: `lifespan` (dados, catálogo, motores), tratamento de `EngineError`, cache dos estáticos e inclusão dos routers. Continua sendo `studio.server:app` |
| `studio/api/` | um `APIRouter` por domínio: `system` (bootstrap, status, recarga, configurações, dados), `exercises` (enunciado, `/api/run`, `/api/check`, textos), `quiz`, `plan` (hoje, progresso, Spark Lab), `practice` (simulados, DataCamp), `study` (guias, biblioteca). `deps.py` guarda o catálogo carregado e utilidades (markdown, 404s) |
| `studio/engines/` | motores de execução (Strategy): `ExecutionEngine` e as estratégias `SqlEngine`, `PythonEngine`, `SparkEngine`, `TextEngine`, indexadas por `registry` |
| `studio/runners/sql_runner.py` | cada execução abre um DuckDB **em memória** com as tabelas anexadas como views somente leitura; o aluno pode criar e alterar tabelas sem estragar nada |
| `studio/runners/py_runner.py` | roda o código do aluno num processo separado com timeout; os testes são trechos Python executados no namespace dele |
| `studio/runners/spark_worker.py` | processo que mantém uma SparkSession quente (com Delta); recebe jobs, executa, coleta o resultado e restaura configurações |
| `studio/runners/spark_runner.py` | sobe o worker em segundo plano, reinicia se cair ou travar e mata a árvore de processos (Python + JVM) no timeout |
| `studio/runners/common.py` | normalização e comparação de resultados (tolerância numérica, ordem opcional) |
| `studio/content.py` | carrega e valida o conteúdo (trilhas, extras `*.extra.yaml`, traduções, guias, biblioteca); regras específicas de cada motor ficam no motor |
| `studio/planner.py` | fases de 4 semanas, geração do plano (com as revisões vencidas) e escolha do guia do dia |
| `studio/plan_items.py` | tipos de item do plano (Strategy): criar, dizer se foi cumprido e completar para a tela |
| `studio/spaced.py` | revisão espaçada: quando cada exercício aprovado volta (3, 7, 21 e 60 dias; recaída no dia seguinte) |
| `studio/insights.py` | pontos fracos: taxa de acerto das tentativas por assunto (tag) |
| `studio/ai/` | apoio de IA (Strategy): `providers.py` (Claude pelo `claude -p`, Codex pelo `codex exec`, os dois sem ferramentas e sem sessão), `tasks.py` (uma tarefa por funcionalidade, com o contexto montado no servidor), `settings.py` (provedor padrão, modelo e esforço) e `service.py` (pedidos em segundo plano e histórico) |
| `studio/content/aws_roadmap.yaml`, `studio/api/aws.py`, `studio/static/aws.js` | aba AWS: roteiro por módulo (serviços, equivalentes open source, guias, exercícios, domínio do exame), validado em `content.validate_aws_roadmap` |
| `studio/codex_status.py` | aba Codex: lê `~/.codex` (modelos, último retrato de limites de uso das sessões, versão) e `codex login status`; nunca lê credenciais |
| `studio/weblinks.py` | validação na web dos links da biblioteca (HTTP 200, `<meta refresh>`, soft 404, título coerente), usada por `validate_content --links` |
| `studio/reviewers.py` | feedback de entrevistador para respostas escritas (Strategy): `CodexReviewer` chama o Codex CLI local com saída em JSON Schema; roda em segundo plano |
| `studio/store.py` | SQLite com tentativas, rascunhos, textos, feedbacks, respostas do quiz, plano do dia, leituras de guias e simulados; schema versionado (`PRAGMA user_version` + `MIGRATIONS`), backup diário e exportar/importar |
| `studio/mobile.py`, `studio/api/mobile.py` | versão mobile: o app sobe um segundo servidor em uma thread na porta `8765`, com `lan_guard` aplicando `lan_policy` e `BLOCKED_ON_LAN`; o mesmo backend serve uma SPA sem build, com cache e fila local para o offline. Os cartões são montados do conteúdo e revisados pelo agendamento Leitner |
| `studio/datagen.py` | gera os dados mockados com seed fixa em DuckDB e Parquet |
| `studio/validate_content.py` | validação do conteúdo (ver [Conteúdo e qualidade](conteudo.md)) |
| `studio/docs.py` | gera os catálogos desta pasta |
| `launcher/Delta.cs` → `Delta.exe` | app nativo: janela WinForms com WebView2 (perfil em `data/studio/webview2`), tela de abertura, instalação na primeira vez, servidor (`start.ps1 -NoBrowser`) sem janela num Job Object com `KILL_ON_JOB_CLOSE`, instância única, links externos no navegador padrão, barra de título escura e a ponte `chrome.webview.postMessage("open:data|backups|logs")` para abrir pastas no Explorer |
| `studio/static/` | interface: `app.js` (núcleo, roteador, editor, exercícios, Hoje), `views.js` (quiz, simulados, dados, progresso, Spark Lab, DataCamp), `study.js` (guias e biblioteca), `app.css` (tema Grafite) |

## Padrões de código

O código segue o padrão **Strategy** onde havia `if/elif` por tipo. Quem usa pede a estratégia a um registro e chama
o método; adicionar um tipo novo é escrever uma classe e registrá-la, sem tocar nos chamadores.

| Onde | Escolhido por | Contrato | Estratégias |
|---|---|---|---|
| `studio/engines` | `engine` do exercício | `run`, `check`, `validate`, `self_check`, `run_example`, `warm`, `start`/`stop`/`status` | `SqlEngine`, `PythonEngine`, `SparkEngine`, `TextEngine` |
| `sql_runner` | `check.mode` | `collect`, `explain_error`, `explain_mismatch` | `ResultMode`, `StateMode` |
| `spark_worker` | `mode` do job | `respond` | `RunJob`, `CheckJob` |
| `spark_worker` | `check.mode` | `evaluate` (as que comparam DataFrame usam *Template Method* em `DataFrameCheck.target`) | `ResultCheck`, `StateCheck`, `AssertCheck`, mais `PlanRule` para exigir ou proibir operadores do plano físico |
| `plan_items` | `kind` do item | `make`, `is_done`, `decorate` | `ExerciseItem`, `ReviewItem`, `QuizItem`, `GuideItem`, `MockItem`, `SparkLabItem`, `DataCampItem` |
| `planner` | ordem de prioridade | `candidates` (cadeia: a primeira fonte com guia não lido vence) | `RecentFailures`, `WrongQuizDecks`, `WeakTopics`, `PhaseStudy` |
| `reviewers` | provedor padrão da IA | `available`, `review` | `ProviderReviewer` (Claude ou Codex), `UnavailableReviewer` |
| `ai/providers` | provedor escolhido | `available`, `models`, `complete` | `ClaudeProvider`, `CodexProvider`, `UnavailableProvider` |
| `ai/tasks` | funcionalidade | `build` (prompt a partir do contexto) | dica, explicar erro, revisar código, quiz, guia, Spark Lab, simulado, coach, DataCamp, Playground, dados, chat |
| `static/ai.js` | rota da tela | `ROUTE_ACTIONS`: ações e contexto do painel de IA | uma entrada por tela |
| `api/quiz` | deck pedido | função de seleção | `review`, `mix`, deck |
| `validate_content` | flag da CLI | `(Options) -> int` | exercícios, `--guides`, `--i18n`, `--links` |
| `app.js` | `engine` / `kind` | mapas `ENGINES` e `PLAN_KINDS` (espelham os do servidor) | rótulo, linguagem do editor, nota, espera; rótulo, detalhes e destino do item |

Motores com runtime caro são marcados `heavy` (hoje, só o Spark): ligam sozinhos apenas com `auto_spark` ativo e a
validação completa deles só roda com `--spark`. Operações que um motor não suporta (executar texto) levantam
`EngineError`, que a API devolve como HTTP 400.

As docstrings seguem **reStructuredText** (estilo Sphinx: `:param:`, `:returns:`, `:raises:`, `:ivar:`, `:cvar:`).

## Progresso do aluno

O `onsite.db` guarda o progresso e nunca vai para o git. O schema é versionado: cada item de `store.MIGRATIONS` leva
o banco para a versão seguinte e roda uma única vez (`PRAGMA user_version`); uma mudança de schema entra como migração
nova no fim da lista, nunca editando as anteriores. Na subida do servidor e ao abrir a tela Hoje, `store.backup()`
guarda uma cópia do dia em `data/studio/backups/` (API de backup do SQLite, 14 dias). `GET /api/export` e
`POST /api/import` levam tudo em JSON; a importação guarda antes uma cópia do banco atual.

A migração 4 acrescenta as tabelas de revisão do celular:

| Tabela | Conteúdo |
|---|---|
| `card_reviews` | estado atual de cada cartão: caixa Leitner, próxima data (`due`), quantidade de revisões, lapsos e último horário |
| `card_log` | histórico de cada revisão, com cartão, se o aluno lembrou e horário |

`card_reviews` usa intervalos de 1, 2, 4, 8, 16 e 32 dias quando o aluno acerta; quando erra, o cartão volta para a
caixa 1 e vence no mesmo dia. A atividade diária soma `card_log` e o dia da primeira leitura de cada guia
(`guide_reads.first_ts`) às tentativas, respostas do quiz e textos salvos.

A migração 5 cria `client_events`: cada envio do celular (resposta do quiz, revisão de cartão) leva um `event_id` gerado
antes do primeiro envio, e o reenvio da fila offline de algo que o servidor já gravou é ignorado.

Pela porta do celular, o middleware também desliga `providers.TOOLS_ALLOWED` (um `ContextVar`) durante o pedido:
`providers.resolve` troca um provedor com ferramentas (Codex) pelo primeiro sem ferramentas (Claude com `--tools ""`),
tanto no `/api/ai/ask` quanto no revisor de respostas escritas.

## Integração contínua

`.github/workflows/ci.yml` roda a cada push na `main` e em PRs: ruff (sintaxe e pyflakes), `node --check`, dados
mockados, testes do app, os três validadores de conteúdo e a checagem de que `docs/` está em dia com o conteúdo. A
validação num Spark real (exercícios de Spark e Streaming) é um job sob demanda (*Run workflow* com `spark`).

## Como a correção funciona

- **SQL (modo resultado)**: roda a solução de referência e o código do aluno no mesmo banco limpo e compara o último
  `SELECT`. Nomes de coluna não importam; quantidade e ordem das colunas sim; a ordem das linhas só quando o exercício
  pede; números com tolerância de 0,01. Em caso de erro, mostra a primeira diferença e as duas tabelas.
- **SQL (modo estado)**: para exercícios de ETL e modelagem, roda o script e depois consultas de verificação sobre as
  tabelas criadas. Com `runs: 2`, o script roda duas vezes para provar idempotência.
- **Python**: testes escondidos; `eq(recebido, esperado)` mostra o diff.
- **Spark**: compara o DataFrame `result` com o da referência e, quando o exercício pede, inspeciona o **plano físico**
  (por exemplo, exige `BroadcastHashJoin` ou proíbe `BatchEvalPython`). Há também os modos estado (tabelas Delta) e
  asserções (arquivos escritos, número de partições). Os exercícios de **Streaming** rodam Structured Streaming de
  verdade com `trigger(availableNow=True)` sobre arquivos gerados no setup e são corrigidos pelo estado final do sink.
  Ao fim de cada job o worker para qualquer stream que tenha ficado ativo.
- **Texto** (system design, comportamental): autoavaliação pela rubrica, resposta modelo e, sob demanda, feedback de
  entrevistador pelo Codex (`studio/reviewers.py`).

As referências de correção ficam em cache: a primeira verificação calcula, as seguintes comparam direto. Na subida
do servidor, os motores leves aquecem esse cache em segundo plano (`ExecutionEngine.warm`).

## Plano do dia

O plano é gerado na primeira abertura do dia e congelado no banco, para não mudar enquanto você resolve. A fase vem da
data de início. Os exercícios são os próximos não resolvidos de cada trilha (ou revisão, se a trilha acabou). O guia de
estudo vem, nesta ordem, de um exercício reprovado nos últimos três dias, de um deck do quiz com erros recentes ou da
base da semana. O estado de cada item ("feito") é calculado a cada abertura pela estratégia do tipo, a partir da
atividade do dia (`DayActivity`) ou da marcação manual.

## Integração com o Spark Lab

A trilha original de notebooks (`notebooks/`, `curriculum.yaml`, `sparklab/`) continua funcionando no JupyterLab. O
delta lê o progresso dela (`data/progress.db`) para mostrar os módulos na tela Spark Lab e para contar dias ativos.
