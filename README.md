# δ delta · DE interview lab

**A diferença entre hoje e a oferta.** Um app local para se preparar para entrevistas de Data Engineering em empresas
de fora (Meta, Amazon, Airbnb, Uber, Netflix, Google, Databricks): exercícios corrigidos na hora sobre dados realistas,
Spark de verdade rodando na sua máquina, guias de estudo com referências de fontes primárias e um plano diário de 4
semanas.

![Tela Hoje](docs/img/today.png)

## O que tem

| | |
|---|---|
| **154 exercícios** | SQL (40), Python (23), Spark (20), Streaming (8), ETL/ELT (10), Modelagem (8), AWS (13), System Design (14), Comportamental (18). Enunciados em inglês, com tradução para português em um clique. |
| **Correção automática** | SQL no DuckDB, Python em processo isolado com testes escondidos, Spark 4 local com Delta Lake (inclusive inspeção do plano físico) e Structured Streaming de verdade (watermark, dados atrasados, dedupe, `foreachBatch`, checkpoint). ETL testa o estado final das tabelas e roda duas vezes para provar idempotência. |
| **Aba AWS** | Roteiro de AWS para dados em 9 módulos (IAM, S3, Glue, Athena/Redshift, EMR, Kinesis/MSK, orquestração, governança, custo), cada serviço ligado ao equivalente open source, 9 guias, 13 exercícios que rodam sem conta AWS (avaliador de política IAM, shards do Kinesis, custo do Athena, CloudTrail em SQL, designs de arquitetura), quiz de 24 perguntas e o mapa da certificação AWS Data Engineer (DEA-C01). |
| **Apoio de IA em todas as telas** | Botão **IA** no topo, com Claude ou Codex (os CLIs já logados na máquina, sem chave de API): dica sem entregar a solução, explicação do erro da verificação, revisão de código, explicação do quiz, perguntas sobre guias, debrief de simulado, coach do dia, perguntas de entrevista sobre uma tabela e chat livre com o contexto da tela. |
| **Feedback de entrevistador** | System design e comportamental avaliados pela IA escolhida: veredito, nota, cada item da rubrica, o que faltou e perguntas de follow-up. |
| **54 guias de estudo** | Em português, com 80 exemplos executáveis, pontos para a entrevista, pegadinhas e **250 referências** a artigos originais (MapReduce, Spark, Delta, Dataflow, Kafka, CUPED), especificações (Delta, Iceberg), livros (Kleppmann, Kimball, Akidau, Kohavi, Ramalho), leis (LGPD, GDPR) e textos de engenharia (Google SRE, Amazon Builders' Library, Uber, Winand). |
| **Biblioteca curada** | 200 recursos com autor, todos testados na web (`validate_content --links`: HTTP 200 e título da página coerente). |
| **Abas IA e Codex** | Provedor padrão, modelo e esforço de cada um, histórico de pedidos; conta, plano e quanto resta da cota do Codex (lidos dos arquivos locais, sem gastar cota). |
| **Versão mobile** | Quiz, cartões, guias, respostas escritas, AWS e IA no celular, com modo offline e progresso sincronizado. |
| **Plano diário** | 4 semanas (SQL/modelagem, Spark/Streaming/ETL, system design, simulados), com revisão espaçada do que você já acertou (3, 7, 21 e 60 dias). O estudo do dia segue o que você errou e os seus pontos fracos. |
| **Seu progresso** | Cada acerto e erro fica salvo localmente, com backup diário automático e exportar/importar. |
| **Simulados** | Loops cronometrados por empresa, com placar. |
| **Quiz de teoria** | 94 perguntas em 7 decks (inclui AWS), com explicação e revisão dos erros. |
| **Dados mockados** | 28 tabelas (~250 mil linhas) de e-commerce, rede social, corridas, hospedagem, streaming, anúncios, RH e ETL bruto, com as armadilhas de propósito. |
| **Spark Lab** | A trilha original de notebooks Jupyter (8 módulos com correção por `check()`), integrada ao app. |

<table>
  <tr>
    <td><img src="docs/img/exercicio-sql.png" alt="Exercício de SQL"></td>
    <td><img src="docs/img/guia.png" alt="Guia de estudo"></td>
  </tr>
  <tr>
    <td><img src="docs/img/system-design.png" alt="System design"></td>
    <td><img src="docs/img/biblioteca.png" alt="Biblioteca"></td>
  </tr>
</table>

## Começar

O delta é um **aplicativo nativo do Windows**: dois cliques no **`Delta.exe`** (ou no atalho *delta* da Área de
Trabalho e do Menu Iniciar) e ele abre na própria janela, sem navegador, com o ícone δ na barra de tarefas. Na
primeira vez instala tudo sozinho (JDK portátil, `.venv`, PySpark, Delta, DuckDB). **Fechar a janela desliga tudo**,
inclusive o Spark (Java).

Por dentro, o `Delta.exe` é um app WinForms com o delta num WebView2 (o motor do Edge que já vem no Windows 11) e o
servidor rodando sem janela. Quem preferir o navegador ainda pode usar o terminal:

```powershell
powershell -ExecutionPolicy Bypass -File .\start.ps1   # instala na primeira vez, abre o delta (8000) no navegador e o JupyterLab (8888)
```

Para recompilar o app ou recriar os atalhos: `powershell -ExecutionPolicy Bypass -File .\launcher\build.ps1 -Shortcut`.
Detalhes em [docs/uso.md](docs/uso.md).

## Documentação

- [Como usar](docs/uso.md): rotina diária, atalhos, estudo, simulados
- [Arquitetura](docs/arquitetura.md): servidor, motores de execução, correção e plano
- [Conteúdo e qualidade](docs/conteudo.md): formato, validações e como o material foi produzido
- Catálogos gerados: [exercícios](docs/exercicios.md), [guias](docs/estudo.md), [biblioteca](docs/biblioteca.md),
  [quiz](docs/teoria.md), [dados](docs/dados.md)

## Estrutura

```
Delta.exe               aplicativo nativo do Windows (janela própria com WebView2; instala, abre e desliga tudo)
launcher/               código do app (Delta.cs), SDK do WebView2 (lib/), ícone e build.ps1
studio/                 o app delta
  server.py             fábrica do app FastAPI (studio.server:app)
  api/                  routers por domínio (exercícios, quiz, plano, estudo, ...)
  engines/              motores de execução (Strategy): SQL, Python, Spark, texto
  runners/              DuckDB, Python isolado, worker Spark
  planner.py            plano de 4 semanas e guia do dia
  plan_items.py         tipos de item do plano (Strategy)
  content/              exercícios, traduções, guias, biblioteca, quiz, simulados (YAML)
  static/               interface (JS puro + Monaco)
  datagen.py            dados mockados com seed fixa
  validate_content.py   validação de todo o conteúdo
  docs.py               gera os catálogos em docs/
sparklab/, notebooks/   trilha de notebooks do Spark Lab
tests/                  testes (app e soluções do Spark Lab)
docs/                   documentação
```

## Testes e validação

```powershell
.venv\Scripts\python.exe -m pytest tests/test_studio.py -q        # testes do app
.venv\Scripts\python.exe -m studio.validate_content --spark       # todos os exercícios, inclusive Spark
.venv\Scripts\python.exe -m studio.validate_content --guides      # guias (roda os exemplos) e biblioteca
.venv\Scripts\python.exe -m studio.validate_content --links       # testa na web cada link da biblioteca
.venv\Scripts\python.exe -m pytest tests/test_solutions.py        # soluções do Spark Lab (lento)
```

## Spark Lab (trilha de notebooks)

A trilha que deu origem ao projeto continua disponível no JupyterLab: 8 módulos, do setup ao projeto final medallion,
com exercícios corrigidos no notebook (`check("m03.ex2", resposta)`, `hint(...)`, `solution(...)`).

| # | Módulo | Exercícios |
|---|---|---|
| 00 | Setup e SparkSession | 1 |
| 01 | Fundamentos (RDD, lazy, schemas, formatos) | 5 |
| 02 | DataFrame API x Spark SQL | 5 |
| 03 | Joins e window functions | 5 |
| 04 | Performance (planos, partições, broadcast, skew/salting, cache, pruning, AQE) | 5 |
| 05 | Lakehouse com Delta (MERGE, time travel, schema evolution, OPTIMIZE, SCD2) | 5 |
| 06 | Structured Streaming (janelas, watermark, foreachBatch) | 3 |
| 07 | Projeto final: medallion bronze/silver/gold | 3 |

Para adicionar um exercício de notebook: escreva a solução em `sparklab/solutions/mXX.py` com
`@exercise("mXX.exN", hint=...)`, adicione em `curriculum.yaml` e em `scripts/lessons.py` e rode `pytest tests -k mXX`.

## Problemas comuns

- **`HADOOP_HOME and hadoop.home.dir are unset` ou erro ao escrever arquivos**: rode pelo `start.ps1` (ou `. .\env.ps1`).
- **Primeira sessão do Spark demora**: o Delta baixa os jars do Maven na primeira vez (ficam em `tools/ivy`).
- **Porta 4040 ocupada**: outra sessão Spark está aberta; a nova usa 4041.
- **Resetar os dados**: `python -m studio.datagen --force` (delta) e `python -m sparklab.datagen` (Spark Lab).
- **Resetar o progresso**: apague `data/studio/onsite.db`.
