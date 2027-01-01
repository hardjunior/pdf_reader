"""
Controle de instância única via IPC local (QLocalServer / QLocalSocket).

Evita abrir múltiplas janelas quando o utilizador abre vários ficheiros PDF
no Windows: o novo processo envia os caminhos para a janela já aberta, que
os abre em abas (ou foca a aba se o ficheiro já estiver aberto) e vem para
a frente.

Consulte `specs/SINGLE_INSTANCE_SPEC.md` para o protocolo completo.
"""

import json
import os
from typing import List, Optional, Tuple

SERVER_NAME_DEFAULT = "LeitorPDF_SingleInstance_v1"
PROTOCOL_VERSION = 1
ACTION_OPEN = "open"
ACTION_ACTIVATE = "activate"


def normalize_paths(paths: List[str]) -> List[str]:
    """Limpa aspas e converte caminhos válidos em caminhos absolutos únicos."""
    normalized: List[str] = []
    seen = set()
    for raw in paths:
        if not raw:
            continue
        cleaned = raw.strip().strip("\"'")
        if not cleaned:
            continue
        abs_path = os.path.abspath(cleaned)
        key = os.path.normcase(abs_path)
        if key not in seen:
            seen.add(key)
            normalized.append(abs_path)
    return normalized


def encode_ipc_message(paths: List[str]) -> bytes:
    """Codifica uma mensagem IPC JSON terminada por quebra de linha (UTF-8)."""
    clean_paths = normalize_paths(paths)
    payload = {
        "v": PROTOCOL_VERSION,
        "action": ACTION_OPEN if clean_paths else ACTION_ACTIVATE,
        "files": clean_paths,
    }
    return (json.dumps(payload, ensure_ascii=False) + "\n").encode("utf-8")


def decode_ipc_message(raw_data: bytes) -> Tuple[str, List[str]]:
    """
    Decodifica uma mensagem IPC recebida.

    Retorna `(action, files)`. Em caso de dados inválidos ou versão não
    suportada, retorna `("", [])` sem lançar exceções.
    """
    if not raw_data:
        return "", []
    try:
        text = raw_data.decode("utf-8", errors="strict").strip()
        if not text:
            return "", []
        line = text.splitlines()[0]
        obj = json.loads(line)
        if not isinstance(obj, dict) or obj.get("v") != PROTOCOL_VERSION:
            return "", []
        action = obj.get("action", "")
        if action not in (ACTION_OPEN, ACTION_ACTIVATE):
            return "", []
        files = obj.get("files", [])
        if not isinstance(files, list) or not all(isinstance(f, str) for f in files):
            return "", []
        return action, normalize_paths(files)
    except Exception:
        return "", []


def send_to_existing_instance(
    paths: List[str],
    server_name: str = SERVER_NAME_DEFAULT,
    timeout_ms: int = 800,
) -> bool:
    """
    Tenta encaminhar os caminhos para uma instância já em execução.

    Retorna `True` se a mensagem foi enviada com sucesso (o processo atual
    deve encerrar), ou `False` se não houver instância ativa.
    """
    from PyQt6.QtNetwork import QLocalSocket

    socket = QLocalSocket()
    socket.connectToServer(server_name)
    if not socket.waitForConnected(timeout_ms):
        return False

    message = encode_ipc_message(paths)
    socket.write(message)
    socket.flush()
    socket.waitForBytesWritten(timeout_ms)
    socket.disconnectFromServer()
    return True


class SingleInstanceServer:
    """Servidor IPC local que recebe pedidos de abertura de ficheiros em abas."""

    def __init__(self, on_files_received, server_name: str = SERVER_NAME_DEFAULT, parent=None):
        from PyQt6.QtNetwork import QLocalServer

        self._on_files_received = on_files_received
        self._server_name = server_name
        self._buffers = {}
        self.server = QLocalServer(parent)
        self.server.newConnection.connect(self._on_new_connection)

    def start(self) -> bool:
        """Inicia a escuta. Remove sockets órfãos caso o processo anterior tenha fechado mal."""
        from PyQt6.QtNetwork import QLocalServer

        if self.server.listen(self._server_name):
            return True

        QLocalServer.removeServer(self._server_name)
        return self.server.listen(self._server_name)

    def close(self) -> None:
        """Encerra o servidor e liberta o nome do pipe/socket."""
        if self.server.isListening():
            self.server.close()
        self._buffers.clear()

    def _on_new_connection(self) -> None:
        while self.server.hasPendingConnections():
            socket = self.server.nextPendingConnection()
            if socket is None:
                continue
            self._buffers[socket] = bytearray()
            socket.readyRead.connect(lambda s=socket: self._read_socket(s))
            socket.disconnected.connect(lambda s=socket: self._finalize_socket(s))
            # Caso os dados já tenham chegado no mesmo tick da ligação
            if socket.bytesAvailable() > 0:
                self._read_socket(socket)

    def _read_socket(self, socket) -> None:
        buf = self._buffers.get(socket)
        if buf is None:
            return
        buf.extend(bytes(socket.readAll()))
        while b"\n" in buf:
            idx = buf.index(b"\n")
            line = bytes(buf[: idx + 1])
            del buf[: idx + 1]
            action, files = decode_ipc_message(line)
            if action and self._on_files_received:
                self._on_files_received(files)

    def _finalize_socket(self, socket) -> None:
        buf = self._buffers.pop(socket, None)
        if buf:
            action, files = decode_ipc_message(bytes(buf))
            if action and self._on_files_received:
                self._on_files_received(files)
        socket.deleteLater()


def get_server_name() -> str:
    """Devolve um nome de servidor estável por utilizador (evita colisões multi-sessão)."""
    user = os.environ.get("USERNAME") or os.environ.get("USER") or "default"
    safe_user = "".join(ch for ch in user if ch.isalnum() or ch in ("_", "-"))
    return f"{SERVER_NAME_DEFAULT}_{safe_user}" if safe_user else SERVER_NAME_DEFAULT
