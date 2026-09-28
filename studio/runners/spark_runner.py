"""Gerencia o processo worker do Spark: sobe em segundo plano, reinicia se cair ou travar."""
from __future__ import annotations

import os
import secrets
import subprocess
import sys
import threading
import time
from multiprocessing.connection import Listener

from studio.paths import LOGS, ROOT

LOG_FILE = LOGS / "spark_worker.log"


class SparkManager:
    """Mantem um processo worker Spark (:mod:`studio.runners.spark_worker`) e conversa com ele.

    Estados: ``off``, ``starting``, ``ready``, ``busy`` e ``error``. A subida roda em segundo plano; um job que
    passa do tempo mata a arvore de processos (Python + JVM) e religa o worker.
    """

    def __init__(self) -> None:
        self.state = "off"  # off | starting | ready | busy | error
        self.error: str | None = None
        self.version: str | None = None
        self.ui: str | None = None
        self.started_at: float | None = None
        self.ready_in: float | None = None
        self.proc: subprocess.Popen | None = None
        self.conn = None
        self._lock = threading.Lock()
        self._boot_lock = threading.Lock()

    def status(self) -> dict:
        """Estado do worker para a interface.

        :returns: ``state``, ``error``, ``version``, ``ui``, ``ready_in`` e ``elapsed``.
        """
        return {"state": self.state, "error": self.error, "version": self.version, "ui": self.ui,
                "ready_in": self.ready_in,
                "elapsed": round(time.time() - self.started_at, 1) if self.started_at else None}

    def start(self) -> None:
        """Liga o worker em segundo plano (nada acontece se ja esta ligado ou ligando)."""
        with self._boot_lock:
            if self.state in ("starting", "ready", "busy"):
                return
            self.state, self.error, self.started_at, self.ready_in = "starting", None, time.time(), None
        threading.Thread(target=self._boot, daemon=True, name="spark-boot").start()

    def _fail(self, msg: str) -> None:
        """Mata o worker e registra o erro.

        :param msg: mensagem para a interface.
        """
        self._kill()
        self.state, self.error = "error", msg

    def _boot(self) -> None:
        """Sobe o processo worker e espera o evento ``ready`` (ou ``error``) pela conexao autenticada."""
        key = secrets.token_bytes(16)
        listener = Listener(("127.0.0.1", 0), authkey=key)
        env = os.environ.copy()
        env.update(ONSITE_SPARK_PORT=str(listener.address[1]), ONSITE_SPARK_KEY=key.hex(),
                   PYTHONPATH=os.pathsep.join(filter(None, [str(ROOT), env.get("PYTHONPATH")])))
        LOGS.mkdir(parents=True, exist_ok=True)
        log = open(LOG_FILE, "w", encoding="utf-8")
        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        self.proc = proc = subprocess.Popen([sys.executable, "-m", "studio.runners.spark_worker"], cwd=ROOT,
                                            env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=flags)
        connected = threading.Event()

        def watchdog():
            proc.wait()
            if not connected.is_set():
                listener.close()

        threading.Thread(target=watchdog, daemon=True).start()
        try:
            conn = listener.accept()
        except OSError:
            self._fail(f"O worker do Spark terminou ao iniciar. Veja o log: {LOG_FILE}")
            return
        connected.set()
        listener.close()
        while True:
            try:
                if not conn.poll(1.0):
                    if proc.poll() is not None:
                        self._fail(f"O worker do Spark terminou ao iniciar. Veja o log: {LOG_FILE}")
                        return
                    continue
                msg = conn.recv()
            except (EOFError, OSError):
                self._fail(f"O worker do Spark caiu ao iniciar. Veja o log: {LOG_FILE}")
                return
            if msg.get("event") == "ready":
                self.conn, self.version, self.ui = conn, msg.get("version"), msg.get("ui")
                self.ready_in = round(time.time() - self.started_at, 1)
                self.state = "ready"
                return
            if msg.get("event") == "error":
                self._fail(msg.get("error", "erro desconhecido"))
                return

    def request(self, job: dict, timeout: float = 120) -> dict:
        """Envia um job e espera a resposta, ligando o worker se preciso.

        :param job: job (ver :meth:`studio.runners.spark_worker.Worker.handle`).
        :param timeout: segundos ate matar e religar o worker.
        :returns: resposta do worker, ou falha com a mensagem do problema.
        """
        if self.state in ("off", "error"):
            self.start()
        deadline = time.time() + 300
        while self.state == "starting":
            if time.time() > deadline:
                return _err("O Spark esta demorando demais para iniciar. Veja o log em " + str(LOG_FILE))
            time.sleep(0.25)
        if self.state not in ("ready", "busy"):
            return _err(f"Spark indisponivel: {self.error}")
        with self._lock:
            self.state = "busy"
            try:
                self.conn.send(job)
                if not self.conn.poll(timeout):
                    self._kill()
                    self.start()
                    return _err(f"Tempo esgotado ({timeout:.0f}s). O Spark foi reiniciado; "
                                "confira se nao ha produto cartesiano ou collect() gigante.")
                return self.conn.recv()
            except (EOFError, OSError):
                self._kill()
                self.start()
                return _err("O worker do Spark caiu durante a execucao (memoria?). Reiniciando.")
            finally:
                if self.state == "busy":
                    self.state = "ready"

    def _kill(self) -> None:
        """Mata a arvore de processos do worker (no Windows, ``taskkill /T``)."""
        proc, self.proc, self.conn = self.proc, None, None
        self.state = "off"
        if proc and proc.poll() is None:
            if os.name == "nt":  # mata a arvore toda (python + JVM)
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
            else:
                proc.kill()

    def stop(self) -> None:
        """Pede ao worker para encerrar a SparkSession e, se nao sair em 15 s, mata o processo."""
        try:
            if self.conn:
                self.conn.send({"type": "stop"})
                if self.proc:
                    self.proc.wait(timeout=15)
        except Exception:  # noqa: BLE001
            pass
        self._kill()


def _err(msg: str) -> dict:
    """Resposta de falha no formato do worker.

    :param msg: motivo.
    :returns: dicionario com ``ok``/``passed`` falsos.
    """
    return {"ok": False, "passed": False, "error": msg, "reason": msg}


manager = SparkManager()
