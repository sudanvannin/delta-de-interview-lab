"""Carrega e valida o conteudo (studio/content/*.yaml)."""
from __future__ import annotations

import re
from pathlib import Path

import yaml

from studio.datagen import TABLES
from studio.paths import CONTENT

TRACKS = [
    {"id": "sql", "title": "SQL", "short": "SQL", "engine": "sql",
     "blurb": "Window functions, CTEs, joins, coortes, sessionizacao. O filtro numero 1 de toda entrevista de DE."},
    {"id": "python", "title": "Python", "short": "PY", "engine": "python",
     "blurb": "Manipulacao de dados sem pandas, estilo phone screen da Meta/Amazon."},
    {"id": "spark", "title": "Spark", "short": "SPK", "engine": "spark",
     "blurb": "PySpark DataFrame API, windows, joins, planos fisicos, Delta. Roda num Spark local de verdade."},
    {"id": "etl", "title": "ETL / ELT", "short": "ETL", "engine": None,
     "blurb": "Dedupe, MERGE, SCD2, CDC, idempotencia, cargas incrementais e qualidade de dados."},
    {"id": "modeling", "title": "Modelagem", "short": "MOD", "engine": None,
     "blurb": "Star schema, grao, fatos e dimensoes, bridge tables, armadilhas de fan-out."},
    {"id": "design", "title": "System Design", "short": "SD", "engine": "text",
     "blurb": "Pipelines batch e streaming, lakehouse, CDC, LLM pipelines. Com rubrica e resposta modelo."},
    {"id": "behavioral", "title": "Comportamental", "short": "BEH", "engine": "text",
     "blurb": "Historias STAR para Leadership Principles da Amazon e perguntas de conflito/impacto da Meta."},
]
TRACK_IDS = [t["id"] for t in TRACKS]
ENGINES = {"sql", "python", "spark", "text"}
LEVELS = {"easy": 1, "medium": 2, "hard": 3}
REQUIRED = {
    "sql": ["tables", "starter", "solution"],
    "python": ["starter", "solution", "tests"],
    "spark": ["starter", "solution"],
    "text": ["template", "rubric", "reference"],
}
COMMON = ["id", "title", "level", "prompt", "minutes"]


def _read(name: str) -> dict:
    path = CONTENT / name
    if not path.exists():
        return {}
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def validate_exercise(ex: dict, track: str) -> list[str]:
    errs = []
    eid = ex.get("id", "?")
    for f in COMMON:
        if not ex.get(f):
            errs.append(f"{eid}: campo obrigatorio ausente: {f}")
    if ex.get("level") not in LEVELS:
        errs.append(f"{eid}: level deve ser easy|medium|hard")
    engine = ex.get("engine")
    if engine not in ENGINES:
        errs.append(f"{eid}: engine invalido ({engine}); use sql|python|spark|text")
        return errs
    for f in REQUIRED[engine]:
        if not ex.get(f):
            errs.append(f"{eid}: engine {engine} exige o campo {f}")
    for t in ex.get("tables") or []:
        if t not in TABLES:
            errs.append(f"{eid}: tabela desconhecida {t}")
    if engine == "python":
        for t in ex.get("tests") or []:
            if not isinstance(t, dict) or not t.get("name") or not t.get("code"):
                errs.append(f"{eid}: cada teste precisa de name e code")
    cfg = ex.get("check") or {}
    if engine == "sql" and cfg.get("mode") == "state" and not cfg.get("queries"):
        errs.append(f"{eid}: check.mode=state exige check.queries")
    for f in ("hints", "companies", "tags", "rubric"):
        if f in ex and not isinstance(ex[f], list):
            errs.append(f"{eid}: {f} deve ser lista")
    return errs


def track_files(track: str) -> list[str]:
    """<trilha>.yaml + extras <trilha>.<qualquer>.yaml (ex.: sql.extra.yaml)."""
    extras = sorted(p.name for p in CONTENT.glob(f"{track}.*.yaml"))
    return [f"{track}.yaml", *extras]


