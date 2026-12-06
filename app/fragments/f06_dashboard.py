"""Painel e formulário de check-in da página de gerenciamento (F06).

O servidor descobre este módulo automaticamente em ``app/fragments/`` e
injeta o HTML devolvido por ``render(event, user)`` na página de F02.
"""

from .. import tickets, ui

# Última mensagem de check-in por evento, lida pelo fragmento na renderização.
_LAST = {}


def set_message(event_id, msg):
    """Guarda a última mensagem de check-in do evento."""
    _LAST[event_id] = msg


def _reais(cents):
    """Formata centavos como reais com duas casas, no padrão brasileiro."""
    reais, centavos = divmod(int(cents), 100)
    return "R$ %d,%02d" % (reais, centavos)


def _dashboard(event):
    """Contagens do R12, somando ingressos da vitrine e da API."""
    rows = tickets.list_tickets_for_event(event["id"])
    confirmed = [row for row in rows if row["status"] == "confirmed"]
    metrics = (
        ("Confirmados", "confirmed", len(confirmed)),
        ("Pendentes", "pending", sum(1 for row in rows if row["status"] == "pending")),
        ("Check-ins", "checkins", sum(1 for row in confirmed if row["checked_in"])),
        ("Vagas disponíveis", "available", tickets.available_seats(event)),
        (
            "Receita",
            "revenue",
            _reais(sum(int(row["price_cents"]) for row in confirmed)),
        ),
        ("Estornados", "refunded", sum(1 for row in rows if row["status"] == "refunded")),
    )
    cells = "".join(
        "<tr><th>%s</th><td data-f06='%s'>%s</td></tr>" % (ui.h(label), key, value)
        for label, key, value in metrics
    )
    return "<h2>Painel do evento</h2><table class='f06-dashboard'>%s</table>" % cells


def render(event, user):
    """Devolve o painel e o formulário de check-in do evento."""
    event_id = event["id"]
    parts = [_dashboard(event)]
    if event["cancelled"]:
        parts.append("<p><strong>Evento cancelado</strong></p>")
    else:
        parts.append(
            "<form method='post' action='/org/events/%s/checkin'>"
            "<label>Código do ingresso <input type='text' name='code'></label>"
            % ui.h(event_id)
        )
        parts.append(ui.flash(_LAST.get(event_id, "")))
        parts.append("<button type='submit'>Fazer check-in</button></form>")
    return "".join(parts)
