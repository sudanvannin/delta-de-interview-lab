# Como usar

## Abrir o aplicativo

O delta é um **aplicativo nativo do Windows**. Dê dois cliques no **`Delta.exe`**, na pasta do projeto, ou no atalho
**delta** da Área de Trabalho ou do Menu Iniciar (ícone δ). Ele abre na própria janela, sem navegador.

- **Na primeira vez** o app abre a instalação numa janela do PowerShell: baixa um JDK 21 portátil (o Java do sistema
  não é alterado), `winutils`/`hadoop.dll`, cria o `.venv`, instala PySpark 4, Delta Lake 4, DuckDB e o resto das
  dependências e roda um teste rápido do Spark. Leva alguns minutos e precisa de internet só dessa vez.
- **Depois**, o app mostra uma tela de abertura enquanto o servidor sobe (uns 10 segundos) e entra direto no delta.
  O servidor e o JupyterLab rodam sem janela; o log fica em `data/studio/logs/desktop.log`.
- **Se o delta já estiver aberto**, abrir de novo só traz a janela para a frente.
- **Fechar a janela desliga tudo**: servidor, JupyterLab e o Spark local (Java). Nada fica rodando escondido, porque
  os processos ficam presos a um Job Object do Windows.
- **Coisas de app**: barra de título escura, tamanho e posição da janela lembrados, links externos (biblioteca,
  documentação, JupyterLab) abrindo no navegador padrão, downloads (exportar progresso) e seletor de arquivos
  (importar) nativos, e, no painel *Seus dados*, botões que abrem as pastas de dados e de backups no Explorer.

Por dentro, o `Delta.exe` é um app WinForms com o delta num WebView2 (o motor do Edge, que já vem no Windows 11; sem
ele, o app cai para o navegador padrão). É gerado por `launcher\build.ps1` com o compilador C# do Windows e o SDK do
WebView2 (`launcher\lib`); rode `powershell -ExecutionPolicy Bypass -File .\launcher\build.ps1 -Shortcut` para
recompilar e recriar os atalhos. Pelo terminal, `powershell -ExecutionPolicy Bypass -File .\start.ps1` abre o delta no
navegador, como antes (só a instalação: `.\setup.ps1`).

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
| 2 | Spark, Streaming e ETL/ELT (+ um módulo do Spark Lab) |
| 3 | System design |
| 4 | Simulados e comportamental |
| depois | manutenção: um pouco de tudo |

Todo dia entram exercícios de SQL e Python, os exercícios da fase, um guia de estudo, um quiz de teoria e 30 minutos
de DataCamp. O guia de estudo é escolhido pelo que você errou: primeiro um exercício reprovado recentemente, depois os
decks do quiz com erros, depois os seus pontos fracos (assuntos com menor taxa de acerto) e por fim a base da semana. A
data de início do plano é ajustável na própria tela.

**Revisão espaçada.** Resolver uma vez não basta: o plano começa com até duas **revisões** de exercícios que você já
acertou, para refazer do zero (o editor abre no código inicial). Cada exercício volta 3, 7 e 21 dias depois da última
aprovação e, dali em diante, a cada 60 dias. Se você erra um exercício que já tinha acertado, ele volta no dia
seguinte, na frente dos outros.

## Resolvendo exercícios

![Exercício de SQL](img/exercicio-sql.png)

- **Executar** (`Ctrl+Enter`) roda o código e mostra o resultado; **Verificar** (`Ctrl+Shift+Enter`) corrige.
- SQL roda no DuckDB, Python num processo isolado, Spark num Spark 4 local de verdade.
- Abas do enunciado: **Tabelas** (schema e amostra), **Dicas** (progressivas), **Estudo** (guias e leituras ligados ao
  exercício) e **Solução** (com a explicação "Como pensar").
- Na aba **Estudo**, o guia abre ali mesmo, ao lado do seu código. **Página completa** leva ao guia inteiro (com os
  exemplos para rodar), e o botão **Voltar ao exercício** no topo traz você de volta com o código como estava.
