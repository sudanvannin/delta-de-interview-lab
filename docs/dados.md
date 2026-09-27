<!-- Arquivo gerado por `python -m studio.docs`. Edite o conteudo em studio/content e rode de novo. -->

# Dados mockados

Gerados por `python -m studio.datagen` com seed fixa (sempre os mesmos dados), gravados em DuckDB (`data/studio/onsite.duckdb`) e Parquet (`data/studio/parquet/`). As anomalias (duplicatas, nulos, órfãos, fins de semana sem cotação, skew em New York) são intencionais: os exercícios dependem delas.

**28 tabelas. 233.742 linhas no total.**


## E-commerce

### `customers` · 600 linhas

Clientes da loja. ~5% sem e-mail e alguns e-mails duplicados com caixa/espacos diferentes.

| Coluna | Tipo |
|---|---|
| `customer_id` | INT |
| `name` | VARCHAR |
| `email` | VARCHAR |
| `country` | VARCHAR |
| `signup_date` | DATE |
| `segment` | VARCHAR |

### `products` · 60 linhas

Catalogo: 6 categorias x 10 produtos.

| Coluna | Tipo |
|---|---|
| `product_id` | INT |
| `name` | VARCHAR |
| `category` | VARCHAR |
| `price` | DOUBLE |

### `orders` · 4.044 linhas

Pedidos de jan/2025 a jun/2026. status: delivered, shipped, cancelled, returned, placed.

| Coluna | Tipo |
|---|---|
| `order_id` | INT |
| `customer_id` | INT |
| `order_ts` | TIMESTAMP |
| `status` | VARCHAR |
| `channel` | VARCHAR |

### `order_items` · 7.652 linhas

Itens dos pedidos. Contem anomalias de qualidade (quantidade <= 0, preco nulo/negativo, orfaos).

| Coluna | Tipo |
|---|---|
| `order_id` | INT |
| `product_id` | INT |
| `quantity` | INT |
| `unit_price` | DOUBLE |

### `payments` · 2.308 linhas

Pagamentos dos pedidos de 2026 (1 linha por pagamento; ~10% dos pedidos tem 2 pagamentos).

| Coluna | Tipo |
|---|---|
| `payment_id` | INT |
| `order_id` | INT |
| `amount` | DOUBLE |
| `currency` | VARCHAR |
| `status` | VARCHAR |
| `paid_at` | TIMESTAMP |

### `order_status_events` · 2.183 linhas

Eventos de ciclo de vida dos pedidos de jun/2026 (placed, paid, shipped, delivered, cancelled).

| Coluna | Tipo |
|---|---|
| `order_id` | INT |
| `status` | VARCHAR |
| `event_ts` | TIMESTAMP |


## Social

### `users` · 1.200 linhas

Usuarios da rede social (~40% se cadastraram em mai-jun/2026).

| Coluna | Tipo |
|---|---|
| `user_id` | INT |
| `name` | VARCHAR |
| `country` | VARCHAR |
| `signup_date` | DATE |
| `age_group` | VARCHAR |
| `is_verified` | BOOLEAN |

### `events` · 82.603 linhas

Clickstream do app de mai-jun/2026, em rajadas de sessao. platform: ios, android, web.

| Coluna | Tipo |
|---|---|
| `event_id` | BIGINT |
| `user_id` | INT |
| `event_ts` | TIMESTAMP |
| `event_name` | VARCHAR |
| `platform` | VARCHAR |

### `posts` · 6.000 linhas

Posts de mar-jun/2026.

| Coluna | Tipo |
|---|---|
| `post_id` | INT |
| `user_id` | INT |
| `created_at` | TIMESTAMP |
| `post_type` | VARCHAR |

### `reactions` · 25.000 linhas

Reacoes a posts (no maximo 1 por usuario por post).

| Coluna | Tipo |
|---|---|
| `post_id` | INT |
| `user_id` | INT |
| `reaction` | VARCHAR |
| `created_at` | TIMESTAMP |

### `friend_requests` · 5.038 linhas

Pedidos de amizade de 2026. accepted_at nulo = nao aceito. Aceito = amizade (nao direcionada).

| Coluna | Tipo |
|---|---|
| `requester_id` | INT |
| `addressee_id` | INT |
| `sent_at` | TIMESTAMP |
| `accepted_at` | TIMESTAMP |


## Ads

### `ads` · 40 linhas

Anuncios e anunciantes.

| Coluna | Tipo |
|---|---|
| `ad_id` | INT |
| `advertiser` | VARCHAR |
| `campaign` | VARCHAR |
| `created_at` | DATE |

### `ad_events` · 22.106 linhas

Impressoes e cliques de jun/2026. event_type: impression, click.

| Coluna | Tipo |
|---|---|
| `event_id` | BIGINT |
| `ad_id` | INT |
| `user_id` | INT |
| `event_type` | VARCHAR |
| `event_ts` | TIMESTAMP |


## Rides

### `drivers` · 250 linhas

Motoristas. vehicle_type: UberX, Comfort, XL, Black.

