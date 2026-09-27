# Como usar

## Instalar (uma vez)

Windows, PowerShell, na pasta do projeto:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```

O `setup.ps1` baixa um JDK 21 portátil (o Java do sistema não é alterado), `winutils`/`hadoop.dll`, cria o `.venv`,
instala PySpark 4, Delta Lake 4, DuckDB e o resto das dependências, e roda um teste rápido do Spark.

## Abrir

```powershell
powershell -ExecutionPolicy Bypass -File .\start.ps1
```

- **delta** em http://localhost:8000
- **JupyterLab** (trilha de notebooks do Spark Lab) em http://localhost:8888
- **Spark UI** em http://localhost:4040 enquanto houver uma sessão ativa

Na primeira abertura os dados mockados são gerados (segundos) e o Spark local liga em segundo plano (~30 s).
O status fica no canto inferior esquerdo.

## A rotina diária

![Hoje](img/today.png)

A tela **Hoje** monta o plano do dia a partir da fase em que você está:

| Semana | Foco |
|---|---|
| 1 | SQL e modelagem |
| 2 | Spark e ETL/ELT (+ um módulo do Spark Lab) |
| 3 | System design |
| 4 | Simulados e comportamental |
| depois | manutenção: um pouco de tudo |

Todo dia entram exercícios de SQL e Python, os exercícios da fase, um guia de estudo, um quiz de teoria e 30 minutos
de DataCamp. O guia de estudo é escolhido pelo que você errou: primeiro um exercício reprovado recentemente, depois os
decks do quiz com erros, depois a base da semana. A data de início do plano é ajustável na própria tela.

## Resolvendo exercícios

![Exercício de SQL](img/exercicio-sql.png)

- **Executar** (`Ctrl+Enter`) roda o código e mostra o resultado; **Verificar** (`Ctrl+Shift+Enter`) corrige.
- SQL roda no DuckDB, Python num processo isolado, Spark num Spark 4 local de verdade.
- Abas do enunciado: **Tabelas** (schema e amostra), **Dicas** (progressivas), **Estudo** (guias e leituras ligados ao
  exercício) e **Solução** (com a explicação "Como pensar").
- **EN / PT** no topo: enunciados em inglês, como na entrevista, ou traduzidos. Nomes de tabela, coluna e código
  nunca são traduzidos.
- O botão de cronômetro marca o tempo de entrevista do exercício.
- No exercício, a barra lateral recolhe para um trilho de ícones (modo foco).

System design e comportamental usam um editor de texto com modelo, rubrica do entrevistador e resposta modelo:

![System design](img/system-design.png)

## Estudo

![Estudo](img/estudo.png)

Em **Guias e biblioteca**: 40 guias em português, cada um com exemplos que rodam no próprio app (*Rodar aqui* ou
*Abrir no Playground*), pontos para levar à entrevista, pegadinhas, os exercícios que praticam o assunto e as
**referências** (autor, título e o trecho exato para ler).

![Guia](img/guia.png)

A **Biblioteca** tem 127 recursos com filtros por trilha, tipo e "só grátis":

![Biblioteca](img/biblioteca.png)

## Treino

- **Teoria**: quiz por deck, teclado 1-4 e Enter; os erros voltam no deck "Revisar erros".
- **Simulados**: loops cronometrados por empresa (Meta, Amazon, Airbnb, Uber, Netflix, Google). A barra do simulado
  mostra os itens e o relógio; ao encerrar, sai o placar.
- **Playground**: SQL, Python e Spark livres sobre os dados mockados.
- **Dados**: as tabelas, colunas e amostras.

![Simulados](img/simulados.png)

## Progresso

![Progresso](img/progresso.png)

Sequência de dias, heatmap de 26 semanas, progresso por trilha e nível, acerto no quiz, tentativas recentes e
histórico dos simulados. O progresso fica em `data/studio/onsite.db` (fora do git).

## Comandos úteis

```powershell
.venv\Scripts\python.exe -m pytest tests/test_studio.py -q          # testes do app
.venv\Scripts\python.exe -m studio.validate_content                 # valida exercícios (solução passa, código inicial não)
.venv\Scripts\python.exe -m studio.validate_content --spark spark   # inclui os exercícios de Spark
.venv\Scripts\python.exe -m studio.validate_content --guides        # guias (roda todos os exemplos) e biblioteca
.venv\Scripts\python.exe -m studio.validate_content --i18n          # traduções
.venv\Scripts\python.exe -m studio.datagen --force                  # regera os dados mockados
.venv\Scripts\python.exe -m studio.docs                             # regera os catálogos em docs/
```
