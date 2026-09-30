"""Versao mobile: acesso pelo celular na rede local, com o que nao exige codar.

O servidor do PC continua em ``127.0.0.1:8000`` (so a propria maquina). Quando o aluno liga o acesso pelo celular,
um segundo servidor HTTP (:class:`LanServer`) sobe na porta :data:`LAN_PORT` em todas as interfaces, servindo o mesmo
app. Tudo o que chega por essa porta passa por :func:`lan_policy`:

- exige o token de pareamento (cabecalho ``X-Delta-Token``), gerado no PC e levado ao celular pelo QR code;
- bloqueia, mesmo com token, o que executa codigo ou mexe na configuracao (:data:`BLOCKED_ON_LAN`): no celular nao
  se coda, e a rede local nao deve conseguir rodar Python/SQL/Spark no PC.

Os cartoes de revisao (:func:`build_cards`) saem do conteudo que ja existe: pontos-chave e pegadinhas dos guias,
o que o entrevistador procura em cada exercicio de design e comportamental, e os equivalentes open source e as
perguntas de entrevista do roteiro AWS. O agendamento e Leitner (:func:`studio.store.review_card`).
"""
from __future__ import annotations

import hmac
import re
import secrets
import socket
import threading
import time
from datetime import date

from studio import store

LAN_PORT = 8765

#: (metodo, regex do caminho) proibidos pela porta do celular, mesmo com token.
BLOCKED_ON_LAN: list[tuple[str, re.Pattern]] = [(m, re.compile(p)) for m, p in (
    ("POST", r"^/api/run$"),
    ("POST", r"^/api/check$"),
    ("POST", r"^/api/reload$"),
    ("POST", r"^/api/import$"),
    ("POST", r"^/api/spark/start$"),
    ("PUT", r"^/api/settings$"),
    ("PUT", r"^/api/ai/settings$"),
    ("PUT", r"^/api/codex/settings$"),
    ("PUT", r"^/api/exercise/.+/draft$"),
    ("DELETE", r"^/api/exercise/.+/draft$"),
    ("*", r"^/api/mobile/(status|enable|rotate)$"),
)]
#: Caminhos que a porta do celular serve sem token (a pagina e os arquivos estaticos, sem dados do aluno).
PUBLIC_ON_LAN = re.compile(r"^/(m/?|static/.*|favicon\.ico)$")


# ------------------------------------------------------------------ token e politica de acesso
def token() -> str:
    """Token de pareamento atual (criado na primeira vez).

    :returns: token aleatorio, seguro para URL.
    """
    value = store.get_setting("mobile_token")
    if not value:
        value = rotate_token()
    return value


def rotate_token() -> str:
    """Gera um token novo; celulares pareados antes precisam ler o QR code de novo.

    :returns: o token novo.
    """
    value = secrets.token_urlsafe(24)
    store.set_setting("mobile_token", value)
    return value


def is_lan(scope: dict) -> bool:
    """Se a requisicao chegou pela porta do celular.

    :param scope: escopo ASGI da requisicao.
    :returns: ``True`` para a porta :data:`LAN_PORT`.
    """
    server = scope.get("server") or (None, None)
    return server[1] == LAN_PORT


def lan_policy(method: str, path: str, sent_token: str | None) -> tuple[int, str] | None:
    """Decide se uma requisicao da porta do celular pode seguir.

    :param method: metodo HTTP.
    :param path: caminho da URL.
    :param sent_token: valor do cabecalho ``X-Delta-Token``.
    :returns: ``None`` se pode; senao ``(status HTTP, motivo)``.
    """
    if PUBLIC_ON_LAN.match(path):
        return None
    if not sent_token or not hmac.compare_digest(sent_token, token()):
        return 401, "celular nao pareado: leia o QR code na tela Celular do delta no PC"
    for m, pattern in BLOCKED_ON_LAN:
        if (m == "*" or m == method) and pattern.match(path):
            return 403, "no celular isso nao e permitido (execucao de codigo e configuracao ficam no PC)"
    return None


def lan_addresses() -> list[str]:
    """Enderecos IPv4 privados deste PC (onde o celular acha o delta na mesma rede).

    Inclui o endereco do Tailscale (faixa 100.64.0.0/10), que permite usar o celular fora de casa.

    :returns: IPs em ordem de preferencia (a interface da rota padrao primeiro, Tailscale por ultimo).
    """
    found: list[str] = []
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))  # nao envia nada: so descobre a interface de saida
            found.append(s.getsockname()[0])
    except OSError:
        pass
    try:
        found += socket.gethostbyname_ex(socket.gethostname())[2]
    except OSError:
        pass
    private = re.compile(r"^(10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)")
    tailscale = re.compile(r"^100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.")
    unique = list(dict.fromkeys(found))
    return [ip for ip in unique if private.match(ip)] + [ip for ip in unique if tailscale.match(ip)]


