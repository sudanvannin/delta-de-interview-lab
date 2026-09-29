"""Estado do aluno em SQLite (``data/studio/onsite.db``): tentativas, rascunhos, respostas, plano do dia.

Cada funcao abre e fecha a propria conexao (o banco e pequeno e local); escritas sao serializadas por um lock.

O schema e versionado com ``PRAGMA user_version``: cada item de :data:`MIGRATIONS` leva o banco para a versao
seguinte e roda uma unica vez. Mudancas de schema entram como uma migracao nova no fim da lista, nunca editando as
antigas, para o progresso de quem ja usa o app nunca quebrar. :func:`backup` guarda uma copia por dia e
:func:`export_data`/:func:`import_data` levam o progresso para outra maquina.
"""
from __future__ import annotations

import json
import sqlite3
import threading
from contextlib import closing
from datetime import date, datetime, timedelta
from pathlib import Path

from studio.paths import STORE_DB

SCHEMA = """
CREATE TABLE IF NOT EXISTS attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT, exercise_id TEXT NOT NULL, track TEXT, passed INTEGER NOT NULL,
    ms INTEGER, reason TEXT, ts TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS attempts_ex ON attempts (exercise_id);
CREATE TABLE IF NOT EXISTS drafts (exercise_id TEXT PRIMARY KEY, code TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS solutions_seen (exercise_id TEXT PRIMARY KEY, ts TEXT);
CREATE TABLE IF NOT EXISTS writeups (exercise_id TEXT PRIMARY KEY, content TEXT, rubric TEXT, self_score INTEGER,
    done INTEGER DEFAULT 0, updated_at TEXT, done_at TEXT);
CREATE TABLE IF NOT EXISTS quiz_answers (id INTEGER PRIMARY KEY AUTOINCREMENT, qid TEXT, deck TEXT,
    correct INTEGER, ts TEXT);
CREATE TABLE IF NOT EXISTS datacamp (course_id TEXT PRIMARY KEY, status TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS plans (day TEXT PRIMARY KEY, items TEXT);
CREATE TABLE IF NOT EXISTS plan_checks (day TEXT, item_key TEXT, ts TEXT, PRIMARY KEY (day, item_key));
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS guide_reads (guide_id TEXT PRIMARY KEY, first_ts TEXT, last_ts TEXT, times INTEGER);
CREATE TABLE IF NOT EXISTS mock_runs (id INTEGER PRIMARY KEY AUTOINCREMENT, mock_id TEXT, started_at TEXT,
    finished_at TEXT, result TEXT);
"""
#: Migracoes em ordem; a de indice ``i`` leva o banco da versao ``i`` para ``i + 1``.
MIGRATIONS: list[str] = [
    SCHEMA,
    """
    CREATE INDEX IF NOT EXISTS attempts_ts ON attempts (ts);
    CREATE TABLE IF NOT EXISTS writeup_reviews (id INTEGER PRIMARY KEY AUTOINCREMENT, exercise_id TEXT NOT NULL,
        content_hash TEXT, model TEXT, review TEXT, ts TEXT NOT NULL);
    CREATE INDEX IF NOT EXISTS writeup_reviews_ex ON writeup_reviews (exercise_id);
    """,
    """
    CREATE TABLE IF NOT EXISTS ai_requests (id TEXT PRIMARY KEY, task TEXT NOT NULL, context_key TEXT, provider TEXT,
        model TEXT, question TEXT, response TEXT, status TEXT, error TEXT, ms INTEGER, ts TEXT NOT NULL);
    CREATE INDEX IF NOT EXISTS ai_requests_ctx ON ai_requests (context_key, ts);
    """,
    """
    CREATE TABLE IF NOT EXISTS card_reviews (card_id TEXT PRIMARY KEY, box INTEGER NOT NULL, due TEXT NOT NULL,
        reviews INTEGER NOT NULL DEFAULT 0, lapses INTEGER NOT NULL DEFAULT 0, last_ts TEXT);
    CREATE TABLE IF NOT EXISTS card_log (id INTEGER PRIMARY KEY AUTOINCREMENT, card_id TEXT, knew INTEGER, ts TEXT);
    """,
    # envios ja processados da fila offline do celular (reenvio nao duplica resposta nem revisao)
    """
    CREATE TABLE IF NOT EXISTS client_events (event_id TEXT PRIMARY KEY, ts TEXT);
    """,
]
SCHEMA_VERSION = len(MIGRATIONS)
BACKUP_KEEP = 14
_lock = threading.RLock()
_migrated: set[str] = set()


