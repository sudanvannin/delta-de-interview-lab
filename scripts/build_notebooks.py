"""Gera os notebooks das licoes em notebooks/.

Nao sobrescreve notebooks existentes (seu trabalho fica salvo). Use --force para regerar tudo
ou --only 03 para regerar um modulo.

    python scripts/build_notebooks.py [--force] [--only 03]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import nbformat as nbf
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from lessons import LESSONS  # noqa: E402

SETUP = """\
from pyspark.sql import functions as F, Window
from sparklab import get_spark, check, hint, solution
from sparklab.tables import read, register_views
from sparklab.paths import RAW, LAKE, CHECKPOINTS

spark = get_spark()
print("Spark", spark.version, "- UI em http://localhost:4040")"""


SOURCES = [
    ("Spark", "Documentacao oficial do Apache Spark (versao 4.0.4, a instalada aqui)"),
    ("Databricks", "Documentacao do Databricks"),
    ("Delta", "Delta Lake open source (o que roda neste laboratorio)"),
]


def references_cell(refs: list[dict]) -> str:
    """Celula final com as referencias do modulo (curriculum.yaml), agrupadas por fonte."""
    lines = ["## Referencias", "",
             "Leia depois de terminar o notebook - ou antes, se algo nao ficou claro. "
             "As paginas do Databricks explicam o mesmo Spark; recursos exclusivos da plataforma "
             "(Photon, Auto Loader, liquid clustering, Unity Catalog) nao rodam aqui, mas os conceitos sao os mesmos."]
    for source, label in SOURCES:
        group = [r for r in refs if r["source"] == source]
        if group:
            lines += ["", f"**{label}**", ""] + [f"- [{r['title']}]({r['url']})" for r in group]
    return "\n".join(lines)


def load_references() -> dict[str, list[dict]]:
    modules = yaml.safe_load((ROOT / "curriculum.yaml").read_text(encoding="utf-8"))["modules"]
    return {Path(m["notebook"]).stem: m.get("references", []) for m in modules}


def build(key: str, cells: list[tuple[str, str]], force: bool, refs: list[dict]) -> None:
    path = ROOT / "notebooks" / f"{key}.ipynb"
    if path.exists() and not force:
        print(f"= {path.name} ja existe (use --force para regerar)")
        return
    nb = nbf.v4.new_notebook()
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    out = []
    for kind, src in cells:
        src = src.replace("@setup", SETUP).strip("\n")
        out.append(nbf.v4.new_markdown_cell(src) if kind == "md" else nbf.v4.new_code_cell(src))
    if refs:
        out.append(nbf.v4.new_markdown_cell(references_cell(refs)))
    nb.cells = out
    path.parent.mkdir(exist_ok=True)
    nbf.write(nb, path)
    print(f"+ {path.name}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--only")
    args = ap.parse_args()
    refs = load_references()
    for key, cells in LESSONS.items():
        if args.only and not key.startswith(args.only):
            continue
        build(key, cells, args.force or bool(args.only), refs.get(key, []))


if __name__ == "__main__":
    main()
