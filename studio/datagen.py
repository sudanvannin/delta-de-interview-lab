"""Datasets mockados do delta, deterministicos (seed fixa), gravados em DuckDB e Parquet.

    python -m studio.datagen          (gera se nao existir ou se a versao mudou)
    python -m studio.datagen --force  (regera tudo)

Os dominios imitam as empresas que mais aparecem nas entrevistas: e-commerce (Amazon), rede social
(Meta), corridas (Uber), hospedagem (Airbnb), streaming (Netflix), anuncios, RH e tabelas brutas de ETL.
As anomalias (duplicatas, nulos, orfaos, fins de semana sem cotacao) sao de proposito.
"""
from __future__ import annotations

import math
import random
import shutil
import sys
from datetime import date, datetime, time, timedelta

import duckdb
import pyarrow as pa

from studio.paths import DUCKDB_FILE, PARQUET, STUDIO_DATA

DATA_VERSION = "4"
START = date(2025, 1, 1)
END = date(2026, 6, 30)

PA_TYPES = {
    "INT": pa.int32(), "BIGINT": pa.int64(), "VARCHAR": pa.string(), "DOUBLE": pa.float64(),
    "DATE": pa.date32(), "TIMESTAMP": pa.timestamp("us"), "BOOLEAN": pa.bool_(),
}