def now() -> str:
    """Agora, em ISO sem microssegundos.

    :returns: ``AAAA-MM-DDTHH:MM:SS``.
    """
    return datetime.now().isoformat(timespec="seconds")


def today() -> str:
    """Hoje, em ISO.

    :returns: ``AAAA-MM-DD``.
    """
    return date.today().isoformat()


def migrate(c: sqlite3.Connection) -> int:
    """Aplica as migracoes pendentes.

    :param c: conexao aberta.
    :returns: versao do schema depois de migrar.
    :raises RuntimeError: se o banco e de uma versao mais nova do que este codigo conhece.
    """
    version = c.execute("PRAGMA user_version").fetchone()[0]
    if version > SCHEMA_VERSION:
        raise RuntimeError(f"onsite.db esta na versao {version}, mas este codigo so conhece ate {SCHEMA_VERSION}. "
                           "Atualize o app.")
    for target, script in enumerate(MIGRATIONS[version:], start=version + 1):
        c.executescript(script)
        c.execute(f"PRAGMA user_version = {target}")
        c.commit()
    return max(version, SCHEMA_VERSION)


def _conn() -> sqlite3.Connection:
    """Abre o SQLite (criando o arquivo e migrando o schema na primeira conexao do processo).

    :returns: conexao com ``row_factory`` de dicionario.
    """
    STORE_DB.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(STORE_DB, timeout=10)
    c.row_factory = sqlite3.Row
    key = str(STORE_DB)
    if key not in _migrated:
        with _lock:
            if key not in _migrated:
                migrate(c)
                _migrated.add(key)
    return c


def schema_version() -> int:
    """Versao atual do schema do banco.

    :returns: ``PRAGMA user_version``.
    """
    return _read("PRAGMA user_version")[0][0]


def _write(sql: str, params: tuple = ()) -> int:
    """Executa um comando de escrita, serializado entre threads.

    :param sql: comando SQL.
    :param params: parametros posicionais.
    :returns: ``lastrowid`` do comando.
    """
    with _lock, closing(_conn()) as c, c:
        return c.execute(sql, params).lastrowid


def _read(sql: str, params: tuple = ()) -> list[sqlite3.Row]:
    """Executa uma consulta.

    :param sql: consulta SQL.
    :param params: parametros posicionais.
    :returns: linhas (acesso por nome de coluna).
    """
    with closing(_conn()) as c:
        return c.execute(sql, params).fetchall()


# ------------------------------------------------------------------ backup, exportacao e importacao
def backup_dir() -> Path:
    """Pasta dos backups diarios (ao lado do banco).

    :returns: caminho da pasta.
    """
    return STORE_DB.parent / "backups"


def _copy_to(target: Path) -> None:
    """Copia o banco inteiro para ``target`` com a API de backup do SQLite (segura com o app em uso).

    Abre o arquivo direto, sem :func:`_conn`: o backup da subida sai antes de qualquer migracao.
    """
    target.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(STORE_DB, timeout=10)) as src, closing(sqlite3.connect(target)) as dst:
        src.backup(dst)


def backup(keep: int = BACKUP_KEEP) -> Path | None:
    """Copia o banco para ``backups/onsite-AAAA-MM-DD.db`` (uma vez por dia) e apaga as copias alem de ``keep``.

    :param keep: quantas copias diarias manter.
    :returns: caminho da copia criada, ou ``None`` se a de hoje ja existia ou ainda nao ha banco.
    """
    if not STORE_DB.exists():
        return None
    target = backup_dir() / f"onsite-{today()}.db"
    created = None
    if not target.exists():
        _copy_to(target)
        created = target
    for old in sorted(backup_dir().glob("onsite-*.db"), reverse=True)[keep:]:
        old.unlink(missing_ok=True)
    return created


def _tables(c: sqlite3.Connection) -> list[str]:
    """Tabelas de dados do banco (sem as internas do SQLite)."""
    return [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type = 'table' "
                                    "AND name NOT LIKE 'sqlite_%' ORDER BY name")]


def export_data() -> dict:
    """Todo o progresso em JSON, para guardar ou levar para outra maquina.

    :returns: ``app``, ``schema_version``, ``exported_at`` e ``tables`` (linhas de cada tabela).
    """
    with closing(_conn()) as c:
        tables = {t: [dict(r) for r in c.execute(f"SELECT * FROM {t}")] for t in _tables(c)}
    return {"app": "delta", "schema_version": schema_version(), "exported_at": now(), "tables": tables}


