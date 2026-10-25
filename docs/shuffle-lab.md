# Laboratório de shuffle

Um experimento para aprender, rodando tudo local, **como medir e evitar shuffle no Spark**: 11 experimentos em que a
mesma pergunta é respondida de dois jeitos (antes x depois), com os bytes de shuffle medidos e o resultado conferido
(as duas versões têm que dar a mesma resposta).

- **Notebook:** `notebooks/08_shuffle_lab.ipynb` (módulo 08 do Spark Lab, com 3 exercícios corrigidos por `check()`)
- **Terminal:** `python -m sparklab.shuffle` roda tudo e imprime um resumo
- **Código:** `sparklab/shuffle/` (base, medidor e experimentos)

## Rodar

Windows, PowerShell, na pasta do projeto (depois do `setup.ps1`):

```powershell
. .\env.ps1
.venv\Scripts\python.exe -m sparklab.shuffle                 # os 11 experimentos (~5 min)
.venv\Scripts\python.exe -m sparklab.shuffle --only 1,8 --plans  # só alguns, mostrando o plano final
.venv\Scripts\python.exe -m sparklab.shuffle.data --orders 20000000  # base maior (padrão: 5 milhões)
```

Linux/macOS: os mesmos comandos com `.venv/bin/python`. Ou abra o notebook 08 no JupyterLab (`start.ps1`).

