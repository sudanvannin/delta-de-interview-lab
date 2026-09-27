# Conteudo do delta

Cada trilha e um arquivo YAML nesta pasta. O app le tudo na inicializacao.

- `sql.yaml`, `python.yaml`, `spark.yaml`, `etl.yaml`, `modeling.yaml`, `design.yaml`, `behavioral.yaml`
- `theory.yaml` (quizzes), `mocks.yaml` (simulados), `datacamp.yaml` (cursos)

Validar: `.venv\Scripts\python.exe -m studio.validate_content <trilha> [-v] [--spark]`
(roda a solucao de referencia, confere que passa no proprio check e que o `starter` NAO passa).

## Idioma
- `title`, `prompt`, `reference`, `rubric`, `template`, perguntas de quiz: **ingles** (e o idioma da entrevista).
- `hints`, `explain`, explicacoes de quiz: **portugues sem acentos** (ASCII), tom direto.

## Campos comuns (todo exercicio)
```yaml
- id: etl.cdc-apply          # <prefixo da trilha>.<slug>, unico
  title: Apply a CDC log      # curto
  level: easy | medium | hard
  engine: sql | python | spark | text   # obrigatorio em etl.yaml e modeling.yaml
  companies: [Amazon, Meta]   # onde esse tipo de pergunta aparece
  tags: [MERGE, CDC]
  minutes: 15                 # tempo alvo de entrevista
  prompt: |                   # markdown, ingles. Diga EXATAMENTE as colunas de saida, arredondamentos
    ...                       # (sempre 2 casas) e desempates. Termine com **Output:** ...
  hints: [...]                # 2-3 dicas progressivas, portugues
  explain: |                  # portugues: abordagem, armadilhas, follow-ups que o entrevistador faz
    ...
```

## engine: sql (DuckDB, dialeto parecido com PostgreSQL)
```yaml
  tables: [orders, order_items]   # tabelas mostradas no painel (ver studio/datagen.py -> TABLES)
  setup: |                         # opcional: SQL que roda antes (cria tabelas do exercicio)
  starter: |                       # codigo inicial no editor; NAO pode passar no check
  solution: |                      # solucao de referencia
  check:                           # opcional
    ordered: false                 # true = ordem das linhas importa
    mode: result | state           # result (padrao): compara o ultimo SELECT do script
    queries: [ "SELECT ... FROM minha_tabela ORDER BY 1" ]   # state: consultas rodadas DEPOIS do script
    runs: 2                        # state: roda o script N vezes (testa idempotencia)
    labels: ["dim_listing", ...]   # opcional: nome de cada query na mensagem de erro
```
Comparacao: nomes de coluna nao importam, quantidade e ordem das colunas sim; numeros com tolerancia 0.01.
Cada execucao e um banco novo em memoria com as tabelas mockadas como views somente leitura: crie tabelas
novas a vontade no setup/solucao.

## engine: python
```yaml
  starter: |      # assinatura + pass
  solution: |
  tests:
    - name: caso basico
      code: |
        eq(minha_funcao(1), 2)         # eq(recebido, esperado) mostra o diff; assert tambem vale
```
Use SEMPRE `code: |` (bloco), nunca codigo inline na mesma linha.

## engine: spark (PySpark 4, Spark local)
Variaveis prontas: `spark`, `F` (functions), `W`/`Window`, `T` (types), `WORK` (pasta temporaria) e cada tabela
como DataFrame (`orders`, `trips`, ...) e temp view. O aluno atribui o DataFrame final a `result`.
```yaml
  setup: |          # opcional, Python
  conf: {spark.sql.autoBroadcastJoinThreshold: -1}   # opcional, restaurado depois
  check:
    mode: result | state | assert
    ordered: false
    plan_contains: [BroadcastHashJoin]
    plan_excludes: [BatchEvalPython]
    state: 'spark.read.format("delta").load(WORK + "/dim")'   # state: expressao Python -> DataFrame
    assert: |                                                  # assert: codigo com asserts
```

## engine: text (system design, comportamental, modelagem conceitual)
```yaml
  template: |      # esqueleto markdown que abre no editor
  rubric: [...]    # 8-12 itens objetivos que o entrevistador procura (ingles)
  reference: |     # resposta modelo em markdown (ingles)
```

## theory.yaml
```yaml
decks:
  - id: spark
    title: Spark internals
    questions:
      - id: spark.q01
        q: "Which operation triggers a shuffle?"
        options: ["map", "filter", "groupByKey", "union"]
        answer: 2          # indice 0-based da correta
        explain: "portugues: por que a correta e correta e por que as outras nao"
```

## Guias de estudo (guides/*.yaml)
```yaml
guides:
  - id: sql.window-functions          # <trilha>.<slug>
    track: sql                        # sql|python|spark|etl|modeling|streaming|design|behavioral
    title: Window functions sem mistério
    minutes: 12                       # tempo de leitura
    summary: Uma frase.
    body: |                           # markdown PT-BR; SEM links externos (eles vem da biblioteca)
    examples:                         # rodam no app (botao Rodar aqui)
      - {title: ..., engine: sql|python|spark, code: |..., note: ...}
    takeaways: [...]                  # o que levar para a entrevista
    pitfalls: [...]                   # pegadinhas
    exercises: [sql.dau-rolling]      # exercicios que praticam o guia (aparecem na aba Estudo do exercicio)
    decks: [sql]                      # decks do quiz: um erro no quiz traz o guia para o plano do dia
    tags: [window functions]          # use os termos de TAGS.txt
```
Validar (roda todos os exemplos): `.venv\Scripts\python.exe -m studio.validate_content --guides [arquivo] [--spark]`

## Biblioteca (library.yaml)
Itens com `id, title, author?, kind (docs|book|course|practice|video|article|guide|tool), url (https), free,
level (essential|extra), tracks, topics, why`. Todo link novo deve ser testado (HTTP 200) antes de entrar.