def import_data(data: dict) -> dict[str, int]:
    """Substitui o progresso pelo de uma exportacao, guardando antes uma copia do banco atual em ``backups/``.

    So entram tabelas e colunas que existem no banco atual; tudo roda numa transacao.

    :param data: conteudo gerado por :func:`export_data`.
    :returns: linhas importadas por tabela.
    :raises ValueError: se o arquivo nao e uma exportacao do delta ou vem de um schema mais novo.
    """
    if not isinstance(data, dict) or data.get("app") != "delta" or not isinstance(data.get("tables"), dict):
        raise ValueError("o arquivo nao e uma exportacao do delta")
    if int(data.get("schema_version") or 0) > SCHEMA_VERSION:
        raise ValueError("exportacao feita por uma versao mais nova do app")
    _copy_to(backup_dir() / f"antes-da-importacao-{now().replace(':', '')}.db")
    counts: dict[str, int] = {}
    with _lock, closing(_conn()) as c, c:
        known = {t: [r[1] for r in c.execute(f"PRAGMA table_info({t})")] for t in _tables(c)}
        for table, rows in data["tables"].items():
            if table not in known or not isinstance(rows, list):
                continue
            c.execute(f"DELETE FROM {table}")
            for row in rows:
                cols = [k for k in row if k in known[table]]
                if cols:
                    c.execute(f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})",
                              [row[k] for k in cols])
            counts[table] = len(rows)
    return counts


# ------------------------------------------------------------------ tentativas / status
def record_attempt(exercise_id: str, track: str, passed: bool, ms: int | None, reason: str = "") -> None:
    """Registra uma tentativa de correcao.

    :param exercise_id: id do exercicio.
    :param track: trilha.
    :param passed: se passou.
    :param ms: duracao da correcao.
    :param reason: motivo da reprovacao (truncado em 1000 caracteres).
    """
    _write("INSERT INTO attempts (exercise_id, track, passed, ms, reason, ts) VALUES (?, ?, ?, ?, ?, ?)",
           (exercise_id, track, int(passed), ms, (reason or "")[:1000], now()))


def status() -> dict[str, dict]:
    """Estado de cada exercicio a partir de tentativas, respostas escritas e solucoes vistas.

    :returns: por exercicio: ``passed``, ``attempts``, ``last_ts``, ``first_pass``, ``best_ms`` e, quando
        aplicavel, ``written`` e ``solution_seen``.
    """
    out: dict[str, dict] = {}
    for r in _read("""SELECT exercise_id, MAX(passed) p, COUNT(*) n, MAX(ts) last,
                             MIN(CASE WHEN passed = 1 THEN ts END) first_pass,
                             MIN(CASE WHEN passed = 1 THEN ms END) best_ms
                      FROM attempts GROUP BY exercise_id"""):
        out[r["exercise_id"]] = {"passed": bool(r["p"]), "attempts": r["n"], "last_ts": r["last"],
                                 "first_pass": r["first_pass"], "best_ms": r["best_ms"]}
    for r in _read("SELECT exercise_id, done, updated_at, done_at FROM writeups"):
        s = out.setdefault(r["exercise_id"], {"passed": False, "attempts": 0, "last_ts": None, "first_pass": None})
        s["written"] = True
        if r["done"]:
            s["passed"] = True
            s["first_pass"] = s["first_pass"] or r["done_at"]
        s["last_ts"] = max(filter(None, [s["last_ts"], r["updated_at"]]), default=None)
    for r in _read("SELECT exercise_id FROM solutions_seen"):
        out.setdefault(r["exercise_id"], {"passed": False, "attempts": 0, "last_ts": None,
                                          "first_pass": None})["solution_seen"] = True
    return out


def pass_history() -> dict[str, dict]:
    """Historico de cada exercicio tentado, base da revisao espacada e dos pontos fracos.

    :returns: por exercicio: ``attempts``, ``passes``, ``pass_days`` (dias distintos com aprovacao, em ordem),
        ``last_ts`` e ``last_passed`` (resultado da ultima tentativa).
    """
    out: dict[str, dict] = {}
    for r in _read("SELECT exercise_id, passed, ts FROM attempts ORDER BY ts, id"):
        h = out.setdefault(r["exercise_id"], {"attempts": 0, "passes": 0, "pass_days": [], "last_ts": None,
                                               "last_passed": None})
        h["attempts"] += 1
        if r["passed"]:
            h["passes"] += 1
            if not h["pass_days"] or h["pass_days"][-1] != r["ts"][:10]:
                h["pass_days"].append(r["ts"][:10])
        h["last_ts"], h["last_passed"] = r["ts"], bool(r["passed"])
    return out


