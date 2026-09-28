"""Valida o conteudo: schema de cada exercicio, solucao de referencia passa, codigo inicial NAO passa.

Uso::

    python -m studio.validate_content                 # todas as trilhas, sem Spark
    python -m studio.validate_content etl modeling    # so essas trilhas
    python -m studio.validate_content --spark spark   # inclui exercicios Spark (sobe um Spark local)
    python -m studio.validate_content -v sql          # mostra as primeiras linhas de cada resultado
    python -m studio.validate_content --guides        # guias (roda cada exemplo) e biblioteca
    python -m studio.validate_content --i18n          # traducoes
    python -m studio.validate_content --links         # links da biblioteca testados na web (HTTP 200 + titulo)

Cada modo e uma funcao com a mesma assinatura (:data:`MODES`); o que muda entre motores fica nas estrategias de
:mod:`studio.engines` (:meth:`~studio.engines.base.ExecutionEngine.self_check` e
:meth:`~studio.engines.base.ExecutionEngine.run_example`).
"""
from __future__ import annotations

import sys
from collections.abc import Callable
from dataclasses import dataclass, field

from studio import content, engines


@dataclass
class Options:
    """Opcoes da linha de comando.

    :ivar targets: argumentos posicionais (trilhas ou arquivos de guia).
    :ivar spark: inclui os motores ``heavy`` (Spark).
    :ivar verbose: imprime amostras dos resultados.
    """

    targets: list[str] = field(default_factory=list)
    spark: bool = False
    verbose: bool = False

    @classmethod
    def parse(cls, argv: list[str]) -> "Options":
        """Le as opcoes de ``argv``.

        :param argv: argumentos sem o nome do programa.
        :returns: opcoes preenchidas.
        """
        return cls([a for a in argv if not a.startswith("-")], "--spark" in argv, "-v" in argv)


def check_exercise(ex: dict, spark: bool, verbose: bool) -> list[str]:
    """Valida o schema e, se o motor estiver habilitado, prova que o exercicio corrige de verdade.

    :param ex: exercicio do catalogo.
    :param spark: habilita motores ``heavy``; sem isso, eles so tem o schema validado.
    :param verbose: imprime amostras dos resultados.
    :returns: lista de problemas; vazia quando o exercicio esta correto.
    """
    errs = content.validate_exercise(ex, ex["track"])
    if errs:
        return errs
    engine = engines.get(ex["engine"])
    if engine.heavy and not spark:
        return []
    return engine.self_check(ex, verbose)


def _report(problems: list[str], summary: str) -> int:
    """Imprime o resumo e a lista de problemas.

    :param problems: problemas encontrados.
    :param summary: linha de resumo.
    :returns: codigo de saida (1 se houver problemas).
    """
    print(f"\n{summary}, {len(problems)} problema(s).")
    for p in problems:
        print(" -", p)
    return 1 if problems else 0


def _stop_heavy(opts: Options) -> None:
    """Desliga os runtimes caros ligados durante a validacao.

    :param opts: opcoes da execucao.
    """
    if opts.spark:
        for engine in engines.all_engines():
            if engine.heavy:
                engine.stop()


def validate_exercises(opts: Options) -> int:
    """Modo padrao: valida os exercicios das trilhas pedidas (ou de todas).

    :param opts: opcoes; ``targets`` sao ids de trilha (``theory`` so conta as perguntas).
    :returns: codigo de saida.
    """
    cat = content.load()
    problems: list[str] = []
    total = 0
    for t in opts.targets or content.TRACK_IDS:
        if t == "theory":
            print(f"theory: {len(cat.questions)} perguntas em {len(cat.theory)} decks")
            continue
        for ex in cat.by_track(t) if t in content.TRACK_IDS else []:
            total += 1
            errs = check_exercise(ex, opts.spark, opts.verbose)
            print(("FAIL " if errs else "ok   ") + ex["id"] + f"  [{ex['engine']}]")
            for e in errs:
                print("     ->", e)
            problems += errs
    problems += [e for e in cat.errors if e not in problems]
    _stop_heavy(opts)
    return _report(problems, f"{total} exercicio(s) verificados")


