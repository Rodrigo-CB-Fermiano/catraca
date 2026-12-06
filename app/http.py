"""Objetos de requisição/resposta usados pelas rotas."""

import json


class Response:
    def __init__(self, body="", status=200, content_type="text/html; charset=utf-8", headers=None):
        self.body = body if isinstance(body, bytes) else body.encode("utf-8")
        self.status = status
        self.content_type = content_type
        self.headers = list(headers or [])


class Context:
    def __init__(self, handler, params, query, body, user):
        self.handler = handler
        self.params = params
        self.query = query
        self.body = body
        self.user = user


def text(body, status=200, headers=None):
    return Response(body, status, "text/html; charset=utf-8", headers)


def json_response(obj, status=200, headers=None):
    return Response(
        json.dumps(obj, ensure_ascii=False, separators=(",", ":")),
        status,
        "application/json; charset=utf-8",
        headers,
    )


def redirect(location, status=303, headers=None):
    return text(
        "<p>Redirecionando...</p>",
        status,
        [("Location", location)] + list(headers or []),
    )


def with_cookie(response, cookie):
    response.headers.append(("Set-Cookie", cookie))
    return response