def passed_on(day: str) -> set[str]:
    """Exercicios aprovados num dia.

    :param day: data ISO.
    :returns: ids dos exercicios.
    """
    return {r["exercise_id"] for r in _read(
        "SELECT DISTINCT exercise_id FROM attempts WHERE passed = 1 AND substr(ts, 1, 10) = ?", (day,))}


def recent_attempts(limit: int = 30) -> list[dict]:
    """Ultimas tentativas, da mais recente para a mais antiga.

    :param limit: maximo de linhas.
    :returns: tentativas.
    """
    return [dict(r) for r in _read("SELECT exercise_id, track, passed, ms, reason, ts FROM attempts "
                                   "ORDER BY id DESC LIMIT ?", (limit,))]


def mark_solution_seen(exercise_id: str) -> None:
    """Registra que o aluno abriu a solucao do exercicio.

    :param exercise_id: id do exercicio.
    """
    _write("INSERT OR IGNORE INTO solutions_seen VALUES (?, ?)", (exercise_id, now()))


# ------------------------------------------------------------------ rascunhos e textos
def get_draft(exercise_id: str) -> str | None:
    """Rascunho salvo do editor.

    :param exercise_id: id do exercicio.
    :returns: codigo, ou ``None``.
    """
    rows = _read("SELECT code FROM drafts WHERE exercise_id = ?", (exercise_id,))
    return rows[0]["code"] if rows else None


def save_draft(exercise_id: str, code: str) -> None:
    """Salva (ou substitui) o rascunho do editor.

    :param exercise_id: id do exercicio.
    :param code: codigo.
    """
    _write("INSERT INTO drafts VALUES (?, ?, ?) ON CONFLICT(exercise_id) DO UPDATE SET code = excluded.code, "
           "updated_at = excluded.updated_at", (exercise_id, code, now()))


def delete_draft(exercise_id: str) -> None:
    """Apaga o rascunho (o editor volta ao codigo inicial).

    :param exercise_id: id do exercicio.
    """
    _write("DELETE FROM drafts WHERE exercise_id = ?", (exercise_id,))


def get_writeup(exercise_id: str) -> dict | None:
    """Resposta escrita de um exercicio de texto.

    :param exercise_id: id do exercicio.
    :returns: resposta com ``rubric`` ja decodificada, ou ``None``.
    """
    rows = _read("SELECT * FROM writeups WHERE exercise_id = ?", (exercise_id,))
    if not rows:
        return None
    r = dict(rows[0])
    r["rubric"] = json.loads(r["rubric"] or "[]")
    return r


def save_writeup(exercise_id: str, content: str, rubric: list[int], self_score: int | None, done: bool) -> None:
    """Salva a resposta escrita; ``done_at`` guarda a primeira conclusao.

    :param exercise_id: id do exercicio.
    :param content: texto.
    :param rubric: indices dos itens da rubrica marcados.
    :param self_score: nota de autoavaliacao.
    :param done: se o aluno marcou como concluido.
    """
    prev = get_writeup(exercise_id)
    done_at = (prev or {}).get("done_at") or (now() if done else None)
    _write("""INSERT INTO writeups (exercise_id, content, rubric, self_score, done, updated_at, done_at)
              VALUES (?, ?, ?, ?, ?, ?, ?)
              ON CONFLICT(exercise_id) DO UPDATE SET content = excluded.content, rubric = excluded.rubric,
                self_score = excluded.self_score, done = excluded.done, updated_at = excluded.updated_at,
                done_at = excluded.done_at""",
           (exercise_id, content, json.dumps(rubric), self_score, int(done), now(), done_at if done else None))


def save_review(exercise_id: str, content_hash: str, model: str, review: dict) -> None:
    """Guarda um feedback de entrevistador (:mod:`studio.reviewers`) para uma resposta escrita.

    :param exercise_id: id do exercicio.
    :param content_hash: impressao digital da resposta avaliada.
    :param model: revisor e modelo usados.
    :param review: avaliacao.
    """
    _write("INSERT INTO writeup_reviews (exercise_id, content_hash, model, review, ts) VALUES (?, ?, ?, ?, ?)",
           (exercise_id, content_hash, model, json.dumps(review, ensure_ascii=False), now()))