- Autocomplete: no SQL, `alias.` lista as colunas daquela tabela, e as colunas das tabelas da consulta aparecem
  primeiro; no PySpark, depois do ponto aparecem os métodos de DataFrame, de Column, de `spark.read`/`write`/
  `writeStream` e de `F.`/`W.`/`T.`, e `F.col("` sugere nomes de coluna; no Python, os métodos de `str`, `list` e
  `dict` e os de `collections`, `heapq`, `itertools` etc.
- **EN / PT** no topo: enunciados em inglês, como na entrevista, ou traduzidos. Nomes de tabela, coluna e código
  nunca são traduzidos.
- O botão de cronômetro marca o tempo de entrevista do exercício.
- No exercício, a barra lateral recolhe para um trilho de ícones (modo foco).

System design e comportamental usam um editor de texto com modelo, rubrica do entrevistador e resposta modelo. O botão
**Pedir feedback** manda a sua resposta para a IA escolhida (Claude ou Codex, pelo CLI da máquina, sem chave de API),
que responde como um entrevistador sênior em cerca de um minuto: veredito (de *strong hire* a *no hire*), nota, cada item da rubrica
(cobriu, parcial, faltou) com comentário, o que faltou, perguntas de follow-up para treinar e próximos passos. O
feedback fica salvo na aba **Feedback** e avisa quando a resposta mudou depois dele. Provedor, modelo e esforço vêm
da aba **IA**.

![System design](img/system-design.png)

## Estudo

![Estudo](img/estudo.png)

Em **Guias e biblioteca**: 54 guias em português, cada um com exemplos que rodam no próprio app (*Rodar aqui* ou
*Abrir no Playground*), pontos para levar à entrevista, pegadinhas, os exercícios que praticam o assunto e as
**referências** (autor, título e o trecho exato para ler).

![Guia](img/guia.png)

A **Biblioteca** tem 200 recursos, todos testados na web, com filtros por trilha, tipo e "só grátis":

![Biblioteca](img/biblioteca.png)

## AWS

A aba **AWS** (em Estudo) é um roteiro de AWS para engenharia de dados, pensado para quem já domina Spark, Kafka,
Airflow e SQL:

- **O que você já sabe, na AWS**: cada serviço ligado ao equivalente open source (Glue Data Catalog ≈ Hive
  Metastore, Athena ≈ Trino, Kinesis ≈ Kafka, MWAA ≈ Airflow...).
- **9 módulos** na ordem de estudo: fundamentos e IAM, S3 como data lake, Glue e catálogo, Athena e Redshift, EMR,
  streaming com Kinesis e MSK, orquestração, segurança e governança, custo e operação. Cada módulo tem os serviços, o
  guia, os exercícios, uma pergunta típica de entrevista e o botão *Treinar com a IA*.
- **Exercícios sem conta AWS** (13): a lógica dos serviços em Python e SQL (avaliador de política IAM,
  dimensionamento de shards do Kinesis, custo do Athena por bytes lidos, partições do Glue, logs do CloudTrail e do
  S3) e designs de arquitetura com feedback da IA.
- **Quiz de AWS** (24 perguntas no estilo da certificação) e o mapa dos 4 domínios da **AWS Certified Data
  Engineer - Associate (DEA-C01)**, com os pesos do guia oficial do exame.
- **Recursos oficiais**: documentação da AWS e lentes do Well-Architected, todos testados na web.

AWS entra no plano nas semanas 2 e 3 e na manutenção. No painel de IA da aba, o *Tutor de AWS* monta plano de
estudo, faz perguntas de entrevista e explica serviços comparando com o que você já sabe.

## Treino

- **Teoria**: quiz por deck, teclado 1-4 e Enter; os erros voltam no deck "Revisar erros".
- **Simulados**: loops cronometrados por empresa (Meta, Amazon, Airbnb, Uber, Netflix, Google). A barra do simulado
  mostra os itens e o relógio; ao encerrar, sai o placar.
- **Playground**: SQL, Python e Spark livres sobre os dados mockados.
- **Dados**: as tabelas, colunas e amostras.

![Simulados](img/simulados.png)

## Progresso

