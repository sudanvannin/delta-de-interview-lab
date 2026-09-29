# AGENTS.md: contexto do projeto para agentes de IA

> Leia isto antes de abrir qualquer arquivo. O repositório tem ~630 mil tokens de texto versionado, e quase tudo é
> conteúdo YAML e docs gerados. Com o mapa abaixo você trabalha lendo menos de 5% disso.

## O que é

**delta**: app local de preparação para entrevistas de Data Engineering (Meta, Amazon, Uber, Netflix, Airbnb,
Databricks), para um usuário brasileiro no Windows. Conteúdo em inglês (enunciados, como na entrevista) com tradução
para PT-BR. A interface e as explicações são em PT-BR.

- **App nativo do Windows**: `Delta.exe` é uma janela WinForms com WebView2 que sobe o servidor sem janela.
- **Backend**: FastAPI + DuckDB (SQL), Python isolado em subprocesso e Spark 4 + Delta num worker.
- **Frontend**: JS puro, sem build, com o editor Monaco via CDN.
- **Conteúdo**: 154 exercícios (sql 40, python 23, spark 20, streaming 8, etl 10, modeling 8, aws 13, design 14,
  behavioral 18), 54 guias, 200 itens de biblioteca, quiz com 94 perguntas em 7 decks e 6 simulados.
- **IA**: em todas as telas via CLIs locais (Claude Code ou Codex), sem chave de API.
- **Repositório**: privado, `github.com/sudanvannin/delta-de-interview-lab`.

## Comandos

```powershell
.venv\Scripts\python.exe -m pytest tests/test_studio.py -q          # 141 testes (~80 s)
.venv\Scripts\python.exe -m studio.validate_content [trilhas]       # schema + solução passa e starter falha (SQL/Python)
.venv\Scripts\python.exe -m studio.validate_content --spark spark streaming   # exercícios Spark num Spark real (~4 min)
.venv\Scripts\python.exe -m studio.validate_content --guides [arquivo]        # guias: roda cada exemplo
.venv\Scripts\python.exe -m studio.validate_content --i18n [trilhas]          # traduções PT
.venv\Scripts\python.exe -m studio.validate_content --links [prefixo-id]      # testa na web os links da biblioteca
.venv\Scripts\python.exe -m ruff check studio tests sparklab scripts          # lint (E9 + pyflakes)
node --check studio\static\app.js                                             # sintaxe de cada JS
.venv\Scripts\python.exe -m studio.docs                                       # regenera docs/*.md de catálogo (o CI exige que estejam em dia)
powershell -ExecutionPolicy Bypass -File .\launcher\build.ps1 [-Shortcut]     # recompila Delta.exe (+ atalhos)
powershell -ExecutionPolicy Bypass -File .\start.ps1                          # modo navegador: app :8000, Jupyter :8888
```

Antes de commitar: pytest, os validadores das áreas tocadas, ruff, `node --check` e `studio.docs` se o conteúdo mudou.
O CI (`.github/workflows/ci.yml`) roda tudo isso em PRs. A validação com Spark é job manual (`workflow_dispatch`).

## Orçamento de tokens: o que NÃO ler inteiro

| Arquivo | ~ktok | Em vez de ler |
|---|---|---|
| `scripts/lessons.py` | 25 | gera os notebooks do Spark Lab; raramente relevante |
| `docs/estudo.md`, `docs/exercicios.md`, `docs/biblioteca.md`, `docs/teoria.md`, `docs/dados.md` | 9-21 | **gerados** por `studio.docs`; nunca edite à mão |
| `studio/content/*.yaml` (exercícios), `guides/*.yaml`, `theory.yaml`, `library.yaml`, `i18n/pt/*.yaml` | 10-21 cada | consulte pelo catálogo (abaixo) ou `grep -n "id: <id>"` e leia só o bloco |
| `studio/static/app.js` | 19 | núcleo da UI; use grep (`function view`, `ROUTES`, `ENGINES`, `PLAN_KINDS`) |
| `studio/static/views.js` | 13 | quiz, simulados, dados, Spark Lab, DataCamp, progresso; grep por `function view` |
| `studio/store.py`, `studio/datagen.py` | 7-9 | grep pela função |

Consultar o conteúdo sem abrir YAML:

```powershell
.venv\Scripts\python.exe -c "from studio import content; c=content.load(); print(c.errors); e=c.exercises['sql.dup-emails']; print({k: e[k] for k in ('track','engine','level','tags')})"
```

`content.load()` devolve um `Catalog` com `exercises`, `guides`, `library`, `questions`, `theory`, `mocks`,
`datacamp`, `pt_exercises`, `pt_questions`, `aws` (o roteiro) e `errors`.

## Mapa do código