# nome -> (dominio, descricao, [(coluna, tipo)])
TABLES: dict[str, tuple[str, str, list[tuple[str, str]]]] = {
    "customers": ("E-commerce", "Clientes da loja. ~5% sem e-mail e alguns e-mails duplicados com caixa/espacos diferentes.",
                  [("customer_id", "INT"), ("name", "VARCHAR"), ("email", "VARCHAR"), ("country", "VARCHAR"),
                   ("signup_date", "DATE"), ("segment", "VARCHAR")]),
    "products": ("E-commerce", "Catalogo: 6 categorias x 10 produtos.",
                 [("product_id", "INT"), ("name", "VARCHAR"), ("category", "VARCHAR"), ("price", "DOUBLE")]),
    "orders": ("E-commerce", "Pedidos de jan/2025 a jun/2026. status: delivered, shipped, cancelled, returned, placed.",
               [("order_id", "INT"), ("customer_id", "INT"), ("order_ts", "TIMESTAMP"), ("status", "VARCHAR"),
                ("channel", "VARCHAR")]),
    "order_items": ("E-commerce", "Itens dos pedidos. Contem anomalias de qualidade (quantidade <= 0, preco nulo/negativo, orfaos).",
                    [("order_id", "INT"), ("product_id", "INT"), ("quantity", "INT"), ("unit_price", "DOUBLE")]),
    "payments": ("E-commerce", "Pagamentos dos pedidos de 2026 (1 linha por pagamento; ~10% dos pedidos tem 2 pagamentos).",
                 [("payment_id", "INT"), ("order_id", "INT"), ("amount", "DOUBLE"), ("currency", "VARCHAR"),
                  ("status", "VARCHAR"), ("paid_at", "TIMESTAMP")]),
    "order_status_events": ("E-commerce", "Eventos de ciclo de vida dos pedidos de jun/2026 (placed, paid, shipped, delivered, cancelled).",
                            [("order_id", "INT"), ("status", "VARCHAR"), ("event_ts", "TIMESTAMP")]),
    "users": ("Social", "Usuarios da rede social (~40% se cadastraram em mai-jun/2026).",
              [("user_id", "INT"), ("name", "VARCHAR"), ("country", "VARCHAR"), ("signup_date", "DATE"),
               ("age_group", "VARCHAR"), ("is_verified", "BOOLEAN")]),
    "events": ("Social", "Clickstream do app de mai-jun/2026, em rajadas de sessao. platform: ios, android, web.",
               [("event_id", "BIGINT"), ("user_id", "INT"), ("event_ts", "TIMESTAMP"), ("event_name", "VARCHAR"),
                ("platform", "VARCHAR")]),
    "posts": ("Social", "Posts de mar-jun/2026.",
              [("post_id", "INT"), ("user_id", "INT"), ("created_at", "TIMESTAMP"), ("post_type", "VARCHAR")]),
    "reactions": ("Social", "Reacoes a posts (no maximo 1 por usuario por post).",
                  [("post_id", "INT"), ("user_id", "INT"), ("reaction", "VARCHAR"), ("created_at", "TIMESTAMP")]),
    "friend_requests": ("Social", "Pedidos de amizade de 2026. accepted_at nulo = nao aceito. Aceito = amizade (nao direcionada).",
                        [("requester_id", "INT"), ("addressee_id", "INT"), ("sent_at", "TIMESTAMP"),
                         ("accepted_at", "TIMESTAMP")]),
    "ads": ("Ads", "Anuncios e anunciantes.",
            [("ad_id", "INT"), ("advertiser", "VARCHAR"), ("campaign", "VARCHAR"), ("created_at", "DATE")]),
    "ad_events": ("Ads", "Impressoes e cliques de jun/2026. event_type: impression, click.",
                  [("event_id", "BIGINT"), ("ad_id", "INT"), ("user_id", "INT"), ("event_type", "VARCHAR"),
                   ("event_ts", "TIMESTAMP")]),
    "drivers": ("Rides", "Motoristas. vehicle_type: UberX, Comfort, XL, Black.",
                [("driver_id", "INT"), ("name", "VARCHAR"), ("city", "VARCHAR"), ("vehicle_type", "VARCHAR"),
                 ("joined_date", "DATE"), ("rating", "DOUBLE")]),
    "trips": ("Rides", "Corridas de jan-jun/2026 (NYC concentra ~40%). Cancelada/sem motorista: sem pickup/dropoff/fare.",
              [("trip_id", "INT"), ("rider_id", "INT"), ("driver_id", "INT"), ("city", "VARCHAR"),
               ("requested_at", "TIMESTAMP"), ("pickup_at", "TIMESTAMP"), ("dropoff_at", "TIMESTAMP"),
               ("status", "VARCHAR"), ("distance_km", "DOUBLE"), ("fare", "DOUBLE")]),
    "hosts": ("Stays", "Anfitrioes.",
              [("host_id", "INT"), ("name", "VARCHAR"), ("country", "VARCHAR"), ("joined_date", "DATE"),
               ("is_superhost", "BOOLEAN")]),
    "listings": ("Stays", "Anuncios de hospedagem em 6 cidades.",
                 [("listing_id", "INT"), ("host_id", "INT"), ("city", "VARCHAR"), ("room_type", "VARCHAR"),
                  ("nightly_price", "DOUBLE"), ("created_at", "DATE")]),
    "bookings": ("Stays", "Reservas de 2025-2026. Reservas confirmadas de um mesmo anuncio nunca se sobrepoem.",
                 [("booking_id", "INT"), ("listing_id", "INT"), ("guest_id", "INT"), ("booked_at", "TIMESTAMP"),
                  ("checkin", "DATE"), ("checkout", "DATE"), ("status", "VARCHAR"), ("total_amount", "DOUBLE")]),
    "reviews": ("Stays", "Avaliacoes (1-5) de reservas concluidas.",
                [("booking_id", "INT"), ("rating", "INT"), ("created_at", "TIMESTAMP")]),
    "listing_amenities": ("Stays", "Relacao N:N anuncio x comodidade.",
                          [("listing_id", "INT"), ("amenity", "VARCHAR")]),
    "titles": ("Streaming", "Catalogo de filmes e series. runtime_min = duracao do filme ou do episodio.",
               [("title_id", "INT"), ("title", "VARCHAR"), ("genre", "VARCHAR"), ("kind", "VARCHAR"),
                ("release_year", "INT"), ("runtime_min", "INT")]),
    "profiles": ("Streaming", "Perfis (varios por conta).",
                 [("profile_id", "INT"), ("account_id", "INT"), ("country", "VARCHAR"), ("plan", "VARCHAR"),
                  ("created_at", "DATE")]),
    "views": ("Streaming", "Sessoes de visualizacao de abr-jun/2026.",
              [("view_id", "BIGINT"), ("profile_id", "INT"), ("title_id", "INT"), ("started_at", "TIMESTAMP"),
               ("minutes_watched", "INT"), ("device", "VARCHAR")]),
    "departments": ("HR", "Departamentos.", [("dept_id", "INT"), ("dept_name", "VARCHAR")]),
    "employees": ("HR", "Funcionarios com hierarquia (manager_id). O CEO nao tem departamento.",
                  [("emp_id", "INT"), ("name", "VARCHAR"), ("dept_id", "INT"), ("manager_id", "INT"),
                   ("title", "VARCHAR"), ("salary", "INT"), ("hire_date", "DATE")]),
    "raw_payments": ("Raw / ETL", "Ingestao at-least-once de payments: varias versoes por payment_id (e algumas linhas identicas).",
                     [("payment_id", "INT"), ("order_id", "INT"), ("amount", "DOUBLE"), ("currency", "VARCHAR"),
                      ("status", "VARCHAR"), ("paid_at", "TIMESTAMP"), ("ingested_at", "TIMESTAMP")]),
    "raw_orders_cdc": ("Raw / ETL", "Log CDC (op I/U/D) de pedidos de jun/2026, ordenado por lsn.",
                       [("lsn", "BIGINT"), ("op", "VARCHAR"), ("order_id", "INT"), ("customer_id", "INT"),
                        ("status", "VARCHAR"), ("amount", "DOUBLE"), ("changed_at", "TIMESTAMP")]),
    "fx_rates": ("Raw / ETL", "Cotacao diaria em USD de EUR, GBP e BRL, so em dias uteis. USD nao aparece (taxa 1.0).",
                 [("currency", "VARCHAR"), ("rate_date", "DATE"), ("usd_rate", "DOUBLE")]),
}

FIRST = ["Ana", "Bruno", "Carla", "Diego", "Elena", "Felipe", "Grace", "Hugo", "Isabela", "Jonas", "Kenji", "Lara",
         "Mateo", "Nina", "Omar", "Paula", "Quinn", "Rafael", "Sofia", "Tomas", "Uma", "Victor", "Wen", "Ximena",
         "Yara", "Zoe", "Arjun", "Beatriz", "Chloe", "Daniel", "Emma", "Farah", "Gabriel", "Hana", "Ivan", "Julia",
         "Liam", "Maya", "Noah", "Olivia"]