def latest_review(exercise_id: str) -> dict | None:
    """Feedback mais recente de uma resposta escrita.

    :param exercise_id: id do exercicio.
    :returns: ``review`` (decodificado), ``content_hash``, ``model`` e ``ts``; ou ``None``.
    """
    rows = _read("SELECT * FROM writeup_reviews WHERE exercise_id = ? ORDER BY id DESC LIMIT 1", (exercise_id,))
    if not rows:
        return None
    r = dict(rows[0])
    r["review"] = json.loads(r["review"])
    return r


def review_history(limit: int = 20) -> list[dict]:
    """Feedbacks de entrevistador pedidos pelo app, do mais recente para o mais antigo.

    :param limit: maximo de linhas.
    :returns: ``exercise_id``, ``model``, ``ts``, ``verdict`` e ``score`` de cada feedback.
    """
    out = []
    for r in _read("SELECT exercise_id, model, ts, review FROM writeup_reviews ORDER BY id DESC LIMIT ?", (limit,)):
        review = json.loads(r["review"] or "{}")
        out.append({"exercise_id": r["exercise_id"], "model": r["model"], "ts": r["ts"],
                    "verdict": review.get("verdict"), "score": review.get("score")})
    return out


def review_count() -> int:
    """Quantos feedbacks de entrevistador ja foram pedidos pelo app.

    :returns: total.
    """
    return _read("SELECT COUNT(*) n FROM writeup_reviews")[0]["n"]


def attempts_since(exercise_ids: list[str], since: str) -> list[dict]:
    """Tentativas de alguns exercicios a partir de um instante (usado no debrief de simulados).

    :param exercise_ids: exercicios.
    :param since: instante ISO.
    :returns: ``exercise_id``, ``passed``, ``reason``, ``ts``, da mais antiga para a mais recente.
    """
    if not exercise_ids:
        return []
    marks = ",".join("?" * len(exercise_ids))
    return [dict(r) for r in _read(f"SELECT exercise_id, passed, reason, ts FROM attempts WHERE ts >= ? AND "
                                   f"exercise_id IN ({marks}) ORDER BY ts, id", (since, *exercise_ids))]


