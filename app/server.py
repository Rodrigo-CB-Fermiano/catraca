"""Servidor HTTP com descoberta automática de rotas, fragmentos e workers."""

import importlib
import json
import os
import re
import traceback
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import auth, config, http, store

ROUTES = []
FRAGMENTS = []


def _module_names(folder):
    path = os.path.join(os.path.dirname(__file__), folder)
    if not os.path.isdir(path):
        return []
    return [
        "app.%s.%s" % (folder, name[:-3])
        for name in sorted(os.listdir(path))
        if name.endswith(".py") and not name.startswith("_")
    ]


def load_all():
    """Recarrega rotas e fragmentos; chamado na criação do servidor."""
    ROUTES.clear()
    FRAGMENTS.clear()
    for name in _module_names("routes"):
        ROUTES.extend(getattr(importlib.import_module(name), "ROUTES", []))
    for name in _module_names("fragments"):
        render = getattr(importlib.import_module(name), "render", None)
        if render:
            FRAGMENTS.append(render)
    return ROUTES, FRAGMENTS


def run_startup():
    for name in _module_names("startup"):
        start = getattr(importlib.import_module(name), "start", None)
        if start:
            start()


def start_workers():
    for name in _module_names("workers"):
        start = getattr(importlib.import_module(name), "start", None)
        if start:
            start()


class CatracaServer(ThreadingHTTPServer):
    """Servidor com fila maior para rajadas de 30+ conexões simultâneas."""

    request_queue_size = 256
    daemon_threads = True


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass

    def do_GET(self):
        self._dispatch("GET")

    def do_POST(self):
        self._dispatch("POST")

    def do_HEAD(self):
        self._dispatch("HEAD")

    def _read_body(self):
        raw_length = self.headers.get("Content-Length", "0")
        try:
            length = int(raw_length)
        except ValueError:
            length = 0
        raw = self.rfile.read(length) if length > 0 else b""
        content_type = self.headers.get("Content-Type", "")
        try:
            if "application/json" in content_type:
                return json.loads(raw.decode("utf-8")) if raw else {}
            return {
                key: values[-1]
                for key, values in urllib.parse.parse_qs(raw.decode("utf-8")).items()
            }
        except (ValueError, UnicodeDecodeError):
            return {}

    def _dispatch(self, method):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        query = {
            key: values[-1]
            for key, values in urllib.parse.parse_qs(parsed.query).items()
        }
        body = self._read_body() if method == "POST" else {}
        user = auth.current_user(self)
        for route_method, pattern, function in ROUTES:
            if route_method != method:
                continue
            match = re.fullmatch(pattern, path)
            if not match:
                continue
            try:
                response = function(http.Context(self, match.groups(), query, body, user))
            except Exception:
                traceback.print_exc()
                response = http.text("<h1>500 — Erro interno</h1>", status=500)
            self._send(response)
            return
        self._send(http.text("<h1>404 — Não encontrado</h1>", status=404))

    def _send(self, response):
        self.send_response(response.status)
        self.send_header("Content-Type", response.content_type)
        self.send_header("Content-Length", str(len(response.body)))
        for key, value in response.headers:
            self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(response.body)


def make_server(host="127.0.0.1", port_number=0):
    """Prepara o servidor sem bloquear: útil nos testes automatizados."""
    store.init_db()
    load_all()
    run_startup()
    start_workers()
    return CatracaServer((host, port_number), Handler)


def main():
    store.init_db()
    load_all()
    run_startup()
    start_workers()
    server = CatracaServer(("0.0.0.0", config.port()), Handler)
    print("Catraca ouvindo na porta %d" % config.port(), flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