LAST = ["Silva", "Santos", "Smith", "Johnson", "Garcia", "Muller", "Rossi", "Tanaka", "Kumar", "Oliveira", "Brown",
        "Martin", "Lopez", "Schmidt", "Costa", "Nguyen", "Kim", "Patel", "Wilson", "Moreau", "Ferreira", "Chen",
        "Novak", "Ali", "Souza", "Taylor", "Ivanova", "Sato", "Almeida", "Fischer"]


def rand_date(rng: random.Random, d0: date, d1: date) -> date:
    """Data aleatoria no intervalo fechado.

    :param rng: gerador com seed fixa.
    :param d0: inicio.
    :param d1: fim.
    :returns: data.
    """
    return d0 + timedelta(days=rng.randint(0, max(0, (d1 - d0).days)))


def rand_ts(rng: random.Random, d0: date, d1: date) -> datetime:
    """Instante aleatorio entre o inicio de ``d0`` e o fim de ``d1``.

    :param rng: gerador com seed fixa.
    :param d0: inicio.
    :param d1: fim.
    :returns: data e hora.
    """
    d = rand_date(rng, d0, d1)
    return datetime.combine(d, time()) + timedelta(seconds=rng.randint(0, 86399))


def person(rng: random.Random) -> tuple[str, str]:
    """Nome e sobrenome aleatorios.

    :param rng: gerador com seed fixa.
    :returns: ``(nome, sobrenome)``.
    """
    return rng.choice(FIRST), rng.choice(LAST)


# ----------------------------------------------------------------------------------------------- e-commerce
CATS = {
    "Electronics": (["Headphones", "Speaker", "Charger", "Keyboard", "Mouse", "Monitor", "Webcam", "Smartwatch",
                     "Tablet", "Router"], 19, 450),
    "Books": (["Novel", "Cookbook", "Biography", "Atlas", "Poetry", "Comic", "Field Guide", "Thriller", "Textbook",
               "Memoir"], 8, 60),
    "Home": (["Lamp", "Blanket", "Mug Set", "Pan", "Vase", "Pillow", "Kettle", "Rug", "Clock", "Shelf"], 12, 250),
    "Toys": (["Puzzle", "Robot", "Blocks", "Doll", "Kite", "Board Game", "Drone", "Plush", "Train Set", "Yo-yo"], 6, 120),
    "Beauty": (["Serum", "Shampoo", "Lipstick", "Perfume", "Sunscreen", "Face Mask", "Lotion", "Hair Dryer",
                "Nail Kit", "Soap"], 5, 90),
    "Sports": (["Yoga Mat", "Dumbbell", "Racket", "Bottle", "Helmet", "Sneakers", "Backpack", "Jump Rope", "Ball",
                "Gloves"], 7, 180),
}
ADJ = ["Nova", "Aero", "Terra", "Luma", "Vita", "Orbit", "Pixel", "Zen", "Atlas", "Echo"]