def load_track(track: str) -> list[dict]:
    exercises = []
    for name in track_files(track):
        exercises += _read(name).get("exercises") or []
    meta = next(t for t in TRACKS if t["id"] == track)
    out = []
    for i, ex in enumerate(exercises):
        ex = dict(ex)
        ex["track"] = track
        ex.setdefault("engine", meta["engine"])
        ex.setdefault("companies", [])
        ex.setdefault("tags", [])
        ex.setdefault("hints", [])
        ex.setdefault("tables", [])
        ex["order"] = i
        out.append(ex)
    return out


class Catalog:
    def __init__(self) -> None:
        self.exercises: dict[str, dict] = {}
        self.errors: list[str] = []
        for t in TRACK_IDS:
            for ex in load_track(t):
                self.errors += validate_exercise(ex, t)
                if ex.get("id") in self.exercises:
                    self.errors.append(f"id duplicado: {ex['id']}")
                self.exercises[ex["id"]] = ex
        self.theory = _read("theory.yaml").get("decks") or []
        self.mocks = _read("mocks.yaml").get("mocks") or []
        self.datacamp = _read("datacamp.yaml").get("areas") or []
        seen = set()
        for deck in self.theory:
            for q in deck.get("questions") or []:
                q["deck"] = deck["id"]
                if q.get("id") in seen:
                    self.errors.append(f"pergunta duplicada: {q.get('id')}")
                seen.add(q.get("id"))
                opts = q.get("options") or []
                if len(opts) < 2 or not isinstance(q.get("answer"), int) or not 0 <= q["answer"] < len(opts):
                    self.errors.append(f"pergunta invalida: {q.get('id')}")
        self.questions = {q["id"]: q for d in self.theory for q in d.get("questions") or []}
        self.pt_exercises, self.pt_questions = load_translations("pt")
        for m in self.mocks:
            for item in m.get("items") or []:
                if item not in self.exercises:
                    self.errors.append(f"simulado {m.get('id')}: exercicio inexistente {item}")
        try:
            lib_items = _read("library.yaml").get("items") or []
        except yaml.YAMLError as e:
            lib_items = []
            self.errors.append(f"biblioteca: YAML invalido em library.yaml: {str(e).splitlines()[0]}")
        self.library = {it["id"]: it for it in lib_items if isinstance(it, dict) and it.get("id")}
        self.guides: dict[str, dict] = {}
        for i, g in enumerate(load_guides()):
            if g.get("id") in self.guides:
                self.errors.append(f"guia duplicado: {g.get('id')}")
            g["order"] = i
            self.guides[g["id"]] = g
        self.errors += validate_library(self.library) + list(GUIDE_FILE_ERRORS)
        for g in self.guides.values():
            self.errors += validate_guide(g, self)

    def guides_for_exercise(self, eid: str, limit: int = 3) -> list[dict]:
        """Guias que citam o exercicio; depois os da mesma trilha com mais tags em comum."""
        ex = self.exercises[eid]
        tags = {t.lower() for t in ex.get("tags") or []}
        scored = []
        for g in self.guides.values():
            explicit = eid in (g.get("exercises") or [])
            overlap = len(tags & {t.lower() for t in g.get("tags") or []})
            same_track = g["track"] == ex["track"]
            if explicit or (same_track and overlap):
                scored.append((0 if explicit else 1, -overlap, g["order"], g))
        return [s[-1] for s in sorted(scored, key=lambda s: s[:3])[:limit]]

    def by_track(self, track: str) -> list[dict]:
        return sorted((e for e in self.exercises.values() if e["track"] == track),
                      key=lambda e: (LEVELS.get(e["level"], 9), e["order"]))


def load() -> Catalog:
    return Catalog()


