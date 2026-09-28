# Conteúdo e qualidade

## Números

| Conteúdo | Quantidade |
|---|---|
| Exercícios | 154: SQL 40, Python 23, Spark 20, Streaming 8, ETL/ELT 10, Modelagem 8, AWS 13, System Design 14, Comportamental 18 |
| Traduções para português | 154 exercícios e 94 perguntas |
| Guias de estudo | 54, com 80 exemplos executáveis e 250 referências |
| Biblioteca | 200 recursos, todos testados na web |
| Quiz de teoria | 94 perguntas em 7 decks (inclui AWS) |
| Simulados | 6 loops por empresa |
| Dados mockados | 28 tabelas, ~250 mil linhas |

## Onde fica e como adicionar

Tudo é YAML em `studio/content/`. O formato completo está em [studio/content/README.md](../studio/content/README.md).

| Arquivo | Conteúdo |
|---|---|
| `<trilha>.yaml` e `<trilha>.extra.yaml` | exercícios (enunciado, código inicial, solução, correção, dicas, explicação) |
| `i18n/pt/*.yaml` | traduções dos enunciados e do quiz |
| `guides/*.yaml` | guias de estudo |
| `library.yaml` | biblioteca curada |
| `theory.yaml` | quiz |
| `mocks.yaml` | simulados |
| `datacamp.yaml` | cursos do DataCamp |
| `aws_roadmap.yaml` | roteiro da aba AWS (módulos, equivalentes open source, domínios da certificação) |
| `TAGS.txt` | vocabulário de assuntos que liga exercícios, guias e biblioteca |

## Validações (o que garante a qualidade)

Nenhum conteúdo entra sem passar pelo validador (`python -m studio.validate_content`) e pelos testes (`pytest`):

1. **Exercícios**: a solução de referência passa na própria correção **e o código inicial não passa**, para cada um
   dos 154 (os de Spark e Streaming rodam num Spark real com `--spark`). Uma solução que retorna zero linhas é rejeitada.
2. **Traduções**: todo trecho entre crases (tabelas, colunas, valores) e todo bloco de código precisa ficar idêntico ao
   original; listas (rubricas, alternativas) mantêm tamanho e ordem.
3. **Guias**: todo exemplo roda (SQL precisa devolver linhas); exercícios citados precisam existir; no mínimo três
   referências por guia, cada uma com o capítulo ou seção a ler; links externos só pela biblioteca.
4. **Biblioteca, validada na web**: `python -m studio.validate_content --links` abre cada URL, exige HTTP 200 depois
   de redirecionamentos (inclusive `<meta refresh>`), reprova páginas de erro servidas com 200 ("404", "not found") e
   avisa quando o título da página não tem nada em comum com o título, autor ou assuntos do item. Sites que bloqueiam
   acesso automatizado (O'Reilly, Medium, a página de carreiras da Meta) são substituídos por outra página oficial do
   mesmo recurso ou descartados, assim como PDFs hospedados por terceiros sem origem clara. A primeira rodada achou
   três links da documentação do DuckDB que tinham mudado de endereço; foram atualizados.
5. **Testes**: a suíte do app cobre motores, runners, API, quiz, simulados, plano do dia (revisão espaçada, pontos
   fracos), progresso (migrações, backup, exportação), feedback de entrevistador, aba Codex, estudo e a ligação entre
   exercícios e guias. O CI roda tudo isso a cada PR.

## Critérios editoriais

- Enunciados em inglês com saída exata (colunas, arredondamento, desempate), como numa entrevista real.
- Dados com as armadilhas que o entrevistador cobra: duplicatas, nulos, órfãos, fins de semana sem cotação, skew.
- Dicas progressivas e explicação com abordagem, pegadinhas e follow-ups em português.
- Guias que explicam o *porquê*, terminam em "Como isso aparece na entrevista" e partem de fontes primárias: artigos
  originais (MapReduce, RDD, Spark SQL, Delta Lake, Lakehouse, Dataflow, Kafka, Dremel), livros de referência
  (Kleppmann, Kimball & Ross, Akidau, Reis & Housley, Ramalho) e textos de engenharia (Google SRE, Amazon Builders'
  Library, Winand, Confluent, Debezium).

## Como o material foi produzido

O conteúdo foi escrito por modelos de IA e verificado por máquina e por revisão:

- **Claude** (Anthropic): arquitetura, motores de execução, correção, interface, trilhas de SQL, Python e Spark, os 40
  guias, a biblioteca e todas as validações.
- **Codex** (OpenAI; modelos `gpt-5.6-luna` e `gpt-6-astra`), em paralelo: exercícios extras de SQL, Python e Spark,
  a trilha de Streaming, trilhas de ETL, modelagem, system design e comportamental, quiz, traduções, testes, telas
  secundárias e o restyle da interface. Os 12 exercícios de design e comportamental mais recentes foram escritos com
  busca na web, a partir de fontes públicas (documentação oficial, blogs de engenharia, os Leadership Principles da
  Amazon); as fontes foram testadas e entraram na biblioteca.
- Tudo passou pelos validadores acima. Um lote do quiz foi rejeitado por ter sido gerado a partir de um template e
  refeito à mão.

Revisar o material com olhar humano, principalmente as respostas modelo de system design e as histórias
comportamentais, continua sendo recomendado: elas são exemplos fortes, não a única resposta certa.
