"""Utilitários de teste: banco isolado e cliente HTTP em processo."""

import os
import tempfile
import threading
import urllib.error
import urllib.parse
import urllib.request
import http.cookiejar

from app import server, store, tickets

DB_PATH = os.environ.get("CATRACA_DB") or os.path.join(
    tempfile.gettempdir(), "catraca-suite.db"
)
os.environ["CATRACA_DB"] = DB_PATH


def reset_db():
    tickets.set_gateway_hook(None)
    for suffix in ("", "-wal", "-shm"):
        try:
            os.remove(DB_PATH + suffix)
        except FileNotFoundError:
            pass
    store.init_db()


def start_server():
    reset_db()
    httpd = server.make_server("127.0.0.1", 0)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    base = "http://127.0.0.1:%d" % httpd.server_address[1]
    return httpd, base


def stop_server(httpd):
    httpd.shutdown()
    httpd.server_close()


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def client():
    jar = http.cookiejar.CookieJar()
    return urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(jar), NoRedirect()
    )


def call(opener, url, data=None, method=None, headers=None):
    payload = None
    request_headers = dict(headers or {})
    if data is not None:
        if isinstance(data, dict):
            payload = urllib.parse.urlencode(data).encode("utf-8")
            request_headers.setdefault("Content-Type", "application/x-www-form-urlencoded")
        else:
            payload = data.encode("utf-8") if isinstance(data, str) else data
    req = urllib.request.Request(url, data=payload, method=method, headers=request_headers)
    try:
        with opener.open(req, timeout=30) as response:
            return response.status, response.read().decode("utf-8"), response.headers
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode("utf-8"), error.headers
