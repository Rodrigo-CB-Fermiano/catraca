"""API de parceiros: autenticação, listagem, compra e consulta (F05)."""

from .. import config, events, tickets
from ..http import json_response


def _authorized(ctx):
    return ctx.handler.headers.get("X-Api-Key") == config.api_key()


def _unauthorized():
    return json_response({"error": "unauthorized"}, 401)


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


ROUTES = [
    ("GET", r"/api/partner/events", list_events),
]
