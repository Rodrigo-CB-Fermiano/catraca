"""API de parceiros: autenticação, listagem, compra e consulta (F05)."""

import re

from .. import config, events, tickets
from ..http import json_response

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_CARD = re.compile(r"^\d{16}$")

_STATUS_BY_ERROR = {
    "invalid_request": 422,
    "event_not_available": 404,
    "sold_out": 409,
}


def _authorized(ctx):
    return ctx.handler.headers.get("X-Api-Key") == config.api_key()


def _unauthorized():
    return json_response({"error": "unauthorized"}, 401)


def _field(body, camel, snake):
    value = body.get(camel)
    return value if value is not None else body.get(snake)


def _valid_body(body):
    """Valida o corpo antes de tocar no evento: chave → corpo → evento → vaga."""
    if not isinstance(body, dict):
        return False
    email = _field(body, "buyerEmail", "buyer_email")
    card = _field(body, "cardNumber", "card_number")
    return bool(
        isinstance(email, str)
        and _EMAIL.fullmatch(email)
        and card is not None
        and _CARD.fullmatch(str(card))
    )


def list_events(ctx):
    if not _authorized(ctx):
        return _unauthorized()
    rows = [
        {
            "id": event["id"],
            "name": event["name"],
            "startsAt": event["starts_at"],
            "priceCents": event["price_cents"],
            "availableSeats": tickets.available_seats(event),
        }
        for event in events.list_public_events()
    ]
    return json_response(rows, 200)


def purchase(ctx):
    if not _authorized(ctx):
        return _unauthorized()
    if not _valid_body(ctx.body):
        return json_response({"error": "invalid_request"}, 422)
    email = _field(ctx.body, "buyerEmail", "buyer_email")
    card = _field(ctx.body, "cardNumber", "card_number")
    try:
        ticket = tickets.create_ticket(ctx.params[0], email, str(card))
    except tickets.PurchaseError as error:
        return json_response(
            {"error": error.code}, _STATUS_BY_ERROR.get(error.code, 422)
        )
    return json_response(
        {"ticketId": ticket["id"], "code": ticket["code"], "status": "pending"}, 202
    )


def get_ticket(ctx):
    if not _authorized(ctx):
        return _unauthorized()
    ticket = tickets.get_ticket(ctx.params[0])
    if ticket is None:
        return json_response({"error": "ticket_not_found"}, 404)
    return json_response(
        {
            "ticketId": ticket["id"],
            "code": ticket["code"],
            "eventId": ticket["event_id"],
            "status": ticket["status"],
            "checkedIn": bool(ticket["checked_in"]),
        },
        200,
    )


ROUTES = [
    ("GET", r"/api/partner/events", list_events),
    ("POST", r"/api/partner/events/([^/]+)/purchases", purchase),
    ("GET", r"/api/partner/tickets/([^/]+)", get_ticket),
]
