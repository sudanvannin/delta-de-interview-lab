"""Estado do Codex CLI desta maquina: instalacao, login, plano, limites de uso e modelos disponiveis.

A aba Codex do app mostra se da para pedir feedback de entrevistador (:mod:`studio.reviewers`) e quanto da cota ainda
resta, sem gastar cota. Tudo vem de arquivos locais que o proprio Codex mantem em ``CODEX_HOME`` (``~/.codex``):

- ``models_cache.json``: modelos e esforcos de raciocinio disponiveis para a conta;
- ``sessions/**/rollout-*.jsonl``: cada execucao registra eventos ``token_count`` com o retrato dos limites de uso
  (janela de 5 horas e semanal, com horario de reinicio) e o plano da conta; vale o mais recente;
- ``version.json``: ultima versao publicada do CLI;
- os comandos ``codex --version`` e ``codex login status``.

Credenciais (``auth.json``) nunca sao lidas.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

#: Arquivos de sessao examinados (os mais recentes) atras do ultimo retrato de limites.
MAX_SESSION_FILES = 40
CACHE_SECONDS = 30
_cache: dict = {}


def codex_home() -> Path:
    """Pasta de dados do Codex (``CODEX_HOME`` ou ``~/.codex``).

    :returns: caminho da pasta.
    """
    return Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")


def _read_json(path: Path) -> dict | None:
    """JSON de um arquivo, ou ``None`` se nao existir ou estiver invalido."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _run(cmd: list[str]) -> str | None:
    """Saida de um comando curto do Codex, ou ``None`` se falhar."""
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=15)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return (proc.stdout or proc.stderr or "").strip() or None


def cli_info(executable: str | None) -> dict:
    """Instalacao e login do CLI.

    :param executable: caminho do ``codex`` (``None`` se nao instalado).
    :returns: ``installed``, ``path``, ``version`` e ``login`` (texto do ``codex login status``).
    """
    if not executable:
        return {"installed": False, "path": None, "version": None, "login": None, "logged_in": False}
    version = _run([executable, "--version"])
    login = _run([executable, "login", "status"])
    return {"installed": True, "path": executable, "version": (version or "").replace("codex-cli", "").strip() or None,
            "login": login, "logged_in": bool(login) and "not logged in" not in login.lower()}


def models(home: Path) -> list[dict]:
    """Modelos visiveis para a conta, na ordem do Codex.

    :param home: pasta do Codex.
    :returns: por modelo: ``slug``, ``name``, ``description``, ``efforts`` e ``default_effort``.
    """
    data = _read_json(home / "models_cache.json") or {}
    out = []
    for m in data.get("models") or []:
        if not isinstance(m, dict) or m.get("visibility") != "list":
            continue
        out.append({"slug": m.get("slug"), "name": m.get("display_name") or m.get("slug"),
                    "description": m.get("description"),
                    "efforts": [e.get("effort") for e in m.get("supported_reasoning_levels") or [] if e.get("effort")],
                    "default_effort": m.get("default_reasoning_level")})
    return out


def _window(raw: dict | None, now: float) -> dict | None:
    """Uma janela de limite (5 h ou semanal) pronta para a tela.

    :param raw: ``{used_percent, window_minutes, resets_at}`` do Codex.
    :param now: agora (epoch).
    :returns: ``used_percent``, ``window_minutes``, ``resets_at`` (ISO local) e ``reset_passed``; ou ``None``.
    """
    if not isinstance(raw, dict) or raw.get("used_percent") is None:
        return None
    resets = raw.get("resets_at")
    return {"used_percent": float(raw["used_percent"]), "window_minutes": raw.get("window_minutes"),
            "resets_at": datetime.fromtimestamp(resets).isoformat(timespec="minutes") if resets else None,
            "reset_passed": bool(resets) and resets <= now}