| Caminho | Papel |
|---|---|
| `studio/server.py` | fábrica do app: lifespan (dados, backup do progresso, catálogo, motores), handler de `EngineError`, cache dos estáticos |
| `studio/api/*.py` | um `APIRouter` por domínio: `system`, `exercises` (run/check/writeup/feedback), `quiz`, `plan` (hoje/progresso/Spark Lab), `practice` (simulados/DataCamp), `study` (guias/biblioteca), `codex`, `ai`, `aws`; `deps.py` guarda o estado (catálogo) e utilidades |
| `studio/engines/` | Strategy de motor: `ExecutionEngine` com `SqlEngine`, `PythonEngine`, `SparkEngine` (`heavy`) e `TextEngine`, via `registry` |
| `studio/runners/` | execução: `sql_runner` (DuckDB em memória, `CheckMode` result/state), `py_runner`+`py_harness` (subprocesso), `spark_runner` (gerencia o worker) + `spark_worker` (`JobMode`, `SparkCheck` result/state/assert, `PlanRule`), `common.compare` |
| `studio/content.py` | carrega e valida o conteúdo; constantes `TRACKS`, `GUIDE_TRACKS`, `DECKS`, `LIBRARY_KINDS` |
| `studio/validate_content.py` | CLI de validação (`MODES`: padrão, `--guides`, `--i18n`, `--links`) |
| `studio/planner.py` + `plan_items.py` | plano de 4 semanas (`PHASES`), tipos de item (Strategy `PlanItemKind`), guia do dia (cadeia de `GuideSource`) |
| `studio/spaced.py`, `insights.py` | revisão espaçada (3/7/21/60 dias) e pontos fracos por tag |
| `studio/store.py` | SQLite do progresso; schema versionado em `MIGRATIONS` (`PRAGMA user_version`), backup diário, exportar/importar |
| `studio/ai/` | IA: `providers` (Claude via `claude -p`, Codex via `codex exec`), `tasks` (uma `AITask` por funcionalidade), `settings`, `service` (jobs em thread) |
| `studio/reviewers.py` | feedback de entrevistador para exercícios de texto (`ProviderReviewer`, JSON Schema, fallback sem schema) |
| `studio/codex_status.py` | aba Codex: lê `~/.codex` (modelos, limites de uso) sem gastar cota; nunca lê `auth.json` |
| `studio/weblinks.py` | validação na web dos links (HTTP 200, meta refresh, soft 404, título) |
| `studio/datagen.py` | 28 tabelas mockadas, seed fixa, `DATA_VERSION`; DuckDB + Parquet em `data/studio` |
| `studio/static/` | `app.js` (núcleo, roteador `ROUTES`, `ENGINES`, `PLAN_KINDS`, exercícios, Hoje, Playground), `views.js`, `study.js`, `ai.js` (painel de IA, `ROUTE_ACTIONS`), `aws.js`, `codex.js`, `app.css` (tema Grafite) |
| `launcher/Delta.cs` → `Delta.exe` | app nativo WinForms + WebView2 (`launcher/lib`); servidor em Job Object `KILL_ON_JOB_CLOSE`; instância única; ponte `chrome.webview.postMessage("open:data|backups|logs")` |
| `sparklab/`, `notebooks/`, `curriculum.yaml` | trilha antiga de notebooks (Jupyter), integrada na tela Spark Lab |
| `studio/mobile.py` | servidor LAN na porta 8765, política de acesso e geração/agendamento dos cartões Leitner |
| `studio/api/mobile.py` | endpoints de pareamento, tela Hoje, cartões e conteúdo disponível no celular |
| `studio/static/mobile/` | SPA mobile sem build: Hoje, Quiz, Cartões, Estudo, respostas escritas, AWS, IA, progresso, cache e fila offline |
| `studio/static/phone.js` | tela Celular no PC: liga o servidor LAN, escolhe endereço, gera QR code e troca a chave |
| `tests/test_studio.py` | todos os testes do app (fixtures `api_client` com Spark stub, `scratch`, `fake_ai`) |

## Padrões (siga ao estender)

O código usa **Strategy + registro** em vez de `if/elif` por tipo. Docstrings em **reStructuredText** (`:param:`,
`:returns:`, `:raises:`), em português sem acento no código.

| Para adicionar | Faça |
|---|---|
| motor de execução | subclasse de `ExecutionEngine` em `studio/engines/`, registrar em `engines/__init__.py`; espelhar em `ENGINES` do `app.js` |
| exercício | bloco no YAML da trilha (`<trilha>.yaml` ou `<trilha>.<qualquer>.yaml`), tradução em `i18n/pt/`, rodar `validate_content <trilha>` e `--i18n` |
| trilha | entrada em `TRACKS` (`content.py`), `TRACK_ICON` (`app.js`), fases em `planner.PHASES` |
| guia | `guides/*.yaml` com ≥3 `references` (`ref` = id da biblioteca + `where`), exemplos que rodam; `--guides` |
| item da biblioteca | `library.yaml` com id único; **testar com `--links <id>`** (HTTP 200) antes de citar |
| tipo de item do plano | `PlanItemKind` em `plan_items.py` + entrada em `PLAN_KINDS` (`app.js`) |
| tarefa de IA | `AITask` em `studio/ai/tasks.py` (+ `TASKS`), ação em `ROUTE_ACTIONS` (`ai.js`), payload no teste `test_every_ai_task_builds_a_prompt_from_server_context` |
| tela | `A.registerView(/^#\/rota$/, fn)` num JS estático; script em `index.html` com `?v=delta-N` (suba o N) |
| coluna/tabela no SQLite | **nova** migração no fim de `store.MIGRATIONS`; nunca edite as antigas |

