import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from dedupe import assess_offer, normalize_offer
from storage import Storage


HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "8080"))
DB_PATH = os.getenv("DB_PATH", "./data/offers.sqlite3")


storage = Storage(DB_PATH)


class Handler(BaseHTTPRequestHandler):
    def _send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length else b"{}"
        return json.loads(raw.decode("utf-8"))

    def log_message(self, fmt, *args):
        return

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/health":
            self._send_json(200, {"ok": True})
            return
        self._send_json(404, {"error": "not_found"})

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path == "/v1/offers/assess":
            payload = self._read_json()
            normalized = normalize_offer(payload)
            result = assess_offer(storage, normalized)
            self._send_json(200, result)
            return

        if parsed.path == "/v1/offers/remember":
            payload = self._read_json()
            normalized = normalize_offer(payload)
            stored = storage.remember_offer(normalized, payload)
            self._send_json(200, stored)
            return

        self._send_json(404, {"error": "not_found"})


def main():
    storage.migrate()
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"offer-memory listening on {HOST}:{PORT}")
    server.serve_forever()


if __name__ == "__main__":
    main()