![Progresso](img/progresso.png)

Sequência de dias, heatmap de 26 semanas, progresso por trilha e nível, acerto no quiz, tentativas recentes,
histórico dos simulados, **pontos fracos** (os assuntos com menor taxa de acerto, com exercícios e o guia para atacar
cada um) e quantas revisões estão pendentes.

## Apoio de IA (Claude ou Codex)

Toda tela tem o botão **IA** na barra do topo. Ele abre um painel com as ações de IA daquela tela e um campo para
perguntar qualquer coisa; a IA recebe o contexto da tela (enunciado, seu código, o resultado da verificação, o guia
aberto). No topo do painel você escolhe quem responde: **Claude** (o Claude Code desta máquina) ou **Codex**.

| Tela | O que a IA faz |
|---|---|
| Hoje e Progresso | Coach: as 3 prioridades do dia, o foco da semana e um risco que você está ignorando, a partir do seu progresso real |
| Exercício de código | **Dica** sem entregar a solução, **Explicar o erro** da última verificação, **Revisar meu código** (compara com a referência só depois que você passa) |
| System Design e Comportamental | **Pedir feedback** (rubrica item a item) e perguntas sobre como estruturar a resposta |
| Teoria | Explicar a pergunta que você acabou de responder, com exemplo e o porquê da alternativa errada |
| Guias e Spark Lab | Perguntas sobre o guia ou o módulo, respondidas com base no texto e nas referências |
| Simulados | Debrief do último simulado, como o entrevistador daria |
| Dados | Três perguntas de entrevista sobre a tabela aberta, para praticar no Playground |
| Playground | Explicar o código, o resultado, o erro ou o plano físico |
| Estudo e DataCamp | Qual guia ler agora e quais os próximos cursos |

Os botões também aparecem onde fazem mais falta: *Dica IA* na barra do exercício, *Explicar o erro* ou *Revisar meu
código* no resultado da verificação, *Explicar com IA* no quiz e *Perguntar à IA* no guia.

A aba **IA** (em Recursos) define o provedor padrão, o modelo e o esforço de cada um (Claude: Sonnet, Opus, Fable ou
Haiku; Codex: os modelos da sua conta) e mostra o histórico dos pedidos. As respostas levam de 10 a 60 segundos. As
chamadas rodam sem ferramentas, sem acesso aos seus arquivos e sem guardar sessão; cada pedido usa a sua assinatura do
Claude ou a sua cota do Codex.

## Codex

A aba **Codex** (em Recursos) mostra se o Codex desta máquina está instalado e conectado, o plano da conta, quanto
resta da janela de 5 horas e da semanal (com o horário em que cada uma reinicia), os modelos disponíveis e o
histórico de feedbacks pedidos pelo delta. Ali também se escolhe o modelo e o esforço do botão **Pedir feedback**.
Tudo é lido dos arquivos locais do Codex (`~/.codex`); abrir a aba não gasta cota. O retrato de uso é o da última
execução do Codex nesta máquina.

## Celular

O delta tem uma versão para celular com o que não exige escrever e executar código. No PC, abra **Recursos > Celular**
ou a rota `#/celular` e clique em **Ligar acesso pelo celular**. O delta sobe um segundo servidor na porta `8765`,
visível nas interfaces da rede local, e mostra um QR code com o endereço do PC e a chave de pareamento.

1. Deixe o celular na mesma rede Wi-Fi do PC. O PC também pode estar ligado ao roteador por cabo.
2. Na primeira vez, permita que o Python use a rede quando o Windows perguntar. Permita em redes privadas.
3. Leia o QR code com a câmera e abra o endereço. A chave fica no fragmento `#pair=`, que não é enviado ao servidor.
4. Se quiser, instale o app: no iPhone, Safari > Compartilhar > **Adicionar à Tela de Início**; no Android, Chrome >
   menu > **Instalar app**.

