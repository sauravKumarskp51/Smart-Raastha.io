"""
Smart Raastha - Python HTTP server (stdlib only, no Flask).
WebSocket live updates via ws_hub.py
"""

import json
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from ml.route_model import find_best_route, list_locations
from ai.qwen_explainer import explain_route, init_qwen_background, qwen_status
import ws_hub

BASE_DIR = Path(__file__).resolve().parent
HTTP_PORT = 5000

# Load Qwen in background
init_qwen_background()


def _read_body(handler: BaseHTTPRequestHandler) -> dict:
    length = int(handler.headers.get("Content-Length", 0))
    if length == 0:
        return {}
    raw = handler.rfile.read(length)
    try:
        return json.loads(raw.decode("utf-8"))
    except json.JSONDecodeError:
        return {}


def _send_json(handler: BaseHTTPRequestHandler, data: dict, code: int = 200) -> None:
    body = json.dumps(data).encode("utf-8")
    handler.send_response(code)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Access-Control-Allow-Origin", "*")
    handler.end_headers()
    handler.wfile.write(body)


def _send_html(handler: BaseHTTPRequestHandler, filepath: Path) -> None:
    if not filepath.exists():
        handler.send_error(404)
        return
    body = filepath.read_bytes()
    handler.send_response(200)
    handler.send_header("Content-Type", "text/html; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def _send_file(handler: BaseHTTPRequestHandler, filepath: Path) -> None:
    if not filepath.exists() or not filepath.is_file():
        handler.send_error(404)
        return
    mime, _ = mimetypes.guess_type(str(filepath))
    mime = mime or "application/octet-stream"
    body = filepath.read_bytes()
    handler.send_response(200)
    handler.send_header("Content-Type", mime)
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


class SmartRaasthaHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        print(f"[{self.address_string()}] {format % args}")

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        path = urlparse(self.path).path

        routes = {
            "/": BASE_DIR / "templates" / "index.html",
            "/drive": BASE_DIR / "templates" / "drive.html",
            "/dashboard": BASE_DIR / "templates" / "dashboard.html",
        }

        if path in routes:
            _send_html(self, routes[path])
            return

        if path == "/api/locations":
            _send_json(self, {"locations": list_locations()})
            return

        if path == "/api/qwen-status":
            _send_json(self, qwen_status())
            return

        if path.startswith("/static/"):
            rel = path[len("/static/") :]
            _send_file(self, BASE_DIR / "static" / rel)
            return

        self.send_error(404)

    def do_POST(self):
        path = urlparse(self.path).path

        if path == "/api/plan-route":
            data = _read_body(self)
            origin = data.get("from", "")
            destination = data.get("to", "")

            route = find_best_route(origin, destination)
            if route.get("error"):
                _send_json(self, {"success": False, "error": route["error"]}, 400)
                return

            ai_result = explain_route(route)
            route["ai_explanation"] = ai_result["explanation"]
            route["ai_source"] = ai_result["source"]

            ws_hub.broadcast({"type": "route_update", **route})
            _send_json(self, {"success": True, "route": route})
            return

        self.send_error(404)


def run_server():
    ws_hub.start_ws_background()
    server = ThreadingHTTPServer(("127.0.0.1", HTTP_PORT), SmartRaasthaHandler)
    print("\n" + "=" * 50)
    print("  Smart Raastha - Bangalore Navigation")
    print("  Server: Python http.server (no Flask)")
    print(f"  Open: http://127.0.0.1:{HTTP_PORT}")
    print("=" * 50)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
        server.server_close()


if __name__ == "__main__":
    run_server()