def gen_ecommerce(rng: random.Random, t: dict) -> None:
    """Gera o dominio de e-commerce e as tabelas cruas de ETL ligadas a ele.

    :param rng: gerador com seed fixa.
    :param t: linhas por tabela (preenchido no lugar).
    """
    countries, cw = ["US", "BR", "UK", "DE", "IN", "CA", "MX"], [30, 20, 12, 10, 12, 8, 8]
    domains = ["gmail.com", "outlook.com", "yahoo.com", "proton.me", "icloud.com"]
    customers = []
    for cid in range(1, 601):
        f, l = person(rng)
        email = f"{f}.{l}{cid}@{rng.choice(domains)}".lower()
        if rng.random() < 0.05:
            email = None
        customers.append([cid, f"{f} {l}", email, rng.choices(countries, cw)[0],
                          rand_date(rng, date(2024, 1, 1), END),
                          rng.choices(["consumer", "business", "premium"], [70, 20, 10])[0]])
    pick = rng.sample(range(600), 36)
    for a, b in zip(pick[:18], pick[18:]):
        src = customers[a][2]
        if src:
            customers[b][2] = rng.choice([src.upper(), " " + src, src.title(), src + " "])
    t["customers"] = customers

    products, pid = [], 1
    for cat, (nouns, lo, hi) in CATS.items():
        adjs = ADJ[:]
        rng.shuffle(adjs)
        for adj, noun in zip(adjs, nouns):
            products.append([pid, f"{adj} {noun}", cat, round(rng.uniform(lo, hi), 2)])
            pid += 1
    t["products"] = products

    never = set(rng.sample(range(1, 601), 70))
    buyers = [c for c in customers if c[0] not in never]
    weights = [min(20.0, rng.paretovariate(1.4)) for _ in buyers]
    orders = []
    for _ in range(4000):
        c = rng.choices(buyers, weights)[0]
        ts = rand_ts(rng, max(c[4], START), END)
        status = rng.choices(["delivered", "shipped", "cancelled", "returned", "placed"], [70, 10, 10, 5, 5])[0]
        if ts.date() > END - timedelta(days=5) and status in ("delivered", "returned"):
            status = rng.choice(["shipped", "placed"])
        orders.append([None, c[0], ts, status, rng.choices(["web", "app", "marketplace"], [45, 40, 15])[0]])
    for cid in rng.sample(sorted(c[0] for c in buyers), 12):  # sequencias de dias consecutivos
        n = rng.choice([3, 3, 4, 5])
        d0 = rand_date(rng, max(customers[cid - 1][4], START), END - timedelta(days=n + 6))
        for k in range(n):
            ts = datetime.combine(d0 + timedelta(days=k), time(rng.randint(8, 22), rng.randint(0, 59)))
            orders.append([None, cid, ts, rng.choice(["delivered", "delivered", "shipped"]), rng.choice(["web", "app"])])
    orders.sort(key=lambda o: (o[2], o[1]))
    for i, o in enumerate(orders, 1):
        o[0] = i
    t["orders"] = orders

    items = []
    for o in orders:
        for p in rng.sample(products, rng.choices([1, 2, 3, 4], [45, 30, 15, 10])[0]):
            items.append([o[0], p[0], rng.choices([1, 2, 3], [70, 22, 8])[0], round(p[3] * rng.uniform(0.85, 1.0), 2)])
    for i in rng.sample(range(len(items)), 12):
        kind = i % 3
        if kind == 0:
            items[i][2] = rng.choice([0, -1])
        elif kind == 1:
            items[i][3] = None
        else:
            items[i][3] = -abs(items[i][3])
    for k in range(6):
        items.append([99001 + k, rng.randint(1, 60), 1, round(rng.uniform(10, 90), 2)])
    t["order_items"] = items

    # cotacoes (dias uteis) -> pagamentos -> ingestao bruta
    rates, fx = [], {}
    level = {"EUR": 1.09, "GBP": 1.27, "BRL": 0.185}
    d = date(2025, 12, 1)
    while d <= END:
        if d.weekday() < 5:
            for cur in ("EUR", "GBP", "BRL"):
                level[cur] = round(level[cur] * math.exp(rng.gauss(0, 0.004)), 4)
                rates.append([cur, d, level[cur]])
                fx[(cur, d)] = level[cur]
        d += timedelta(days=1)
    t["fx_rates"] = rates

    def rate_on(cur: str, day: date) -> float:
        if cur == "USD":
            return 1.0
        while (cur, day) not in fx:
            day -= timedelta(days=1)
        return fx[(cur, day)]

    totals: dict[int, float] = {}
    for oid, _, q, price in items:
        if price is not None and q > 0 and price > 0:
            totals[oid] = totals.get(oid, 0.0) + q * price
    payments, pay_id = [], 1
    for o in orders:
        if o[2].date() < date(2026, 1, 1) or o[3] == "cancelled" or totals.get(o[0], 0) <= 0:
            continue
        cur = rng.choices(["USD", "EUR", "BRL", "GBP"], [60, 15, 15, 10])[0]
        local = totals[o[0]] / rate_on(cur, o[2].date())
        parts = [0.5, 0.5] if rng.random() < 0.1 else [1.0]
        for part in parts:
            status = rng.choices(["captured", "refunded", "failed"], [92, 5, 3])[0]
            if o[3] == "returned":
                status = "refunded"
            paid = o[2] + timedelta(minutes=rng.randint(1, 45))
            payments.append([pay_id, o[0], round(local * part, 2), cur, status, paid])
            pay_id += 1
    t["payments"] = payments

    raw = []
    for p in payments:
        final = p[4]
        path = {"captured": ["pending", "authorized", "captured"], "refunded": ["authorized", "captured", "refunded"],
                "failed": ["pending", "failed"]}[final]
        n = min(len(path), rng.choices([1, 2, 3], [50, 35, 15])[0])
        ing = p[5] + timedelta(minutes=rng.randint(1, 10))
        for k, st in enumerate(path[-n:]):
            amount = p[2] if k == n - 1 or rng.random() > 0.15 else round(p[2] * rng.uniform(0.9, 1.1), 2)
            raw.append([p[0], p[1], amount, p[3], st, p[5], ing])
            ing += timedelta(minutes=rng.randint(3, 600))
    for i in rng.sample(range(len(raw)), 30):
        raw.append(list(raw[i]))
    rng.shuffle(raw)
    t["raw_payments"] = raw

    events = []
    for o in orders:
        if o[2].date() < date(2026, 6, 1):
            continue
        ts = o[2]
        events.append([o[0], "placed", ts])
        if o[3] == "cancelled":
            events.append([o[0], "cancelled", ts + timedelta(minutes=rng.randint(5, 600))])
            continue
        if o[3] == "placed" and rng.random() < 0.5:
            continue
        paid = ts + timedelta(minutes=rng.randint(1, 30))
        events.append([o[0], "paid", paid])
        if o[3] in ("shipped", "delivered", "returned"):
            shipped = paid + timedelta(minutes=rng.randint(120, 72 * 60))
            events.append([o[0], "shipped", shipped])
            if o[3] in ("delivered", "returned"):
                events.append([o[0], "delivered", shipped + timedelta(minutes=rng.randint(24 * 60, 6 * 24 * 60))])
    events.sort(key=lambda e: (e[2], e[0]))
    t["order_status_events"] = events

    cdc, ops = [], []
    for oid in range(50001, 50401):
        ts = rand_ts(rng, date(2026, 6, 1), date(2026, 6, 26))
        cust, amount = rng.randint(1, 600), round(rng.uniform(15, 480), 2)
        ops.append([ts, "I", oid, cust, "placed", amount])
        fate = rng.choices(["delivered", "shipped", "paid", "cancelled", "deleted", "recreated", "placed"],
                           [40, 15, 12, 10, 8, 3, 12])[0]
        if fate == "placed":
            continue
        if fate in ("deleted", "recreated"):
            ts += timedelta(minutes=rng.randint(5, 300))
            ops.append([ts, "D", oid, None, None, None])
            if fate == "recreated":
                ts += timedelta(minutes=rng.randint(30, 600))
                ops.append([ts, "I", oid, cust, "placed", round(amount * rng.uniform(0.8, 1.2), 2)])
            continue
        for st in {"paid": ["paid"], "shipped": ["paid", "shipped"], "delivered": ["paid", "shipped", "delivered"],
                   "cancelled": ["cancelled"]}[fate]:
            ts += timedelta(minutes=rng.randint(10, 48 * 60))
            if rng.random() < 0.1:
                amount = round(amount * rng.uniform(0.85, 1.0), 2)
            ops.append([ts, "U", oid, cust, st, amount])
    ops.sort(key=lambda r: (r[0], r[2]))
    for i, (ts, op, oid, cust, st, amount) in enumerate(ops):
        cdc.append([100000 + i * 7, op, oid, cust, st, amount, ts])
    t["raw_orders_cdc"] = cdc