# ------------------------------------------------------------------ estudo: guias e biblioteca
GUIDE_TRACKS = ["sql", "python", "spark", "etl", "modeling", "streaming", "design", "behavioral"]
GUIDE_TRACK_TITLES = {"sql": "SQL", "python": "Python", "spark": "Spark", "etl": "ETL / ELT", "modeling": "Modelagem",
                      "streaming": "Streaming", "design": "System Design", "behavioral": "Comportamental"}
LIBRARY_KINDS = {"docs", "book", "paper", "course", "practice", "video", "article", "guide", "tool"}
DECKS = {"spark", "sql", "modeling", "storage", "streaming", "pipelines"}


GUIDE_FILE_ERRORS: list[str] = []


def load_guides() -> list[dict]:
    out = []
    GUIDE_FILE_ERRORS.clear()
    for path in sorted((CONTENT / "guides").glob("*.yaml")):
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError as e:  # arquivo sendo escrito ou quebrado: nao derruba o resto
            GUIDE_FILE_ERRORS.append(f"guia: YAML invalido em guides/{path.name}: {str(e).splitlines()[0]}")
            continue
        for g in data.get("guides") or []:
            g = dict(g)
            g["_file"] = path.name
            g.setdefault("examples", [])
            g.setdefault("exercises", [])
            g.setdefault("library", [])
            g.setdefault("tags", [])
            g.setdefault("decks", [])
            g.setdefault("takeaways", [])
            g.setdefault("pitfalls", [])
            g.setdefault("references", [])
            out.append(g)
    return out


def validate_guide(g: dict, cat: "Catalog") -> list[str]:
    gid = g.get("id", "?")
    errs = [f"guia {gid}: campo obrigatorio ausente: {f}" for f in ("id", "track", "title", "summary", "body", "minutes")
            if not g.get(f)]
    if g.get("track") not in GUIDE_TRACKS:
        errs.append(f"guia {gid}: track deve ser um de {GUIDE_TRACKS}")
    for e in g["exercises"]:
        if e not in cat.exercises:
            errs.append(f"guia {gid}: exercicio inexistente {e}")
    refs = g.get("references") or []
    if len(refs) < 3:
        errs.append(f"guia {gid}: inclua pelo menos 3 referencias (references) da biblioteca")
    for r in refs:
        if not isinstance(r, dict) or r.get("ref") not in cat.library:
            errs.append(f"guia {gid}: referencia inexistente na biblioteca: {r.get('ref') if isinstance(r, dict) else r}")
        elif not r.get("where"):
            errs.append(f"guia {gid}: referencia {r['ref']} sem 'where' (capitulo/secao/o que ler)")
    if "](http" in (g.get("body") or ""):
        errs.append(f"guia {gid}: nao coloque links externos no body; referencias externas vem da biblioteca")
    for d in g["decks"]:
        if d not in DECKS:
            errs.append(f"guia {gid}: deck invalido {d}")
    for i, ex in enumerate(g["examples"]):
        if ex.get("engine") not in ("sql", "python", "spark") or not ex.get("code") or not ex.get("title"):
            errs.append(f"guia {gid}: exemplo {i + 1} precisa de title, engine (sql|python|spark) e code")
    for f in ("takeaways", "pitfalls", "tags"):
        if not isinstance(g.get(f), list):
            errs.append(f"guia {gid}: {f} deve ser lista")
    return errs


def validate_library(items: dict) -> list[str]:
    errs = []
    for iid, it in items.items():
        for f in ("title", "kind", "url", "tracks", "why"):
            if not it.get(f):
                errs.append(f"biblioteca {iid}: campo obrigatorio ausente: {f}")
        if it.get("kind") not in LIBRARY_KINDS:
            errs.append(f"biblioteca {iid}: kind deve ser um de {sorted(LIBRARY_KINDS)}")
        if not str(it.get("url", "")).startswith("https://"):
            errs.append(f"biblioteca {iid}: url deve comecar com https://")
        if "free" not in it:
            errs.append(f"biblioteca {iid}: informe free: true/false")
        for t in it.get("tracks") or []:
            if t not in GUIDE_TRACKS:
                errs.append(f"biblioteca {iid}: track invalida {t}")
        if not isinstance(it.get("topics", []), list):
            errs.append(f"biblioteca {iid}: topics deve ser lista")
    return errs


