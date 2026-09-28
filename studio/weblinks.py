"""Validacao na web dos links da biblioteca.

Cada item da biblioteca so entra com URL que responde HTTP 200 (depois de redirecionamentos). Como paginas mudam de
dono ou de conteudo, o validador tambem le o ``<title>`` da pagina e avisa quando ele nao tem nenhuma palavra em comum
com o titulo, o autor ou a URL do item: e o sinal de um link que passou a apontar para outra coisa.

Uso: ``python -m studio.validate_content --links [ids ou prefixos]``.
"""
from __future__ import annotations

import html
import re
import unicodedata
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
              "Chrome/128.0 Safari/537.36")
TITLE = re.compile(r"<title[^>]*>(.*?)</title>", re.I | re.S)
WORD = re.compile(r"[a-z0-9]{4,}")
STOPWORDS = {"with", "from", "that", "this", "your", "what", "into", "home", "page", "docs", "documentation", "guide",
             "blog", "https", "html", "index", "www", "com", "org"}


@dataclass
class LinkResult:
    """Resultado da checagem de um link.

    :ivar item_id: id do item da biblioteca.
    :ivar url: URL testada.
    :ivar status: codigo HTTP final (``None`` se nem conectou).
    :ivar final_url: URL depois dos redirecionamentos.
    :ivar page_title: titulo da pagina (vazio se nao houver).
    :ivar error: motivo da falha, se houver.
    :ivar title_matches: o titulo da pagina tem palavra em comum com o item.
    """

    item_id: str
    url: str
    status: int | None
    final_url: str
    page_title: str
    error: str | None
    title_matches: bool

    @property
    def ok(self) -> bool:
        """Se o link passou (HTTP 200)."""
        return self.status == 200 and not self.error


def _words(text: str) -> set[str]:
    """Palavras significativas (4+ letras, sem acento, sem as genericas)."""
    plain = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower()
    return set(WORD.findall(plain)) - STOPWORDS


def page_title(body: str) -> str:
    """Titulo de uma pagina HTML.

    :param body: HTML (ou o comeco dele).
    :returns: texto do ``<title>`` sem entidades e espacos extras; vazio se nao houver.
    """
    m = TITLE.search(body or "")
    return " ".join(html.unescape(m.group(1)).split()) if m else ""


def title_matches(item: dict, title: str, final_url: str = "") -> bool:
    """Se a pagina parece ser a do item.

    :param item: item da biblioteca (``title``, ``author``, ``url``).
    :param title: titulo da pagina.
    :param final_url: URL final, que tambem conta (PDFs nao tem titulo).
    :returns: ``True`` quando ha ao menos uma palavra em comum, ou quando a pagina nao tem titulo.
    """
    if not title:
        return True
    expected = _words(item.get("title", "")) | _words(item.get("author", "")) | _words(item.get("url", ""))
    return bool(expected & (_words(title) | _words(final_url)))


def check(item: dict, timeout: float = 25) -> LinkResult:
    """Abre o link do item e le o titulo.

    :param item: item da biblioteca.
    :param timeout: segundos ate desistir.
    :returns: resultado da checagem.
    """
    url = item.get("url", "")
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,*/*;q=0.8",
                                               "Accept-Language": "en-US,en;q=0.9"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status, final = resp.status, resp.geturl()
            ctype = resp.headers.get("Content-Type", "")
            body = resp.read(300_000).decode("utf-8", "replace") if "html" in ctype else ""
    except urllib.error.HTTPError as e:
        return LinkResult(item["id"], url, e.code, url, "", f"HTTP {e.code}", False)
    except Exception as e:  # noqa: BLE001  (DNS, TLS, timeout: tudo vira falha legivel)
        return LinkResult(item["id"], url, None, url, "", f"{type(e).__name__}: {e}"[:200], False)
    title = page_title(body)
    return LinkResult(item["id"], url, status, final, title, None if status == 200 else f"HTTP {status}",
                      title_matches(item, title, final))


def check_all(items: list[dict], workers: int = 8) -> list[LinkResult]:
    """Checa varios links em paralelo.

    :param items: itens da biblioteca.
    :param workers: conexoes simultaneas.
    :returns: resultados na ordem dos itens.
    """
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(check, items))