## Armadilhas conhecidas (já custaram tempo)

- **Porta 8765** (celular): tudo que for novo e perigoso precisa entrar em `BLOCKED_ON_LAN`; teste com
  `TestClient(app, base_url="http://testserver:8765")`. Por ela, a IA só usa provedor sem ferramentas
  (`providers.TOOLS_ALLOWED`/`resolve`): o Codex lê arquivos do PC mesmo em sandbox somente leitura.
- **YAML**: item de lista com `": "` sem aspas vira dicionário e quebra a página (`- Planeje backfill: x`). Use aspas.
  O validador pega em takeaways, pitfalls, hints, rubric e options.
- **Traduções**: todo trecho entre crases e todo bloco de código deve ficar idêntico ao inglês; listas mantêm tamanho.
- **Exercício**: a solução passa e o **starter precisa falhar**; SQL em modo `result` não pode devolver 0 linhas.
- **Windows**: `.ps1` precisa ser ASCII (PowerShell 5.1 estraga UTF-8 sem BOM). `localhost` tenta IPv6 primeiro e o
  servidor escuta só em IPv4, custando ~2 s por chamada; em checagens, use `127.0.0.1`.
- **Shell**: heredocs no bash do Windows quebram com aspas; escreva scripts num arquivo e rode. Em PowerShell 5.1,
  aspas duplas dentro de argumentos para executáveis nativos (ex.: `git commit -m`) quebram; use `git commit -F arquivo`.
  `\n` dentro de strings Python geradas por patch vira quebra de linha real.
- **C# do launcher**: `csc.exe` do .NET Framework = C# 5 (sem `$""`, `?.`, `nameof`); compile com `/codepage:65001`.
- **Spark**: o `collect()` do PySpark converte timestamps para o fuso local; o worker devolve em UTC (`_as_utc`).
  Streams ativos são parados ao fim de cada job. A thread de aquecimento do SQL tem que parar no shutdown (senão o
  DuckDB aborta o processo: exit 134 no CI).
- **Corridas**: ao expor estado de job + dado gravado, leia o estado **antes** do dado (bug real do feedback no CI).
- **Claude CLI com `--json-schema`** às vezes esgota tentativas (`error_max_structured_output_retries`); o revisor já
  tem fallback. Prompts em PT sem acento fazem o modelo responder sem acento: escreva prompts com acentos.
- **Links**: Medium e páginas de carreira (Meta) bloqueiam bots; o validador reprova `soft 404` e segue `meta refresh`.

## Dados e segurança

- `data/` é gitignored: `data/studio/onsite.db` guarda **o progresso real do usuário**, com backups diários em
  `data/studio/backups/`. Não apague nem sobrescreva; teste com `ONSITE_STORE_DB` apontando para um arquivo temporário.
  Evite "Verificar" no app real durante testes, porque grava tentativa no histórico dele.
- Nunca commitar `data/`, `.venv/`, `tools/` (JDK/winutils), credenciais ou `~/.codex/auth.json`.
- IA: prompts rodam nos CLIs com a conta do usuário (gasta a cota dele). Nos testes, use `FakeAIProvider` e nunca
  chame o CLI real. Chamadas reais só para smoke tests pontuais.

## Fluxo de trabalho e preferências do usuário

- O usuário escreve em PT-BR, informal. Responda em PT-BR, direto.
- **Delegue conteúdo em volume ao Codex CLI** (`codex --search exec -m <modelo> -c model_reasoning_effort="<esforço>"
  -C <repo> --skip-git-repo-check -o out.md - < brief.md`): `gpt-6-astra` para qualidade, `gpt-5.6-luna` para volume,
  atento à cota (a aba Codex mostra). Um arquivo de saída por agente, comando de validação obrigatório no brief, e
  **revise por amostragem**: um lote de quiz gerado por template já foi rejeitado.
- Commits graduais, uma branch por funcionalidade, PR com descrição do que foi verificado. Os PRs estão empilhados:
  #1 (refactor) ← #2 (melhorias) ← #3 (conteúdo web + aba Codex) ← #4 (IA) ← #5 (AWS) ← #6 (app nativo); mergear o
  mais recente leva todos. Mensagens de commit em PT sem acento, com o trailer de coautoria do agente.
- Verifique de verdade antes de afirmar: rode os validadores e testes, e para UI abra o app (o DevTools Protocol do
  WebView2 funciona com `WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS=--remote-debugging-port=9333`).

## Pendências conhecidas

- Dividir `app.js` e `views.js` em módulos ES e trocar os `style="..."` inline por classes CSS.
- Sem testes de frente (um smoke com Playwright ou CDP ajudaria).
- A validação com Spark no CI é só manual.
