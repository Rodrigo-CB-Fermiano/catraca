"""Rota de cancelamento de evento do organizador (F07)."""

from .. import auth, cancellation
from ..http import redirect, text


def event_cancel(ctx):
    user = auth.require(ctx.handler, "organizador")
    if not isinstance(user, dict):
        return user
    event_id = ctx.params[0]
    try:
        cancellation.cancel_event(user["id"], event_id)
    except cancellation.CancellationError as error:
        if error.code in ("not_found", "not_owner"):
            return text("<h1>404 — Não encontrado</h1>", status=404)
        return text("<h1>400 — Evento não pode ser cancelado</h1>", status=400)
    return redirect("/org/events/%s?msg=Evento+cancelado" % event_id)


ROUTES = [
    ("POST", r"/org/events/([^/]+)/cancel", event_cancel),
]
