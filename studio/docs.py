"""Gera a documentacao de catalogo em docs/ a partir do conteudo (exercicios, guias, biblioteca, quiz, dados).

Uso::

    python -m studio.docs

Os arquivos gerados comecam com um aviso; edite o YAML em studio/content e rode de novo.
"""
from __future__ import annotations

from collections import Counter, defaultdict

import duckdb

from studio import content
from studio.datagen import TABLES
from studio.paths import DUCKDB_FILE, ROOT

DOCS = ROOT / "docs"
AUTO = "<!-- Arquivo gerado por `python -m studio.docs`. Edite o conteudo em studio/content e rode de novo. -->\n\n"
LEVEL = {"easy": "Fácil", "medium": "Médio", "hard": "Difícil"}
KIND = {"docs": "Documentação", "book": "Livro", "paper": "Artigo científico", "course": "Curso", "practice": "Prática",
        "video": "Vídeo", "article": "Artigo", "guide": "Guia", "tool": "Ferramenta"}
ENGINE = {"sql": "SQL (DuckDB)", "python": "Python", "spark": "PySpark", "text": "Texto"}


def md_escape(text: str) -> str:
    """Escapa texto para uma celula de tabela markdown.

    :param text: texto.
    :returns: texto sem ``|`` nem quebras de linha.
    """
    return str(text).replace("|", "\\|").replace("\n", " ")


def write(name: str, body: str) -> None:
    """Grava um documento gerado em ``docs/`` com o aviso de arquivo gerado.

    :param name: nome do arquivo.
    :param body: conteudo markdown.
    """
    DOCS.mkdir(exist_ok=True)
    (DOCS / name).write_text(AUTO + body.rstrip() + "\n", encoding="utf-8")
    print("docs/" + name)


def exercises_doc(cat: content.Catalog) -> None:
    """Gera ``docs/exercicios.md``: exercicios por trilha e simulados.

    :param cat: catalogo.
    """
    out = ["# Catálogo de exercícios\n",
           f"{len(cat.exercises)} exercícios em {len(content.TRACKS)} trilhas. Os enunciados estão em inglês, como na "
           "entrevista, com tradução para português no app (botão PT). Cada exercício tem solução de referência, "
           "dicas e a explicação \"Como pensar\".\n"]
    for t in content.TRACKS:
        exs = cat.by_track(t["id"])
        levels = Counter(e["level"] for e in exs)
        out.append(f"\n## {t['title']} ({len(exs)})\n")
        out.append(f"{t['blurb']}  \nFácil {levels['easy']} · Médio {levels['medium']} · Difícil {levels['hard']}\n")
        out.append("| Exercício | Nível | Motor | Empresas | Min | Assuntos |")
        out.append("|---|---|---|---|---|---|")
        for e in exs:
            pt = cat.pt_exercises.get(e["id"], {}).get("title")
            title = md_escape(e["title"]) + (f"<br><sub>{md_escape(pt)}</sub>" if pt and pt != e["title"] else "")
            out.append(f"| `{e['id']}`<br>{title} | {LEVEL[e['level']]} | {ENGINE.get(e['engine'], e['engine'])} | "
                       f"{md_escape(', '.join(e.get('companies') or []))} | {e.get('minutes', '')} | "
                       f"{md_escape(', '.join(e.get('tags') or []))} |")
    out.append("\n## Simulados\n")
    out.append("| Simulado | Empresa | Tempo | Itens |")
    out.append("|---|---|---|---|")
    for m in cat.mocks:
        items = "<br>".join(f"`{i}`" for i in m["items"])
        out.append(f"| {md_escape(m['title'])} | {m['company']} | {m['minutes']} min | {items} |")
    write("exercicios.md", "\n".join(out))


def guides_doc(cat: content.Catalog) -> None:
    """Gera ``docs/estudo.md``: guias com pontos-chave, exercicios e referencias.

    :param cat: catalogo.
    """
    total_refs = sum(len(g["references"]) for g in cat.guides.values())
    out = ["# Guias de estudo\n",
           f"{len(cat.guides)} guias em português, {sum(len(g['examples']) for g in cat.guides.values())} exemplos "
           f"executáveis e {total_refs} referências a autores e fontes primárias. No app, cada guia fica em "
           "**Estudo**, com botão *Rodar aqui* nos exemplos e ligação com os exercícios.\n"]
    by_track = defaultdict(list)
    for g in sorted(cat.guides.values(), key=lambda g: g["order"]):
        by_track[g["track"]].append(g)
    for t in content.GUIDE_TRACKS:
        if not by_track[t]:
            continue
        out.append(f"\n## {content.GUIDE_TRACK_TITLES[t]}\n")
        for g in by_track[t]:
            out.append(f"### {g['title']}\n")
            out.append(f"`{g['id']}` · {g['minutes']} min · {len(g['examples'])} exemplos\n")
            out.append(f"{g['summary']}\n")
            if g["takeaways"]:
                out.append("**Leve para a entrevista:**\n")
                out += [f"- {x}" for x in g["takeaways"]]
                out.append("")
            if g["exercises"]:
                out.append("**Pratique:** " + ", ".join(f"`{e}`" for e in g["exercises"]) + "\n")
            out.append("**Referências:**\n")
            for i, r in enumerate(g["references"], 1):
                it = cat.library[r["ref"]]
                author = f" — {it['author']}" if it.get("author") else ""
                out.append(f"{i}. [{md_escape(it['title'])}]({it['url']}){md_escape(author)}. {md_escape(r['where'])}")
            out.append("")
    write("estudo.md", "\n".join(out))


