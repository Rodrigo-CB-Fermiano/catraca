"""Check-in do organizador na página de gerenciamento do evento (F06)."""

from .. import auth, events, tickets
from ..fragments.f06_dashboard import set_message
from ..http import Context, text


def checkin(event_id, code, user):
    """Devolve a primeira mensagem verdadeira do R10, nessa ordem.

    O dono do evento já foi validado pela rota; ``user`` identifica o
    organizador autenticado e não altera as regras do R10.
    """
    ticket = tickets.get_ticket_by_code(code, event_id)
    if ticket is None:
        return "Ingresso inválido para este evento"
    event = events.get_event(event_id)
    if event is None or event["cancelled"]:
        return "Evento cancelado"
    if ticket["status"] != "confirmed":
        return "Ingresso não confirmado"
    if ticket["checked_in"]:
        return "Ingresso já utilizado"
    tickets.mark_check_in(ticket["id"])
    return "Entrada liberada"


def checkin_route(ctx):
    """Processa o check-in e devolve a página de gerenciamento já atualizada."""
    user = auth.require(ctx.handler, "organizador")
    if not isinstance(user, dict):
        return user
    event_id = ctx.params[0]
    event = events.get_event(event_id)
    if event is None or event["owner_id"] != user["id"]:
        return text("<h1>404 — Não encontrado</h1>", status=404)
    msg = checkin(event_id, ctx.body.get("code"), user)
    set_message(event_id, msg)
    from ..routes import f02_events

    return f02_events.event_detail(
        Context(ctx.handler, (event_id,), {"msg": msg}, {}, user)
    )


ROUTES = [
    ("POST", r"/org/events/([^/]+)/checkin", checkin_route),
]