def _session_files(home: Path) -> list[Path]:
    """Arquivos de sessao do Codex, do mais recente para o mais antigo."""
    files = []
    for folder in ("sessions", "archived_sessions"):
        root = home / folder
        if root.exists():
            files += root.rglob("rollout-*.jsonl")
    return sorted(files, key=lambda p: p.stat().st_mtime, reverse=True)[:MAX_SESSION_FILES]


def latest_rate_limits(home: Path, now: float | None = None) -> dict | None:
    """Ultimo retrato dos limites de uso registrado pelo Codex.

    :param home: pasta do Codex.
    :param now: agora (epoch), para saber se a janela ja reiniciou.
    :returns: ``captured_at``, ``plan_type``, ``primary`` (5 h), ``secondary`` (semana), ``credits`` e
        ``limit_reached``; ou ``None`` se nenhuma sessao registrou limites.
    """
    now = time.time() if now is None else now
    for path in _session_files(home):
        last = None
        try:
            with path.open(encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    if '"rate_limits"' not in line:
                        continue
                    try:
                        event = json.loads(line)
                    except ValueError:
                        continue
                    payload = event.get("payload") or {}
                    if isinstance(payload.get("rate_limits"), dict):
                        last = (event.get("timestamp"), payload["rate_limits"])
        except OSError:
            continue
        if last:
            ts, rl = last
            credits = rl.get("credits") or {}
            return {"captured_at": ts, "plan_type": rl.get("plan_type"),
                    "primary": _window(rl.get("primary"), now), "secondary": _window(rl.get("secondary"), now),
                    "credits": {"has_credits": bool(credits.get("has_credits")), "balance": credits.get("balance"),
                                "unlimited": bool(credits.get("unlimited"))},
                    "limit_reached": rl.get("rate_limit_reached_type")}
    return None


def availability(limits: dict | None) -> dict:
    """Resumo: da para usar o Codex agora?

    :param limits: retrato de :func:`latest_rate_limits`.
    :returns: ``level`` (``ok``, ``low``, ``out`` ou ``unknown``) e ``message``.
    """
    if not limits:
        return {"level": "unknown", "message": "Nenhum uso registrado ainda; rode o Codex uma vez para ver os limites."}
    windows = [w for w in (limits.get("primary"), limits.get("secondary")) if w]
    live = [w for w in windows if not w["reset_passed"]]
    worst = max((w["used_percent"] for w in live), default=0.0)
    if limits.get("limit_reached") or worst >= 100:
        return {"level": "out", "message": "Limite atingido; espere o reinicio da janela."}
    if worst >= 80:
        return {"level": "low", "message": f"Cota baixa: {worst:.0f}% usados na janela mais apertada."}
    return {"level": "ok", "message": "Cota disponivel." if live else "As janelas ja reiniciaram desde o ultimo uso."}


def status(executable: str | None = None, home: Path | None = None, use_cache: bool = True) -> dict:
    """Tudo o que a aba Codex mostra (com cache curto: ``codex login status`` leva ~1 s).

    :param executable: caminho do ``codex``; por padrao, o do ``PATH``.
    :param home: pasta do Codex; por padrao, :func:`codex_home`.
    :param use_cache: reaproveita o resultado dos ultimos :data:`CACHE_SECONDS` segundos.
    :returns: ``cli``, ``latest_version``, ``update_available``, ``models``, ``limits`` e ``availability``.
    """
    home = home or codex_home()
    key = (executable, str(home))
    if use_cache and _cache.get("key") == key and time.time() - _cache.get("at", 0) < CACHE_SECONDS:
        return _cache["value"]
    cli = cli_info(executable if executable is not None else shutil.which("codex"))
    latest = (_read_json(home / "version.json") or {}).get("latest_version")
    limits = latest_rate_limits(home)
    value = {"cli": cli, "home": str(home), "latest_version": latest,
             "update_available": bool(latest and cli["version"] and latest != cli["version"]),
             "models": models(home), "limits": limits, "availability": availability(limits),
             "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    _cache.update(key=key, at=time.time(), value=value)
    return value
