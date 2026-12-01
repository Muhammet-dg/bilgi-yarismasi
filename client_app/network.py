"""Ağ İletişimi Modülü — Qt Sinyalleriyle Thread-Safe TCP JSON İstemcisi."""

from __future__ import annotations

import json
import socket
import threading
from PyQt6.QtCore import QObject, pyqtSignal


def send_json_line(sock: socket.socket, payload: dict) -> bool:
    try:
        raw = (json.dumps(payload, ensure_ascii=False) + "\n").encode("utf-8")
        sock.sendall(raw)
        return True
    except OSError:
        return False


class QuizNetworkClient(QObject):
    """TCP bağlantısını arka plan iş parçacığında yönetir ve UI'a Qt sinyali yollar."""

    message_received = pyqtSignal(dict)
    connect_failed = pyqtSignal(str)
    connection_lost = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._sock: socket.socket | None = None
        self._connected = False
        self._lock = threading.Lock()

    @property
    def is_connected(self) -> bool:
        return self._connected

    def connect_to(self, ip: str, port: int, username: str) -> None:
        if self._connected:
            return
        threading.Thread(
            target=self._connect_worker, args=(ip, port, username), daemon=True
        ).start()

    def send(self, payload: dict) -> bool:
        with self._lock:
            if not self._connected or self._sock is None:
                return False
            return send_json_line(self._sock, payload)

    def disconnect_now(self) -> None:
        with self._lock:
            self._connected = False
            if self._sock is not None:
                try:
                    self._sock.close()
                except OSError:
                    pass
                self._sock = None

    def _connect_worker(self, ip: str, port: int, username: str) -> None:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5.0)
        try:
            sock.connect((ip, port))
        except OSError as exc:
            sock.close()
            self.connect_failed.emit(f"Sunucuya bağlanılamadı!\n({exc})")
            return

        sock.settimeout(1.0)
        with self._lock:
            self._sock = sock
            self._connected = True

        if not send_json_line(sock, {"type": "JOIN", "username": username}):
            self.disconnect_now()
            self.connect_failed.emit("JOIN mesajı sunucuya gönderilemedi.")
            return

        self._receive_loop(sock)

    def _receive_loop(self, sock: socket.socket) -> None:
        buffer = b""
        try:
            while self._connected:
                try:
                    chunk = sock.recv(4096)
                except socket.timeout:
                    continue
                except OSError:
                    break
                if not chunk:
                    break

                buffer += chunk
                while b"\n" in buffer:
                    raw_line, buffer = buffer.split(b"\n", 1)
                    raw_line = raw_line.strip()
                    if not raw_line:
                        continue
                    try:
                        msg = json.loads(raw_line.decode("utf-8"))
                    except (UnicodeDecodeError, json.JSONDecodeError):
                        continue
                    if isinstance(msg, dict):
                        if msg.get("type") == "JOIN_ERROR":
                            self._connected = False
                        self.message_received.emit(msg)
        finally:
            was_connected = self._connected
            self.disconnect_now()
            if was_connected:
                self.connection_lost.emit()