def library_for(cat: "Catalog", track: str, tags: list[str], limit: int = 4) -> list[dict]:
    """Itens da biblioteca da trilha, priorizando os que compartilham assuntos com as tags dadas."""
    want = {t.lower() for t in tags}
    scored = []
    for it in cat.library.values():
        if track not in (it.get("tracks") or []):
            continue
        overlap = len(want & {t.lower() for t in it.get("topics") or []})
        scored.append((-overlap, 0 if it.get("level") == "essential" else 1, 0 if it.get("free") else 1, it["title"], it))
    return [s[-1] for s in sorted(scored, key=lambda s: s[:4])[:limit]]


# ------------------------------------------------------------------ traducoes (content/i18n/<lang>/*.yaml)
TRANSLATABLE = ("title", "prompt", "rubric", "reference")
BACKTICK = re.compile(r"`([^`\n]+)`")
FENCE = re.compile(r"```.*?```", re.S)


def load_translations(lang: str) -> tuple[dict, dict]:
    exercises: dict[str, dict] = {}
    questions: dict[str, dict] = {}
    for path in sorted((CONTENT / "i18n" / lang).glob("*.yaml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        exercises.update(data.get("exercises") or {})
        questions.update(data.get("questions") or {})
    return exercises, questions


def check_translation(en: dict, pt: dict, eid: str) -> list[str]:
    """Traducao preserva identificadores entre crases, blocos de codigo e o tamanho das listas."""
    errs = []
    for field in ("title", "prompt", "reference", "q"):
        src, dst = en.get(field), pt.get(field)
        if not src:
            continue
        if not dst:
            errs.append(f"{eid}: falta traducao de {field}")
            continue
        missing = sorted(set(BACKTICK.findall(FENCE.sub("", src))) - set(BACKTICK.findall(FENCE.sub("", dst))))
        if missing:
            errs.append(f"{eid}.{field}: trechos entre crases alterados/ausentes: {missing[:6]}")
        if [b.strip() for b in FENCE.findall(src)] != [b.strip() for b in FENCE.findall(dst)]:
            errs.append(f"{eid}.{field}: blocos de codigo (```) devem ficar identicos ao original")
    for field in ("rubric", "options"):
        if en.get(field):
            if not isinstance(pt.get(field), list) or len(pt[field]) != len(en[field]):
                errs.append(f"{eid}: {field} deve ter {len(en[field])} itens, na mesma ordem")
    return errs


def validate_translations(cat: "Catalog", tracks: list[str] | None = None, require_all: bool = True) -> list[str]:
    errs = []
    want_quiz = tracks is None or "theory" in tracks
    for eid, pt in cat.pt_exercises.items():
        if eid not in cat.exercises:
            errs.append(f"traducao de exercicio inexistente: {eid}")
            continue
        if tracks is None or cat.exercises[eid]["track"] in tracks:
            errs += check_translation(cat.exercises[eid], pt, eid)
    for qid, pt in cat.pt_questions.items():
        if qid not in cat.questions:
            errs.append(f"traducao de pergunta inexistente: {qid}")
        elif want_quiz:
            errs += check_translation(cat.questions[qid], pt, qid)
    if require_all:
        for eid, ex in cat.exercises.items():
            if (tracks is None or ex["track"] in tracks) and eid not in cat.pt_exercises:
                errs.append(f"sem traducao: {eid}")
        if want_quiz:
            errs += [f"sem traducao: {q}" for q in cat.questions if q not in cat.pt_questions]
    return errs


def path_of(track: str) -> Path:
    return CONTENT / f"{track}.yaml"