No celular, as abas são **Hoje**, **Quiz**, **Cartões**, **Estudo** e **Mais**, além do botão **IA**. Hoje separa o
que dá para fazer no celular do que precisa ser feito no PC. Exercícios de SQL, Python e Spark aparecem para leitura,
mas não executam código. O celular também oferece quiz por deck, explicações com IA, guias que podem ser marcados como
lidos, respostas escritas de system design, comportamental e AWS com rubrica, autoavaliação, feedback de entrevistador
por IA e resposta modelo, o roteiro AWS com tutor, conversa com a IA e progresso.

Os **Cartões** usam revisão Leitner, com intervalos de 1, 2, 4, 8, 16 e 32 dias. Eles são gerados dos pontos-chave e
pegadinhas dos guias, das rubricas de design e comportamental e do roteiro AWS. A atividade do dia também conta cartões
revisados e guias lidos.

### Offline e segurança

Sem conexão com o PC, o celular mostra o que já foi aberto e guarda localmente respostas do quiz, revisões de cartões,
guias lidos e respostas escritas. Quando a conexão volta, a fila é enviada automaticamente ou pelo botão de
sincronização em **Mais**. O chat de IA mantém seu histórico no celular, mas a IA continua rodando no PC.

A porta `8765` recusa pedidos sem a chave. Mesmo com a chave, ela bloqueia execução de código, Spark, importação,
recarga, configurações e o controle do acesso pelo celular. A chave segue no cabeçalho `X-Delta-Token` depois do
pareamento. Mantenha o QR code privado e deixe o PC com o delta aberto para usar o celular.

Pedidos de IA que chegam pelo celular usam só o **Claude**, que roda sem ferramenta nenhuma. O Codex, mesmo com
sandbox somente leitura, consegue ler arquivos do PC, então fica restrito ao PC; se o Codex for o provedor padrão, o
celular usa o Claude no lugar (e avisa se o Claude não estiver instalado).

### Fora de casa e solução de problemas

Se o PC e o celular estiverem em redes diferentes, instale o **Tailscale** nos dois. O endereço `100.x` aparece como
uma opção na tela Celular e permite usar o app fora de casa, desde que o PC esteja ligado e o Tailscale conectado.

- Se o Windows tratar o Wi-Fi como rede pública, mude-o para rede privada e permita o Python no firewall para redes
  privadas. Não abra a porta para a internet pública.
- Se o endereço não abrir, confira se os dois aparelhos estão na mesma rede, se o PC está ligado e tente outro endereço
  exibido na tela. Redes de convidados podem impedir que os aparelhos se encontrem.
- Se a chave foi trocada ou o celular foi despareado, leia o QR code novamente. O botão **Trocar a chave** desconecta
  os celulares pareados antes.

## Seus dados

Tudo o que você faz fica salvo em `data/studio/onsite.db` (SQLite, fora do git): cada verificação com acerto ou erro,
tempo e motivo da reprovação, rascunhos do editor, respostas do quiz, textos de design e comportamental com a
autoavaliação e o feedback, itens marcados no plano, guias lidos e simulados.

- **Backup automático**: uma cópia por dia em `data/studio/backups/` (as últimas 14).
- **Exportar e importar**: no painel *Seus dados*, na tela Progresso, para guardar ou levar o progresso para outra
  máquina. Importar substitui o progresso atual e guarda antes uma cópia dele em `backups/`.
- O schema do banco é versionado: atualizações do app migram o seu banco sem perder nada.

## Comandos úteis

```powershell
.venv\Scripts\python.exe -m pytest tests/test_studio.py -q          # testes do app
.venv\Scripts\python.exe -m studio.validate_content                 # valida exercícios (solução passa, código inicial não)
.venv\Scripts\python.exe -m studio.validate_content --spark spark   # inclui os exercícios de Spark
.venv\Scripts\python.exe -m studio.validate_content --guides        # guias (roda todos os exemplos) e biblioteca
.venv\Scripts\python.exe -m studio.validate_content --i18n          # traduções
.venv\Scripts\python.exe -m studio.validate_content --links         # testa na web cada link da biblioteca
.venv\Scripts\python.exe -m studio.datagen --force                  # regera os dados mockados
.venv\Scripts\python.exe -m studio.docs                             # regera os catálogos em docs/
```