# ----------------------------------------------------------------------------------------------- social + ads
def gen_social(rng: random.Random, t: dict) -> None:
    """Gera o dominio de rede social (usuarios, eventos, amizades, posts).

    :param rng: gerador com seed fixa.
    :param t: linhas por tabela (preenchido no lugar).
    """
    countries, cw = ["US", "BR", "IN", "UK", "MX", "DE", "NG", "ID"], [25, 20, 18, 8, 9, 6, 7, 7]
    users = []
    for uid in range(1, 1201):
        f, l = person(rng)
        if rng.random() < 0.6:
            signup = rand_date(rng, date(2024, 1, 1), date(2026, 4, 30))
        else:
            signup = rand_date(rng, date(2026, 5, 1), END)
        if uid == 7:
            signup = date(2024, 6, 1)
        users.append([uid, f"{f} {l}", rng.choices(countries, cw)[0], signup,
                      rng.choices(["18-24", "25-34", "35-44", "45+"], [30, 35, 20, 15])[0], rng.random() < 0.2])
    t["users"] = users

    names = ["view_post", "like", "comment", "share", "search", "view_profile", "send_message"]
    nw = [40, 22, 8, 5, 10, 8, 7]
    events = []
    for u in users:
        start = max(u[3], date(2026, 5, 1))
        is_new = u[3] >= date(2026, 5, 1)
        p = rng.choices([0.04, 0.12, 0.3, 0.55], [35, 30, 22, 13])[0]
        pref = rng.choices(["ios", "android", "web"], [40, 40, 20])[0]
        d, k = start, 0
        while d <= END:
            if is_new:
                active = k == 0 or rng.random() < min(0.9, p * (0.6 + 1.2 * math.exp(-k / 6)))
            else:
                active = rng.random() < p
            if active:
                for _ in range(rng.choices([1, 2, 3], [60, 30, 10])[0]):
                    ts = datetime.combine(d, time()) + timedelta(seconds=rng.randint(6 * 3600, 23 * 3600 + 1800))
                    plat = pref if rng.random() > 0.15 else rng.choice(["ios", "android", "web"])
                    events.append([u[0], ts, "app_open", plat])
                    for _ in range(rng.randint(1, 7)):
                        ts += timedelta(seconds=rng.randint(5, 600))
                        if ts.date() != d:
                            break
                        events.append([u[0], ts, rng.choices(names, nw)[0], plat])
            d += timedelta(days=1)
            k += 1
    events.sort(key=lambda e: (e[1], e[0]))
    t["events"] = [[i, *e] for i, e in enumerate(events, 1)]

    posts = []
    for pid in range(1, 6001):
        u = users[rng.randint(0, 1199)]
        posts.append([pid, u[0], rand_ts(rng, max(u[3], date(2026, 3, 1)), END),
                      rng.choices(["text", "photo", "video", "link"], [30, 40, 20, 10])[0]])
    posts.sort(key=lambda p: p[2])
    for i, p in enumerate(posts, 1):
        p[0] = i
    t["posts"] = posts

    seen, reactions = set(), []
    end_ts = datetime.combine(END, time(23, 59, 59))
    while len(reactions) < 25000:
        p = posts[min(5999, int(rng.paretovariate(1.2) * 3) % 6000)] if rng.random() < 0.3 else rng.choice(posts)
        uid = rng.randint(1, 1200)
        if uid == p[1] or (p[0], uid) in seen:
            continue
        seen.add((p[0], uid))
        ts = min(end_ts, p[2] + timedelta(minutes=int(rng.expovariate(1 / 600))))
        reactions.append([p[0], uid, rng.choices(["like", "love", "haha", "wow", "sad", "angry"],
                                                 [60, 18, 10, 6, 4, 2])[0], ts])
    reactions.sort(key=lambda r: (r[3], r[0], r[1]))
    t["reactions"] = reactions

    pairs, reqs = set(), []

    def add(a: int, b: int, force: bool = False) -> None:
        key = (min(a, b), max(a, b))
        if a == b or key in pairs:
            return
        lo = max(users[a - 1][3], users[b - 1][3], date(2026, 1, 1))
        if lo > END:
            return
        pairs.add(key)
        sent = rand_ts(rng, lo, END)
        acc = None
        if force or rng.random() < 0.65:
            acc = sent + timedelta(minutes=rng.randint(1, 5 * 24 * 60))
            if acc > end_ts:
                acc = None
        reqs.append([a, b, sent, acc])

    while len(reqs) < 5000:
        a = rng.randint(1, 1200)
        if rng.random() < 0.85:
            b = rng.randrange(a % 12 or 12, 1201, 12)
        else:
            b = rng.randint(1, 1200)
        add(a, b)
    for b in rng.sample(range(7, 1201, 12), 45):
        add(7, b, force=True) if rng.random() < 0.5 else add(b, 7, force=True)
    reqs.sort(key=lambda r: (r[2], r[0]))
    t["friend_requests"] = reqs

    advertisers = ["Acme", "Globex", "Initech", "Umbrella", "Hooli", "Stark", "Wayne", "Wonka", "Tyrell", "Soylent"]
    ads = []
    for aid in range(1, 41):
        adv = advertisers[(aid - 1) % 10]
        ads.append([aid, adv, f"{adv.lower()}_{rng.choice(['summer', 'launch', 'retarget', 'brand'])}_{aid}",
                    rand_date(rng, date(2026, 3, 1), date(2026, 5, 31))])
    t["ads"] = ads
    ad_events = []
    for a in ads:
        n, ctr = rng.randint(40, 900), rng.uniform(0.004, 0.06)
        for _ in range(n):
            ts = rand_ts(rng, date(2026, 6, 1), END)
            uid = rng.randint(1, 1200)
            ad_events.append([a[0], uid, "impression", ts])
            if rng.random() < ctr:
                ad_events.append([a[0], uid, "click", ts + timedelta(seconds=rng.randint(1, 90))])
    ad_events.sort(key=lambda e: (e[3], e[0]))
    t["ad_events"] = [[i, *e] for i, e in enumerate(ad_events, 1)]