# ------------------------------------------------------------------ apoio de IA
def save_ai_request(req: dict) -> None:
    """Grava (ou atualiza) um pedido feito a IA.

    :param req: ``id``, ``task``, ``context_key``, ``provider``, ``model``, ``question``, ``response``, ``status``,
        ``error`` e ``ms``.
    """
    _write("""INSERT OR REPLACE INTO ai_requests (id, task, context_key, provider, model, question, response, status,
              error, ms, ts) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
           (req["id"], req["task"], req.get("context_key"), req.get("provider"), req.get("model"),
            req.get("question"), req.get("response"), req.get("status"), req.get("error"), req.get("ms"), now()))


def ai_history(context_key: str | None = None, limit: int = 20) -> list[dict]:
    """Pedidos a IA, do mais recente para o mais antigo.

    :param context_key: filtra por contexto (ex.: ``exercise_id:sql.dau``); ``None`` traz todos.
    :param limit: maximo de linhas.
    :returns: pedidos.
    """
    if context_key:
        rows = _read("SELECT * FROM ai_requests WHERE context_key = ? ORDER BY ts DESC LIMIT ?", (context_key, limit))
    else:
        rows = _read("SELECT * FROM ai_requests ORDER BY ts DESC LIMIT ?", (limit,))
    return [dict(r) for r in rows]


def ai_usage() -> dict[str, int]:
    """Quantos pedidos respondidos cada provedor ja atendeu.

    :returns: contagem por provedor.
    """
    return {r["provider"]: r["n"] for r in _read(
        "SELECT provider, COUNT(*) n FROM ai_requests WHERE status = 'done' GROUP BY provider")}


# ------------------------------------------------------------------ quiz
def _seen_event(event_id: str | None) -> bool:
    """Marca um envio do celular como processado (chamar dentro de ``_lock``, junto com a gravacao que protege).

    :param event_id: id gerado pelo celular antes do primeiro envio; ``None`` para envios do PC.
    :returns: ``True`` se o envio ja tinha sido processado (reenvio da fila offline).
    """
    if not event_id:
        return False
    if _read("SELECT 1 FROM client_events WHERE event_id = ?", (event_id,)):
        return True
    _write("INSERT INTO client_events (event_id, ts) VALUES (?, ?)", (event_id, now()))
    return False


def record_answer(qid: str, deck: str, correct: bool, event_id: str | None = None) -> bool:
    """Registra uma resposta do quiz.

    :param qid: id da pergunta.
    :param deck: deck da pergunta.
    :param correct: se acertou.
    :param event_id: id do envio do celular (reenvios sao ignorados).
    :returns: ``False`` se era um reenvio ja registrado.
    """
    with _lock:
        if _seen_event(event_id):
            return False
        _write("INSERT INTO quiz_answers (qid, deck, correct, ts) VALUES (?, ?, ?, ?)", (qid, deck, int(correct), now()))
    return True


def quiz_answers_on(day: str) -> dict[str, int]:
    """Quantas perguntas de cada deck foram respondidas no dia.

    :param day: data ISO.
    :returns: contagem por deck.
    """
    return {r["deck"]: r["n"] for r in _read(
        "SELECT deck, COUNT(*) n FROM quiz_answers WHERE substr(ts, 1, 10) = ? GROUP BY deck", (day,))}


def quiz_stats() -> dict:
    """Estatisticas do quiz.

    :returns: ``decks`` (respondidas, corretas, distintas), ``last`` (ultima resposta por pergunta) e
        ``today`` (respostas hoje).
    """
    decks = {r["deck"]: {"answered": r["n"], "correct": r["c"], "distinct": r["d"]} for r in _read(
        "SELECT deck, COUNT(*) n, SUM(correct) c, COUNT(DISTINCT qid) d FROM quiz_answers GROUP BY deck")}
    last = {r["qid"]: bool(r["correct"]) for r in _read(
        "SELECT qid, correct FROM quiz_answers WHERE id IN (SELECT MAX(id) FROM quiz_answers GROUP BY qid)")}
    today_n = _read("SELECT COUNT(*) n FROM quiz_answers WHERE substr(ts, 1, 10) = ?", (today(),))[0]["n"]
    return {"decks": decks, "last": last, "today": today_n}


# ------------------------------------------------------------------ datacamp, plano, settings, simulados
def datacamp_status() -> dict[str, str]:
    """Estado dos cursos do DataCamp.

    :returns: estado por id de curso.
    """
    return {r["course_id"]: r["status"] for r in _read("SELECT course_id, status FROM datacamp")}


def set_datacamp(course_id: str, status: str) -> None:
    """Altera o estado de um curso do DataCamp.

    :param course_id: id do curso.
    :param status: ``todo``, ``doing``, ``done`` ou ``skip``.
    """
    _write("INSERT INTO datacamp VALUES (?, ?, ?) ON CONFLICT(course_id) DO UPDATE SET status = excluded.status, "
           "updated_at = excluded.updated_at", (course_id, status, now()))


def get_plan(day: str) -> list[dict] | None:
    """Plano congelado de um dia.

    :param day: data ISO.
    :returns: itens do plano, ou ``None`` se ainda nao foi gerado.
    """
    rows = _read("SELECT items FROM plans WHERE day = ?", (day,))
    return json.loads(rows[0]["items"]) if rows else None


def save_plan(day: str, items: list[dict]) -> None:
    """Congela o plano de um dia.

    :param day: data ISO.
    :param items: itens do plano.
    """
    _write("INSERT OR REPLACE INTO plans VALUES (?, ?)", (day, json.dumps(items)))


def reset_plan(day: str) -> None:
    """Descarta o plano congelado do dia; o proximo acesso gera outro.

    :param day: data ISO.
    """
    _write("DELETE FROM plans WHERE day = ?", (day,))


def plan_checks(day: str) -> set[str]:
    """Itens marcados a mao num dia.

    :param day: data ISO.
    :returns: chaves dos itens.
    """
    return {r["item_key"] for r in _read("SELECT item_key FROM plan_checks WHERE day = ?", (day,))}


def toggle_check(day: str, key: str, value: bool) -> None:
    """Marca ou desmarca um item do plano.

    :param day: data ISO.
    :param key: chave do item.
    :param value: ``True`` marca, ``False`` desmarca.
    """
    if value:
        _write("INSERT OR IGNORE INTO plan_checks VALUES (?, ?, ?)", (day, key, now()))
    else:
        _write("DELETE FROM plan_checks WHERE day = ? AND item_key = ?", (day, key))


def get_setting(key: str, default: str | None = None) -> str | None:
    """Valor de uma configuracao.

    :param key: nome.
    :param default: valor quando nao existe.
    :returns: valor.
    """
    rows = _read("SELECT value FROM settings WHERE key = ?", (key,))
    return rows[0]["value"] if rows else default


def set_setting(key: str, value: str) -> None:
    """Grava uma configuracao.

    :param key: nome.
    :param value: valor.
    """
    _write("INSERT OR REPLACE INTO settings VALUES (?, ?)", (key, value))


def start_mock(mock_id: str) -> int:
    """Inicia a execucao de um simulado.

    :param mock_id: id do simulado.
    :returns: id da execucao.
    """
    return _write("INSERT INTO mock_runs (mock_id, started_at) VALUES (?, ?)", (mock_id, now()))


def finish_mock(run_id: int, result: dict) -> None:
    """Encerra a execucao de um simulado com o placar.

    :param run_id: id da execucao.
    :param result: placar e tempos.
    """
    _write("UPDATE mock_runs SET finished_at = ?, result = ? WHERE id = ?", (now(), json.dumps(result), run_id))


def mock_run(run_id: int) -> dict | None:
    """Execucao de simulado pelo id.

    :param run_id: id da execucao.
    :returns: execucao com ``result`` decodificado, ou ``None``.
    """
    rows = _read("SELECT * FROM mock_runs WHERE id = ?", (run_id,))
    if not rows:
        return None
    r = dict(rows[0])
    r["result"] = json.loads(r["result"]) if r["result"] else None
    return r


def mock_runs() -> list[dict]:
    """Ultimas 50 execucoes de simulado, da mais recente para a mais antiga.

    :returns: execucoes com ``result`` decodificado.
    """
    out = []
    for r in _read("SELECT * FROM mock_runs ORDER BY id DESC LIMIT 50"):
        d = dict(r)
        d["result"] = json.loads(d["result"]) if d["result"] else None
        out.append(d)
    return out


def passed_since(exercise_ids: list[str], since: str) -> dict[str, bool]:
    """Quais exercicios foram cumpridos desde um instante (aprovados ou, se texto, com resposta substancial).

    :param exercise_ids: exercicios do simulado.
    :param since: instante ISO de inicio.
    :returns: cumprido por exercicio.
    """
    out = {e: False for e in exercise_ids}
    for r in _read(f"SELECT DISTINCT exercise_id FROM attempts WHERE passed = 1 AND ts >= ? AND exercise_id IN "
                   f"({','.join('?' * len(exercise_ids))})", (since, *exercise_ids)):
        out[r["exercise_id"]] = True
    for r in _read(f"SELECT exercise_id FROM writeups WHERE updated_at >= ? AND length(content) > 200 AND "
                   f"exercise_id IN ({','.join('?' * len(exercise_ids))})", (since, *exercise_ids)):
        out[r["exercise_id"]] = True
    return out


# ------------------------------------------------------------------ cartoes de revisao (versao mobile)
#: Dias ate a proxima revisao por caixa de Leitner (acertou: sobe uma caixa; errou: volta para a 1).
CARD_INTERVALS = (1, 2, 4, 8, 16, 32)


def card_states() -> dict[str, dict]:
    """Estado de cada cartao ja revisado.

    :returns: por id de cartao: ``box``, ``due`` (data ISO), ``reviews``, ``lapses`` e ``last_ts``.
    """
    return {r["card_id"]: dict(r) for r in _read("SELECT * FROM card_reviews")}


def review_card(card_id: str, knew: bool, event_id: str | None = None) -> dict:
    """Registra uma revisao no sistema de Leitner e agenda a proxima.

    Lembrou: sobe uma caixa e volta daqui a :data:`CARD_INTERVALS` dias. Esqueceu: volta para a caixa 1, vencido hoje.

    :param card_id: id do cartao.
    :param knew: ``True`` se o aluno lembrou.
    :param event_id: id do envio do celular (um reenvio devolve o estado atual sem revisar de novo).
    :returns: o novo estado (``box``, ``due``, ``reviews``, ``lapses``).
    """
    with _lock:
        if _seen_event(event_id):
            return {**(card_states().get(card_id) or {}), "duplicate": True}
        prev = card_states().get(card_id) or {"box": 0, "reviews": 0, "lapses": 0}
        box = min(prev["box"] + 1, len(CARD_INTERVALS)) if knew else 1
        due = (date.today() + timedelta(days=CARD_INTERVALS[box - 1] if knew else 0)).isoformat()
        state = {"card_id": card_id, "box": box, "due": due, "reviews": prev["reviews"] + 1,
                 "lapses": prev["lapses"] + (0 if knew else 1), "last_ts": now()}
        _write("INSERT OR REPLACE INTO card_reviews (card_id, box, due, reviews, lapses, last_ts) VALUES (?, ?, ?, ?, ?, ?)",
               (card_id, box, due, state["reviews"], state["lapses"], state["last_ts"]))
        _write("INSERT INTO card_log (card_id, knew, ts) VALUES (?, ?, ?)", (card_id, int(knew), state["last_ts"]))
    return state


# ------------------------------------------------------------------ atividade
def activity(extra_days: list[str] | None = None) -> dict[str, int]:
    """Atividade por dia: tentativas, respostas do quiz, textos, itens marcados, cartoes revisados e guias lidos.

    :param extra_days: dias com atividade externa (Spark Lab), contados uma vez cada.
    :returns: contagem por dia ISO.
    """
    counts: dict[str, int] = {}
    for sql in ("SELECT substr(ts, 1, 10) d, COUNT(*) n FROM attempts GROUP BY 1",
                "SELECT substr(ts, 1, 10) d, COUNT(*) n FROM quiz_answers GROUP BY 1",
                "SELECT substr(updated_at, 1, 10) d, COUNT(*) n FROM writeups GROUP BY 1",
                "SELECT day d, COUNT(*) n FROM plan_checks GROUP BY 1",
                "SELECT substr(ts, 1, 10) d, COUNT(*) n FROM card_log GROUP BY 1",
                "SELECT substr(first_ts, 1, 10) d, COUNT(*) n FROM guide_reads GROUP BY 1"):
        for r in _read(sql):
            counts[r["d"]] = counts.get(r["d"], 0) + r["n"]
    for d in extra_days or []:
        counts[d] = counts.get(d, 0) + 1
    return counts


def streak(days: set[str]) -> int:
    """Dias seguidos de atividade ate hoje (ou ate ontem, se hoje ainda nao teve).

    :param days: dias ISO com atividade.
    :returns: tamanho da sequencia.
    """
    d, n = date.today(), 0
    if d.isoformat() not in days:
        d -= timedelta(days=1)
    while d.isoformat() in days:
        n += 1
        d -= timedelta(days=1)
    return n


# ------------------------------------------------------------------ estudo
def mark_guide_read(guide_id: str) -> None:
    """Marca um guia como lido (conta leituras repetidas).

    :param guide_id: id do guia.
    """
    t = now()
    _write("""INSERT INTO guide_reads (guide_id, first_ts, last_ts, times) VALUES (?, ?, ?, 1)
              ON CONFLICT(guide_id) DO UPDATE SET last_ts = excluded.last_ts, times = times + 1""", (guide_id, t, t))


def guide_reads() -> dict[str, dict]:
    """Leituras de guias.

    :returns: por guia: ``first_ts``, ``last_ts`` e ``times``.
    """
    return {r["guide_id"]: dict(r) for r in _read("SELECT * FROM guide_reads")}


def recent_failures(days: int = 3) -> list[str]:
    """Exercicios com tentativa reprovada nos ultimos dias e ainda sem aprovacao.

    :param days: janela em dias.
    :returns: ids, do mais recente ao mais antigo.
    """
    since = (date.today() - timedelta(days=days)).isoformat()
    rows = _read("""SELECT exercise_id, MAX(ts) last FROM attempts WHERE ts >= ? GROUP BY exercise_id
                    HAVING MAX(passed) = 0 ORDER BY last DESC""", (since,))
    return [r["exercise_id"] for r in rows]


def recent_wrong_decks(days: int = 3) -> list[str]:
    """Decks do quiz com erros nos ultimos dias.

    :param days: janela em dias.
    :returns: decks, do mais errado ao menos.
    """
    since = (date.today() - timedelta(days=days)).isoformat()
    rows = _read("""SELECT deck, COUNT(*) n FROM quiz_answers WHERE correct = 0 AND ts >= ?
                    GROUP BY deck ORDER BY n DESC""", (since,))
    return [r["deck"] for r in rows]