| Coluna | Tipo |
|---|---|
| `driver_id` | INT |
| `name` | VARCHAR |
| `city` | VARCHAR |
| `vehicle_type` | VARCHAR |
| `joined_date` | DATE |
| `rating` | DOUBLE |

### `trips` · 15.000 linhas

Corridas de jan-jun/2026 (NYC concentra ~40%). Cancelada/sem motorista: sem pickup/dropoff/fare.

| Coluna | Tipo |
|---|---|
| `trip_id` | INT |
| `rider_id` | INT |
| `driver_id` | INT |
| `city` | VARCHAR |
| `requested_at` | TIMESTAMP |
| `pickup_at` | TIMESTAMP |
| `dropoff_at` | TIMESTAMP |
| `status` | VARCHAR |
| `distance_km` | DOUBLE |
| `fare` | DOUBLE |


## Stays

### `hosts` · 180 linhas

Anfitrioes.

| Coluna | Tipo |
|---|---|
| `host_id` | INT |
| `name` | VARCHAR |
| `country` | VARCHAR |
| `joined_date` | DATE |
| `is_superhost` | BOOLEAN |

### `listings` · 500 linhas

Anuncios de hospedagem em 6 cidades.

| Coluna | Tipo |
|---|---|
| `listing_id` | INT |
| `host_id` | INT |
| `city` | VARCHAR |
| `room_type` | VARCHAR |
| `nightly_price` | DOUBLE |
| `created_at` | DATE |

### `bookings` · 14.173 linhas

Reservas de 2025-2026. Reservas confirmadas de um mesmo anuncio nunca se sobrepoem.

| Coluna | Tipo |
|---|---|
| `booking_id` | INT |
| `listing_id` | INT |
| `guest_id` | INT |
| `booked_at` | TIMESTAMP |
| `checkin` | DATE |
| `checkout` | DATE |
| `status` | VARCHAR |
| `total_amount` | DOUBLE |

### `reviews` · 6.442 linhas

Avaliacoes (1-5) de reservas concluidas.

| Coluna | Tipo |
|---|---|
| `booking_id` | INT |
| `rating` | INT |
| `created_at` | TIMESTAMP |

### `listing_amenities` · 1.983 linhas

Relacao N:N anuncio x comodidade.

| Coluna | Tipo |
|---|---|
| `listing_id` | INT |
| `amenity` | VARCHAR |


## Streaming

### `titles` · 150 linhas

Catalogo de filmes e series. runtime_min = duracao do filme ou do episodio.

| Coluna | Tipo |
|---|---|
| `title_id` | INT |
| `title` | VARCHAR |
| `genre` | VARCHAR |
| `kind` | VARCHAR |
| `release_year` | INT |
| `runtime_min` | INT |

### `profiles` · 700 linhas

Perfis (varios por conta).

| Coluna | Tipo |
|---|---|
| `profile_id` | INT |
| `account_id` | INT |
| `country` | VARCHAR |
| `plan` | VARCHAR |
| `created_at` | DATE |

### `views` · 30.000 linhas

Sessoes de visualizacao de abr-jun/2026.

| Coluna | Tipo |
|---|---|
| `view_id` | BIGINT |
| `profile_id` | INT |
| `title_id` | INT |
| `started_at` | TIMESTAMP |
| `minutes_watched` | INT |
| `device` | VARCHAR |


## HR

### `departments` · 8 linhas

Departamentos.

| Coluna | Tipo |
|---|---|
| `dept_id` | INT |
| `dept_name` | VARCHAR |

### `employees` · 89 linhas

Funcionarios com hierarquia (manager_id). O CEO nao tem departamento.

| Coluna | Tipo |
|---|---|
| `emp_id` | INT |
| `name` | VARCHAR |
| `dept_id` | INT |
| `manager_id` | INT |
| `title` | VARCHAR |
| `salary` | INT |
| `hire_date` | DATE |


## Raw / ETL

### `raw_payments` · 3.837 linhas

Ingestao at-least-once de payments: varias versoes por payment_id (e algumas linhas identicas).

| Coluna | Tipo |
|---|---|
| `payment_id` | INT |
| `order_id` | INT |
| `amount` | DOUBLE |
| `currency` | VARCHAR |
| `status` | VARCHAR |
| `paid_at` | TIMESTAMP |
| `ingested_at` | TIMESTAMP |

### `raw_orders_cdc` · 1.140 linhas

Log CDC (op I/U/D) de pedidos de jun/2026, ordenado por lsn.

| Coluna | Tipo |
|---|---|
| `lsn` | BIGINT |
| `op` | VARCHAR |
| `order_id` | INT |
| `customer_id` | INT |
| `status` | VARCHAR |
| `amount` | DOUBLE |
| `changed_at` | TIMESTAMP |

### `fx_rates` · 456 linhas

Cotacao diaria em USD de EUR, GBP e BRL, so em dias uteis. USD nao aparece (taxa 1.0).

| Coluna | Tipo |
|---|---|
| `currency` | VARCHAR |
| `rate_date` | DATE |
| `usd_rate` | DOUBLE |