# ----------------------------------------------------------------------------------------------- rides
def gen_rides(rng: random.Random, t: dict) -> None:
    """Gera o dominio de corridas (motoristas e viagens, com skew por cidade).

    :param rng: gerador com seed fixa.
    :param t: linhas por tabela (preenchido no lugar).
    """
    cities, cw = ["New York", "San Francisco", "London", "Sao Paulo", "Mexico City"], [40, 15, 15, 15, 15]
    vtypes, vw = ["UberX", "Comfort", "XL", "Black"], [55, 20, 15, 10]
    mult = {"UberX": 1.0, "Comfort": 1.25, "XL": 1.6, "Black": 2.2}
    drivers = []
    for did in range(1, 251):
        f, l = person(rng)
        drivers.append([did, f"{f} {l}", rng.choices(cities, cw)[0], rng.choices(vtypes, vw)[0],
                        rand_date(rng, date(2022, 1, 1), date(2026, 5, 31)), round(rng.uniform(4.3, 5.0), 2)])
    t["drivers"] = drivers
    by_city = {c: [d for d in drivers if d[2] == c] for c in cities}
    popularity = {d[0]: rng.paretovariate(1.8) for d in drivers}
    hours = list(range(24))
    hw = [4, 3, 2, 1, 1, 2, 4, 8, 10, 7, 5, 5, 6, 5, 5, 6, 8, 10, 11, 9, 7, 6, 6, 5]
    trips = []
    for _ in range(15000):
        city = rng.choices(cities, cw)[0]
        d = rand_date(rng, date(2026, 1, 1), END)
        req = datetime.combine(d, time(rng.choices(hours, hw)[0], rng.randint(0, 59), rng.randint(0, 59)))
        status = rng.choices(["completed", "cancelled_by_rider", "cancelled_by_driver", "no_driver"], [80, 10, 6, 4])[0]
        pool = by_city[city]
        drv = rng.choices(pool, [popularity[x[0]] for x in pool])[0] if status != "no_driver" else None
        dist = round(min(45.0, rng.lognormvariate(1.7, 0.6)), 2)
        pickup = dropoff = fare = None
        if status == "completed":
            pickup = req + timedelta(seconds=rng.randint(120, 720))
            minutes = dist / rng.uniform(16, 32) * 60
            dropoff = pickup + timedelta(seconds=int(minutes * 60))
            surge = 1.0 if req.hour not in (8, 9, 17, 18, 19) else rng.choice([1.0, 1.2, 1.5, 1.8])
            fare = round((2.5 + 1.35 * dist + 0.3 * minutes) * mult[drv[3]] * surge, 2)
        trips.append([None, rng.randint(1, 1200), drv[0] if drv else None, city, req, pickup, dropoff, status,
                      dist, fare])
    trips.sort(key=lambda r: (r[4], r[1]))
    for i, r in enumerate(trips, 1):
        r[0] = i
    t["trips"] = trips