# ------------------------------------------------------------------ servidor da rede local
class LanServer:
    """Segundo servidor HTTP, na porta :data:`LAN_PORT` de todas as interfaces, servindo o mesmo app.

    Roda numa thread com ``lifespan="off"`` (o app ja foi iniciado pelo servidor principal).

    :param app: o app ASGI do delta.
    """

    def __init__(self, app) -> None:
        self.app = app
        self.server = None
        self.thread: threading.Thread | None = None
        self.error: str | None = None
        self._lock = threading.Lock()  # ligar e desligar ao mesmo tempo (dois cliques) nao pode perder a thread

    @property
    def running(self) -> bool:
        """Se o servidor da rede local esta no ar."""
        return bool(self.thread and self.thread.is_alive() and self.server and self.server.started)

    def start(self, timeout: float = 5) -> bool:
        """Sobe o servidor (se ainda nao estiver no ar) e espera ele aceitar conexoes.

        :param timeout: segundos de espera.
        :returns: ``True`` se esta no ar; senao o motivo fica em :attr:`error`.
        """
        import uvicorn

        with self._lock:
            if self.running:
                return True
            if self.thread and self.thread.is_alive():
                self.error = "o acesso anterior ainda esta sendo desligado; tente de novo em alguns segundos"
                return False
            self.error = None
            config = uvicorn.Config(self.app, host="0.0.0.0", port=LAN_PORT, lifespan="off", log_level="warning",
                                    access_log=False, timeout_graceful_shutdown=2)
            self.server = uvicorn.Server(config)
            self.thread = threading.Thread(target=self.server.run, daemon=True, name="delta-lan")
            self.thread.start()
            deadline = time.time() + timeout
            while time.time() < deadline:
                if self.server.started:
                    return True
                if not self.thread.is_alive():
                    break
                time.sleep(0.05)
            self.error = f"nao consegui abrir a porta {LAN_PORT} (outro programa usando?)"
            self._stop()
            return False

    def stop(self) -> None:
        """Derruba o servidor da rede local."""
        with self._lock:
            self._stop()

    def _stop(self) -> None:
        if self.server:
            self.server.should_exit = True
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=5)
        if self.thread and self.thread.is_alive():
            return  # ainda desligando: guarda a referencia para start() nao abrir outro por cima
        self.server, self.thread = None, None


# ------------------------------------------------------------------ cartoes de revisao
def _items(values: list) -> str:
    """Lista em HTML simples."""
    import html

    return "<ul>" + "".join(f"<li>{html.escape(str(v))}</li>" for v in values) + "</ul>"


def build_cards(cat) -> list[dict]:
    """Baralho de revisao montado a partir do conteudo.

    :param cat: catalogo.
    :returns: cartoes com ``id``, ``deck``, ``front``, ``back_html`` e ``source`` (link interno da versao mobile).
    """
    cards: list[dict] = []
    for g in sorted(cat.guides.values(), key=lambda g: (g["track"], g["order"])):
        if g.get("takeaways"):
            cards.append({"id": f"take:{g['id']}", "deck": g["track"], "kind": "Pontos-chave",
                          "front": f"Quais são os pontos-chave de “{g['title']}”?",
                          "back_html": _items(g["takeaways"]), "source": f"#/guide/{g['id']}"})
        if g.get("pitfalls"):
            cards.append({"id": f"pit:{g['id']}", "deck": g["track"], "kind": "Pegadinhas",
                          "front": f"Quais são as pegadinhas de “{g['title']}”?",
                          "back_html": _items(g["pitfalls"]), "source": f"#/guide/{g['id']}"})
    for ex in cat.exercises.values():
        if ex["engine"] != "text" or not ex.get("rubric"):
            continue
        question = cat.tr(ex, "title", "pt")
        cards.append({"id": f"rubric:{ex['id']}", "deck": ex["track"], "kind": "O que o entrevistador procura",
                      "front": question, "back_html": _items(cat.tr(ex, "rubric", "pt")),
                      "source": f"#/text/{ex['id']}"})
    roadmap = getattr(cat, "aws", None) or {}
    for a in roadmap.get("analogs") or []:
        slug = re.sub(r"[^a-z0-9]+", "-", a["aws"].lower()).strip("-")
        cards.append({"id": f"aws:{slug}", "deck": "aws", "kind": "AWS ↔ open source",
                      "front": f"{a['aws']}: qual é o equivalente open source e para que serve?",
                      "back_html": f"<p><b>≈ {a['oss']}</b></p><p>{a['note']}</p>", "source": "#/aws"})
    for m in roadmap.get("modules") or []:
        if m.get("interview"):
            cards.append({"id": f"aws-q:{m['id']}", "deck": "aws", "kind": "Pergunta de entrevista (AWS)",
                          "front": m["interview"], "back_html": f"<p>{m['summary']}</p>" + _items(m.get("services") or []),
                          "source": "#/aws"})
    return cards


def due_cards(cat, limit: int = 20, deck: str | None = None) -> dict:
    """Cartoes para revisar agora: os vencidos primeiro, depois novos.

    :param cat: catalogo.
    :param limit: maximo de cartoes.
    :param deck: filtra por trilha/deck.
    :returns: ``cards`` (com ``state``), ``due`` (vencidos), ``new`` (nunca vistos), ``total`` e ``decks``.
    """
    today = date.today().isoformat()
    states = store.card_states()
    cards = [c for c in build_cards(cat) if not deck or c["deck"] == deck]
    due = sorted((c for c in cards if c["id"] in states and states[c["id"]]["due"] <= today),
                 key=lambda c: (states[c["id"]]["due"], states[c["id"]]["box"]))
    new = [c for c in cards if c["id"] not in states]
    picked = (due + new)[:limit]
    decks: dict[str, int] = {}
    for c in build_cards(cat):
        decks[c["deck"]] = decks.get(c["deck"], 0) + 1
    return {"cards": [{**c, "state": states.get(c["id"])} for c in picked], "due": len(due), "new": len(new),
            "total": len(cards), "decks": decks}
