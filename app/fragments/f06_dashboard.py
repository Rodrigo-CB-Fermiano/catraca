"""Painel e formulário de check-in da página de gerenciamento (F06).

O servidor descobre este módulo automaticamente em ``app/fragments/`` e
injeta o HTML devolvido por ``render(event, user)`` na página de F02.
"""

from .. import ui

# Última mensagem de check-in por evento, lida pelo fragmento na renderização.
_LAST = {}


def set_message(event_id, msg):
    """Guarda a última mensagem de check-in do evento."""
    _LAST[event_id] = msg


def render(event, user):
    """Devolve o painel e o formulário de check-in do evento."""
    event_id = event["id"]
    parts = []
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