# ----------------------------------------------------------------------------------------------- stays
def gen_stays(rng: random.Random, t: dict) -> None:
    """Gera o dominio de hospedagem (anuncios, reservas, avaliacoes).

    :param rng: gerador com seed fixa.
    :param t: linhas por tabela (preenchido no lugar).
    """
    hosts = []
    for hid in range(1, 181):
        f, l = person(rng)
        hosts.append([hid, f"{f} {l}", rng.choice(["PT", "FR", "BR", "JP", "US", "ES"]),
                      rand_date(rng, date(2019, 1, 1), date(2025, 12, 31)), rng.random() < 0.25])
    t["hosts"] = hosts
    cities = {"Lisbon": 95, "Paris": 150, "Rio de Janeiro": 70, "Tokyo": 120, "New York": 190, "Barcelona": 110}
    rooms, rw = ["Entire home", "Private room", "Shared room"], [60, 32, 8]
    rf = {"Entire home": 1.0, "Private room": 0.55, "Shared room": 0.3}
    host_w = [rng.paretovariate(1.3) for _ in hosts]
    listings = []
    for lid in range(1, 501):
        city = rng.choice(list(cities))
        room = rng.choices(rooms, rw)[0]
        listings.append([lid, rng.choices(hosts, host_w)[0][0], city, room,
                         round(cities[city] * rf[room] * rng.uniform(0.7, 1.5), 2),
                         rand_date(rng, date(2023, 1, 1), date(2026, 5, 31))])
    t["listings"] = listings

    amenities = {"wifi": 0.92, "kitchen": 0.7, "washer": 0.5, "ac": 0.55, "workspace": 0.4, "parking": 0.3,
                 "pool": 0.12, "hot_tub": 0.08, "gym": 0.1, "pets_allowed": 0.2}
    la = []
    for lst in listings:
        chosen = [a for a, p in amenities.items() if rng.random() < p] or ["wifi"]
        la.extend([lst[0], a] for a in chosen)
    t["listing_amenities"] = la

    quality = {h[0]: (4.7 if h[4] else 4.1) + rng.uniform(-0.4, 0.3) for h in hosts}
    bookings, reviews = [], []
    for lst in listings:
        cur = max(lst[5], START) + timedelta(days=rng.randint(0, 20))
        while cur <= END:
            nights = rng.choices(range(1, 15), [10, 14, 14, 12, 10, 8, 9, 4, 3, 3, 2, 2, 1, 2])[0]
            status = "cancelled" if rng.random() < 0.15 else "confirmed"
            booked = datetime.combine(max(cur - timedelta(days=rng.randint(1, 120)), lst[5]), time()) + \
                timedelta(seconds=rng.randint(0, 86399))
            amount = round(nights * lst[4] * rng.uniform(0.9, 1.15) + rng.randint(20, 80), 2)
            bookings.append([None, lst[0], rng.randint(1, 1200), booked, cur, cur + timedelta(days=nights), status,
                             amount, lst[1]])
            cur = cur + timedelta(days=rng.randint(1, 5)) if status == "cancelled" else \
                cur + timedelta(days=nights + rng.randint(0, 25))
    bookings.sort(key=lambda b: (b[3], b[1]))
    for i, b in enumerate(bookings, 1):
        b[0] = i
        if b[6] == "confirmed" and b[5] < END and rng.random() < 0.55:
            created = datetime.combine(b[5], time()) + timedelta(days=rng.randint(0, 13), seconds=rng.randint(0, 86399))
            if created.date() <= END:
                rating = max(1, min(5, round(rng.gauss(quality[b[8]], 0.8))))
                reviews.append([b[0], rating, created])
    t["bookings"] = [b[:8] for b in bookings]
    reviews.sort(key=lambda r: r[2])
    t["reviews"] = reviews