Enquanto roda, abra a Spark UI (http://localhost:4040): na aba **SQL / DataFrame** cada query aparece com o nome do
experimento (`shuffle-lab #3 | 1. Broadcast join - antes`), com os mesmos números que o laboratório mostra.

## A base

Um e-commerce gerado pelo próprio Spark (`sparklab/shuffle/data.py`), sem download. Os valores saem de um hash do id
(`xxhash64`), não de `rand()`, então a base é sempre a mesma em qualquer máquina. Fica em `data/shuffle_lab/` (Parquet,
~120 MB).

| Tabela | Linhas | Papel |
|---|---:|---|
| `orders` | 5.000.000 | fato: `order_id`, `customer_id`, `product_id`, `order_ts`, `status`, `channel`, `quantity`, `unit_price`, `amount` |
| `customers` | 200.000 | dimensão "grande": `name`, `email`, `city`, `state`, `segment`, `signup_date` |
| `products` | 5.000 | dimensão pequena: `name`, `category`, `brand`, `price` |

A sessão do laboratório (`lab_session()`) é a do Spark Lab (`local[*]`, AQE ligado, 8 partições de shuffle) com o
**broadcast automático desligado**: `customers` caberia nos 10 MB do padrão, mas no mundo real a dimensão de clientes
tem milhões de linhas, e assim é você quem decide quando usar broadcast.

## Como o medidor funciona

`sparklab/shuffle/meter.py`:

- `measure(df, "nome")` executa a query inteira com `df.write.format("noop")` (roda o plano todo, não grava nada e
  não traz linhas para o Python; um `count()` mediria outra coisa, porque o Spark poda as colunas que o count não usa)
  e lê da **API REST da Spark UI** o *shuffle write* de cada stage e o plano físico final, depois do AQE.
- `compare(antes, depois, keys=[...])` mede as duas versões, mostra lado a lado e confere o resultado com um full
  outer join pelas chaves (números com tolerância de 0,01).
- `count_exchanges(df)` conta os `Exchange` do plano sem executar.

Os bytes de shuffle são determinísticos (mesma base, mesmo plano); os tempos variam com a máquina.

## Resultados

Uma execução de `python -m sparklab.shuffle --repeat 2` (tempo = a melhor de 2) numa máquina Linux de 4 núcleos
e 16 GB, Spark 4.0.4, Java 21. Shuffle = bytes gravados pelos stages para o shuffle (comprimidos, como ficam em disco).

| # | Experimento | Shuffle antes | Shuffle depois | Exchange | Tempo antes | Tempo depois |
|---|---|---:|---:|:---:|---:|---:|
| 1 | Broadcast join | 47.8 MB | 1.5 KB | 3 -> 1 | 3.1 s | 1.1 s |
| 2 | Bucketing | 106.8 MB | 0 B | 2 -> 0 | 3.7 s | 1.8 s |
| 3 | Agregar antes do join | 58.0 MB | 13.3 MB | 3 -> 3 | 2.4 s | 2.2 s |
| 4 | Agregação que combina no mapa | 13.8 MB | 321.9 KB | 1 -> 1 | 1.8 s | 0.4 s |
| 5 | RDD: reduceByKey x groupByKey | 2.6 MB | 61.1 KB | - | 4.6 s | 3.3 s |
| 6 | count distinct exato x aproximado | 49.2 MB | 6.8 MB | 2 -> 1 | 3.7 s | 1.0 s |
| 7 | Uma passada só: agregação condicional | 33.2 MB | 22.8 MB | 4 -> 1 | 4.6 s | 2.6 s |
| 8 | Reaproveitar o particionamento | 424.5 MB | 216.1 MB | 3 -> 2 | 11.8 s | 8.1 s |
| 9 | ID sequencial sem janela global | 207.5 MB | 0 B | 1 -> 0 | 17.9 s | 1.1 s |
| 10 | Ordenar só dentro da partição | 207.8 MB | 0 B | 1 -> 0 | 5.1 s | 2.1 s |
| 11 | Menos arquivos: coalesce x repartition | 213.0 MB | 0 B | 1 -> 0 | 5.4 s | 1.5 s |

Como ler: no 3 o número de `Exchange` não muda, mas o que atravessa cai 77%; no 7 os bytes caem pouco, mas são 4
leituras e 4 shuffles a menos (e nenhum join); o 5 é RDD, sem plano SQL. Em todos, o resultado do "depois" foi
conferido contra o "antes" (no 6, o aproximado ficou com 3,7% de erro médio).

## Os experimentos

**A. Não mova o lado grande**

1. **Broadcast join.** Receita por categoria. O sort-merge join shuffla os dois lados; com `F.broadcast(products)`,
   a tabela pequena é copiada inteira para cada executor e `orders` faz o join no lugar.
2. **Bucketing.** `orders` x `customers`, as duas grandes. Gravadas com `bucketBy(8, "customer_id")`, o join lê o
   bucket *i* de cada lado na mesma task, sem `Exchange`. O shuffle é pago uma vez, na escrita (~210 MB).

**B. Mova menos dados**

3. **Agregar antes do join** *(exercício m08.ex1)*. Receita por estado: somar por cliente antes do join encolhe o lado
   de `orders`, e o join reaproveita o particionamento do `groupBy`.
4. **Agregação que combina no mapa.** `sum` reduz cada partição a uma linha por chave antes do shuffle;
   `collect_list` manda todos os valores.
5. **`reduceByKey` x `groupByKey`.** O mesmo mecanismo na API de RDD (no primeiro milhão de pedidos).
6. **Distinct exato x aproximado.** `count_distinct` precisa de 2 shuffles; `approx_count_distinct` (HyperLogLog++)
   precisa de 1, pequeno, com ~4% de erro médio.

**C. Faça um shuffle só**

7. **Agregação condicional** *(exercício m08.ex2)*. Quatro métricas por cliente: um DataFrame por métrica são 4
   leituras, 4 shuffles e 3 joins; um `groupBy` com `sum(when(...))` e `count_if` é uma passada só.
8. **Reaproveitar o particionamento** *(exercício m08.ex3)*. Janela por `(customer_id, channel)` + join por
   `customer_id` shuffla `orders` duas vezes. `repartition("customer_id")` antes satisfaz as duas exigências: um
   shuffle só.

**D. Não peça um shuffle à toa**

9. **ID sem janela global.** `row_number()` sem `partitionBy` manda tudo para uma partição;
   `monotonically_increasing_id()` é único sem shuffle (com buracos).
10. **`sortWithinPartitions`.** Para gravar arquivos ordenados não precisa de ordem global (`orderBy`).
11. **`coalesce`.** Juntar a saída em poucos arquivos sem o shuffle do `repartition` (cuidado: o `coalesce` reduz o
    paralelismo do stage inteiro).

O notebook também mostra o que o Spark já faz sozinho: filtros e colunas descendo antes do shuffle, reuso de
particionamento entre join, `groupBy` e window pela mesma chave, `ReusedExchange` e o AQE.

## Arquivos

| Arquivo | Papel |
|---|---|
| `sparklab/shuffle/data.py` | gera e lê a base (`generate`, `load`) |
| `sparklab/shuffle/meter.py` | `measure`, `compare`, `count_exchanges`, `diff_rows` |
| `sparklab/shuffle/experiments.py` | os 11 experimentos (`EXPERIMENTS`), `lab_session`, `write_bucketed` e a linha de comando |
| `sparklab/solutions/m08.py` | correção dos exercícios do módulo 08 (resultado **e** shuffle) |
| `scripts/lessons.py` (`08_shuffle_lab`) | o conteúdo do notebook; `python scripts/build_notebooks.py --only 08` gera de novo |