def validate_guides(opts: Options) -> int:
    """Valida guias (schema e cada exemplo executado no motor dele) e a biblioteca.

    :param opts: opcoes; ``targets`` filtram por arquivo de guia (com ou sem ``.yaml``).
    :returns: codigo de saida.
    """
    cat = content.load()
    files = opts.targets
    guides = [g for g in cat.guides.values() if not files or g["_file"] in files or g["_file"][:-5] in files]
    problems = [e for e in cat.errors if e.startswith(("guia", "biblioteca"))
                and (not files or any(g["id"] in e for g in guides) or e.startswith("biblioteca"))]
    for g in guides:
        errs = content.validate_guide(g, cat)
        for i, ex in enumerate(g["examples"], 1):
            engine = engines.get(ex.get("engine"))
            if engine.heavy and not opts.spark:
                continue
            msg = engine.run_example(ex["code"])
            if msg:
                errs.append(f"guia {g['id']}: exemplo {i} ({ex.get('title')}) falhou: {msg}")
        print(("FAIL " if errs else "ok   ") + g["id"] + f"  [{g['track']}, {len(g['examples'])} exemplos]")
        for e in errs:
            print("     ->", e)
        problems += [e for e in errs if e not in problems]
    _stop_heavy(opts)
    return _report(problems, f"{len(guides)} guia(s), {len(cat.library)} item(ns) na biblioteca")


def validate_i18n(opts: Options) -> int:
    """Valida as traducoes para portugues.

    :param opts: opcoes; ``targets`` sao trilhas (``theory`` inclui o quiz).
    :returns: codigo de saida.
    """
    cat = content.load()
    tracks = opts.targets or [*content.TRACK_IDS, "theory"]
    errs = content.validate_translations(cat, tracks)
    done = sum(1 for e in cat.exercises.values() if e["track"] in tracks and e["id"] in cat.pt_exercises)
    total = sum(1 for e in cat.exercises.values() if e["track"] in tracks)
    summary = f"traducoes pt: {done}/{total} exercicios"
    if "theory" in tracks:
        summary += f", {len(cat.pt_questions)}/{len(cat.questions)} perguntas"
    return _report(errs, summary)


def validate_links(opts: Options) -> int:
    """Valida na web os links da biblioteca: HTTP 200 e titulo da pagina coerente com o item.

    Precisa de internet. Titulo sem palavra em comum com o item vira aviso (o link pode ter mudado de conteudo),
    nao erro.

    :param opts: opcoes; ``targets`` filtram itens por id ou prefixo de id.
    :returns: codigo de saida (1 se algum link falhar).
    """
    from studio import weblinks

    cat = content.load()
    items = [it for iid, it in cat.library.items() if not opts.targets or any(iid.startswith(t) for t in opts.targets)]
    results = weblinks.check_all(items)
    problems, warnings = [], []
    for r in results:
        mark = "ok   " if r.ok and r.title_matches else ("WARN " if r.ok else "FAIL ")
        print(f"{mark}{r.item_id:34s} {r.status or '---'}  {r.page_title[:70] or r.error or ''}")
        if not r.ok:
            problems.append(f"biblioteca {r.item_id}: {r.error} ({r.url})")
        elif not r.title_matches:
            warnings.append(f"biblioteca {r.item_id}: titulo da pagina '{r.page_title[:80]}' nao lembra o item")
    for w in warnings:
        print(" ~", w)
    return _report(problems, f"{len(results)} link(s) testados na web, {len(warnings)} aviso(s)")


#: Modo selecionado pela flag; sem flag, :func:`validate_exercises`.
MODES: dict[str, Callable[[Options], int]] = {"--guides": validate_guides, "--i18n": validate_i18n,
                                              "--links": validate_links}


def main(argv: list[str]) -> int:
    """Ponto de entrada da linha de comando.

    :param argv: argumentos sem o nome do programa.
    :returns: codigo de saida.
    """
    mode = next((MODES[a] for a in argv if a in MODES), validate_exercises)
    return mode(Options.parse(argv))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
