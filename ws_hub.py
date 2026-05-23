"""
WebSocket server — pure Python (no Flask).
Runs on port 5001; broadcasts route updates to dashboard clients.
"""

import base64
import hashlib
import json
import socket
import struct
import threading
from typing import Dict, Set

WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
WS_PORT = 5001
_clients: Set[socket.socket] = set()
_lock = threading.Lock()


def _accept_key(key: str) -> str:
    raw = (key + WS_GUID).encode()
    return base64.b64encode(hashlib.sha1(raw).digest()).decode()


def _send_frame(conn: socket.socket, text: str) -> None:
    data = text.encode("utf-8")
    length = len(data)
    if length <= 125:
        header = struct.pack("!BB", 0x81, length)
    elif length <= 65535:
        header = struct.pack("!BBH", 0x81, 126, length)
    else:
        header = struct.pack("!BBQ", 0x81, 127, length)
    conn.sendall(header + data)


def _read_frame(conn: socket.socket) -> str:
    header = conn.recv(2)
    if len(header) < 2:
        return ""
    length = header[1] & 127
    if length == 126:
        length = struct.unpack("!H", conn.recv(2))[0]
    elif length == 127:
        length = struct.unpack("!Q", conn.recv(8))[0]
    mask = header[1] & 128
    if mask:
        masking = conn.recv(4)
    payload = conn.recv(length)
    if mask:
        payload = bytes(b ^ masking[i % 4] for i, b in enumerate(payload))
    return payload.decode("utf-8", errors="ignore")


def broadcast(message: dict) -> None:
    text = json.dumps(message)
    dead = []
    with _lock:
        for conn in list(_clients):
            try:
                _send_frame(conn, text)
            except OSError:
                dead.append(conn)
        for conn in dead:
            _clients.discard(conn)


def _parse_http_headers(raw: bytes) -> Dict[str, str]:
    text = raw.decode("utf-8", errors="ignore")
    headers = {}
    for line in text.split("\r\n")[1:]:
        if ":" in line:
            key, val = line.split(":", 1)
            headers[key.strip().lower()] = val.strip()
    return headers


def _client_loop(conn: socket.socket) -> None:
    with _lock:
        _clients.add(conn)
    try:
        _send_frame(
            conn,
            json.dumps(
                {
                    "type": "connected",
                    "message": "Smart Raastha WebSocket connected",
                    "city": "Bangalore",
                }
            ),
        )
        while True:
            msg = _read_frame(conn)
            if not msg:
                break
            try:
                data = json.loads(msg)
            except json.JSONDecodeError:
                continue
            if data.get("action") == "request_status":
                from ai.qwen_explainer import qwen_status
                from ml.route_model import list_locations

                _send_frame(
                    conn,
                    json.dumps(
                        {
                            "type": "status",
                            "qwen": qwen_status(),
                            "locations": len(list_locations()),
                        }
                    ),
                )
    finally:
        with _lock:
            _clients.discard(conn)
        conn.close()


def _handle_client(conn: socket.socket) -> None:
    request = conn.recv(4096)
    headers = _parse_http_headers(request)
    key = headers.get("sec-websocket-key", "")
    if not key:
        conn.close()
        return

    accept = _accept_key(key)
    response = (
        "HTTP/1.1 101 Switching Protocols\r\n"
        "Upgrade: websocket\r\n"
        "Connection: Upgrade\r\n"
        f"Sec-WebSocket-Accept: {accept}\r\n\r\n"
    )
    conn.sendall(response.encode())
    _client_loop(conn)


def run_ws_server() -> None:
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("127.0.0.1", WS_PORT))
    server.listen(50)
    print(f"  WebSocket: ws://127.0.0.1:{WS_PORT}")
    while True:
        conn, _ = server.accept()
        threading.Thread(target=_handle_client, args=(conn,), daemon=True).start()


def start_ws_background() -> None:
    t = threading.Thread(target=run_ws_server, daemon=True)
    t.start()
