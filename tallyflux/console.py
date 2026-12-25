"""Loopback-only HTTP console. Pairing codes and sessions never enter SQLite."""
import json
import mimetypes
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

ROOT = Path(__file__).resolve().parent.parent / "web"
ASSETS = {"/" + p.relative_to(ROOT).as_posix(): p for p in ROOT.rglob("*")
          if p.suffix in (".html", ".js", ".css", ".woff2", ".svg") and not p.is_symlink()}


class Pairing:
    def __init__(self):
        self.lock = threading.Lock()
        self.codes = {}
        self.sessions = {}

    def prune(self):
        for items in (self.codes, self.sessions):
            for key, (_, ends) in list(items.items()):
                if ends <= time.monotonic():
                    del items[key]

    def issue(self, owner):
        with self.lock:
            self.prune()
            self.codes = {k: v for k, v in self.codes.items() if v[0] != owner}
            code = secrets.token_hex(6).upper()
            self.codes[code] = (owner, time.monotonic() + 120)
            return code

    def exchange(self, code):
        with self.lock:
            self.prune()
            record = self.codes.pop(code.strip().upper(), None)
            if record:
                token = secrets.token_urlsafe(32)
                self.sessions[token] = (record[0], time.monotonic() + 3600)
                return token

    def resolve(self, token, logout=False):
        with self.lock:
            self.prune()
            record = (self.sessions.pop if logout else self.sessions.get)(token, None)
            return record[0] if record else None


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, code, data, mime="application/json"):
        body = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; "
                         "frame-ancestors 'none'; base-uri 'none'; object-src 'none'; form-action 'self'")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        host = f"127.0.0.1:{self.server.server_port}"
        if self.headers.get("Host") != host or self.headers.get("Origin", "http://" + host) != "http://" + host:
            return self.send(403, {})
        try:
            self.route()
        except (ValueError, TypeError, RecursionError, OverflowError) as err:
            self.send(409 if str(err) in ("stale", "missing") else 400, {})
        except (BrokenPipeError, ConnectionResetError):
            return
        except Exception:
            self.send(500, {})

    do_POST = do_GET

    def route(self):
        url = urlsplit(self.path)
        path = url.path if url.path != "/" else "/index.html"
        post = self.command == "POST"
        if not post and path in ASSETS:
            file = ASSETS[path]
            mime = {".js": "text/javascript", ".woff2": "font/woff2"}.get(file.suffix)
            return self.send(200, file.read_bytes(), mime or mimetypes.guess_type(file)[0])
        if post:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 4096 or self.headers.get_content_type() != "application/json":
                return self.send(400, {})
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
                return self.send(400, {})
        pairs = self.server.pairs
        if post and path == "/api/pair":
            token = pairs.exchange(str(data.get("code", "")))
            return self.send(200 if token else 401, {"token": token})
        token = self.headers.get("Authorization", "").removeprefix("Bearer ")
        logout = post and path == "/api/logout"
        owner = pairs.resolve(token, logout)
        if not owner:
            return self.send(401, {})
        if logout:
            return self.send(200, {})
        with self.server.store.transaction(owner) as account:
            if post and path == "/api/change":
                account.change(data)
                result = {}
            elif not post and path == "/api/month":
                result = account.month(parse_qs(url.query).get("m", [""])[0])
            else:
                return self.send(404, {})
        self.send(200, result)


def serve(store, pairs, port):
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.store = store
    server.pairs = pairs
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server