# ----------------------------------------------------------------------------------------------- streaming + HR
def gen_streaming_hr(rng: random.Random, t: dict) -> None:
    """Gera os dominios de streaming, anuncios e RH.

    :param rng: gerador com seed fixa.
    :param t: linhas por tabela (preenchido no lugar).
    """
    w1 = ["Last", "Silent", "Broken", "Hidden", "Golden", "Northern", "Electric", "Lost", "Midnight", "Paper",
          "Crimson", "Wild", "Hollow", "Distant", "Final"]
    w2 = ["Harbor", "Signal", "Kingdom", "Garden", "Frontier", "Protocol", "Summer", "River", "Empire", "Letters",
          "Machine", "Orchard", "Station", "Echoes", "Voyage"]
    genres = ["Drama", "Comedy", "Thriller", "Sci-Fi", "Documentary", "Animation", "Romance", "Horror"]
    combos = [(a, b) for a in w1 for b in w2]
    rng.shuffle(combos)
    titles = []
    for tid in range(1, 151):
        kind = "movie" if rng.random() < 0.6 else "series"
        a, b = combos[tid]
        titles.append([tid, f"The {a} {b}", rng.choice(genres), kind, rng.randint(1995, 2026),
                       rng.randint(80, 160) if kind == "movie" else rng.randint(25, 60)])
    t["titles"] = titles
    profiles = []
    acc = 1
    pid = 1
    while pid <= 700:
        country = rng.choice(["US", "BR", "UK", "MX", "IN", "KR", "FR"])
        plan = rng.choices(["basic", "standard", "premium"], [35, 45, 20])[0]
        for _ in range(rng.randint(1, 4)):
            if pid > 700:
                break
            profiles.append([pid, acc, country, plan, rand_date(rng, date(2020, 1, 1), date(2026, 3, 31))])
            pid += 1
        acc += 1
    t["profiles"] = profiles
    pop = [rng.paretovariate(1.1) for _ in titles]
    views = []
    for _ in range(30000):
        ti = rng.choices(titles, pop)[0]
        if ti[3] == "movie":
            frac = rng.uniform(0.9, 1.0) if rng.random() < 0.35 else rng.uniform(0.05, 0.9)
            minutes = max(1, int(ti[5] * frac))
        else:
            minutes = max(1, int(ti[5] * rng.randint(1, 4) * rng.uniform(0.5, 1.0)))
        views.append([rng.randint(1, 700), ti[0], rand_ts(rng, date(2026, 4, 1), END), minutes,
                      rng.choices(["tv", "mobile", "web", "tablet"], [45, 30, 15, 10])[0]])
    views.sort(key=lambda v: (v[2], v[0]))
    t["views"] = [[i, *v] for i, v in enumerate(views, 1)]

    depts = ["Engineering", "Data", "Product", "Sales", "Marketing", "Finance", "People", "Legal"]
    t["departments"] = [[i, d] for i, d in enumerate(depts, 1)]
    emps = []

    def hire(dept, mgr, title, salary, d0=date(2016, 1, 1)):
        f, l = person(rng)
        emps.append([len(emps) + 1, f"{f} {l}", dept, mgr, title, salary, rand_date(rng, d0, date(2026, 5, 1))])
        return len(emps)

    ceo = hire(None, None, "CEO", 420000, date(2015, 1, 1))
    for dept_id, name in enumerate(depts, 1):
        if name == "Legal":
            hire(dept_id, ceo, "General Counsel", 250000)
            continue
        if name == "People":
            head = hire(dept_id, ceo, "Head of People", 150000)
            hire(dept_id, head, "HR Partner", 150000)
            continue
        head = hire(dept_id, ceo, f"VP {name}", rng.randrange(220000, 300001, 10000))
        for _ in range(rng.randint(2, 3)):
            mgr = hire(dept_id, head, f"{name} Manager", rng.randrange(150000, 200001, 5000))
            for _ in range(rng.randint(3, 6)):
                hire(dept_id, mgr, f"{name} Specialist", rng.randrange(80000, 150001, 5000))
    t["employees"] = emps


# ----------------------------------------------------------------------------------------------- escrita
#: Geradores por dominio. Todos compartilham o mesmo ``rng``: a ordem faz parte da seed (mudar a ordem muda os
#: dados e exige subir :data:`DATA_VERSION`).
GENERATORS = [gen_ecommerce, gen_social, gen_rides, gen_stays, gen_streaming_hr]


def build(force: bool = False) -> bool:
    """Gera os dados mockados em DuckDB e Parquet, se ainda nao existem na versao atual.

    :param force: gera de novo mesmo com a versao atual.
    :returns: ``True`` se gerou.
    """
    if not force and DUCKDB_FILE.exists():
        try:
            with duckdb.connect(str(DUCKDB_FILE), read_only=True) as con:
                if con.execute("SELECT value FROM _meta WHERE key = 'version'").fetchone()[0] == DATA_VERSION:
                    return False
        except Exception:
            pass
    rng = random.Random(2026)
    t: dict[str, list] = {}
    for generate in GENERATORS:
        generate(rng, t)

    STUDIO_DATA.mkdir(parents=True, exist_ok=True)
    tmp = DUCKDB_FILE.with_suffix(".tmp.duckdb")
    tmp.unlink(missing_ok=True)
    shutil.rmtree(PARQUET, ignore_errors=True)
    PARQUET.mkdir(parents=True)
    con = duckdb.connect(str(tmp))
    con.execute("SET TimeZone = 'UTC'")
    for name, (_, _, cols) in TABLES.items():
        rows = t[name]
        arrays = [pa.array([r[i] for r in rows], type=PA_TYPES[typ]) for i, (_, typ) in enumerate(cols)]
        tbl = pa.Table.from_arrays(arrays, names=[c for c, _ in cols])
        con.register("_src", tbl)
        con.execute(f"CREATE TABLE {name} AS SELECT * FROM _src")
        con.unregister("_src")
        # timestamps vao como TIMESTAMPTZ (UTC) para o Spark ler como TimestampType
        cols_sql = ", ".join(f"CAST({c} AS TIMESTAMPTZ) AS {c}" if typ == "TIMESTAMP" else c for c, typ in cols)
        target = (PARQUET / (name + ".parquet")).as_posix()
        con.execute(f"COPY (SELECT {cols_sql} FROM {name}) TO '{target}' (FORMAT parquet)")
    con.execute("CREATE TABLE _meta (key VARCHAR, value VARCHAR)")
    con.execute("INSERT INTO _meta VALUES ('version', ?)", [DATA_VERSION])
    con.close()
    DUCKDB_FILE.unlink(missing_ok=True)
    tmp.rename(DUCKDB_FILE)
    return True


if __name__ == "__main__":
    made = build(force="--force" in sys.argv)
    with duckdb.connect(str(DUCKDB_FILE), read_only=True) as c:
        for name in TABLES:
            print(f"{name:22s} {c.execute(f'SELECT COUNT(*) FROM {name}').fetchone()[0]:>8,}")
    print("gerado" if made else "ja estava atualizado", "->", DUCKDB_FILE)