def library_doc(cat: content.Catalog) -> None:
    """Gera ``docs/biblioteca.md``: recursos por trilha e tipo.

    :param cat: catalogo.
    """
    items = list(cat.library.values())
    kinds = Counter(it["kind"] for it in items)
    out = ["# Biblioteca\n",
           f"{len(items)} recursos curados, todos com o link testado (HTTP 200 e título conferido) antes de entrar. "
           f"{sum(1 for it in items if it.get('free'))} são gratuitos. Os marcados como **essencial** são o mínimo "
           "recomendado.\n",
           "| Tipo | Quantidade |", "|---|---|"]
    out += [f"| {KIND.get(k, k)} | {n} |" for k, n in kinds.most_common()]
    for kind in ["paper", "book", "docs", "article", "guide", "course", "practice", "video", "tool"]:
        group = sorted((it for it in items if it["kind"] == kind), key=lambda it: it["title"].lower())
        if not group:
            continue
        out.append(f"\n## {KIND[kind]}\n")
        out.append("| Recurso | Autor | Trilhas | Por que ler |")
        out.append("|---|---|---|---|")
        for it in group:
            badge = " **essencial**" if it.get("level") == "essential" else ""
            price = "" if it.get("free") else " (pago)"
            tracks = ", ".join(content.GUIDE_TRACK_TITLES.get(t, t) for t in it["tracks"])
            out.append(f"| [{md_escape(it['title'])}]({it['url']}){badge}{price} | {md_escape(it.get('author', ''))} | "
                       f"{tracks} | {md_escape(it['why'])} |")
    write("biblioteca.md", "\n".join(out))


def theory_doc(cat: content.Catalog) -> None:
    """Gera ``docs/teoria.md``: perguntas do quiz por deck.

    :param cat: catalogo.
    """
    out = ["# Quiz de teoria\n",
           f"{len(cat.questions)} perguntas de múltipla escolha em {len(cat.theory)} decks, com explicação em português "
           "do porquê da resposta certa e do erro mais comum. As perguntas erradas voltam na revisão e trazem o guia "
           "correspondente para o plano do dia.\n",
           "| Deck | Perguntas | Exemplo |", "|---|---|---|"]
    for d in cat.theory:
        qs = d.get("questions") or []
        example = md_escape(qs[0]["q"]) if qs else ""
        out.append(f"| {d['title']} (`{d['id']}`) | {len(qs)} | {example} |")
    write("teoria.md", "\n".join(out))


def data_doc() -> None:
    """Gera ``docs/dados.md``: tabelas mockadas, colunas e volumes."""
    con = duckdb.connect(str(DUCKDB_FILE), read_only=True)
    out = ["# Dados mockados\n",
           "Gerados por `python -m studio.datagen` com seed fixa (sempre os mesmos dados), gravados em DuckDB "
           "(`data/studio/onsite.duckdb`) e Parquet (`data/studio/parquet/`). As anomalias (duplicatas, nulos, órfãos, "
           "fins de semana sem cotação, skew em New York) são intencionais: os exercícios dependem delas.\n"]
    by_domain = defaultdict(list)
    for name, (domain, desc, cols) in TABLES.items():
        by_domain[domain].append((name, desc, cols))
    total = 0
    for domain, tables in by_domain.items():
        out.append(f"\n## {domain}\n")
        for name, desc, cols in tables:
            n = con.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0]
            total += n
            out.append(f"### `{name}` · {n:,} linhas\n".replace(",", "."))
            out.append(f"{desc}\n")
            out.append("| Coluna | Tipo |")
            out.append("|---|---|")
            out += [f"| `{c}` | {t} |" for c, t in cols]
            out.append("")
    out.insert(2, f"**{len(TABLES)} tabelas, {total:,} linhas no total.**\n".replace(",", "."))
    con.close()
    write("dados.md", "\n".join(out))


#: Geradores de documento; cada um recebe o catalogo e grava o seu arquivo em ``docs/``.
GENERATORS = [exercises_doc, guides_doc, library_doc, theory_doc, lambda _cat: data_doc()]


def main() -> None:
    """Valida o catalogo e gera todos os documentos de :data:`GENERATORS`."""
    cat = content.load()
    if cat.errors:
        raise SystemExit("Conteudo com erros; rode python -m studio.validate_content:\n" + "\n".join(cat.errors[:10]))
    for generate in GENERATORS:
        generate(cat)


if __name__ == "__main__":
    main()
