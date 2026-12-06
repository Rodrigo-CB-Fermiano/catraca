"""Botão de cancelamento na página de gerenciamento (F07)."""

from .. import ui


def render(event, user):
    """Mostra o botão apenas para eventos publicados e ainda não cancelados."""
    if event.get("status") != "publicado" or event.get("cancelled"):
        return ""
    return (
        "<form method=\"post\" action=\"/org/events/%s/cancel\" "
        "onsubmit=\"return confirm('Cancelar este evento? Esta ação é irreversível.');\">"
        "<button type=\"submit\">Cancelar evento</button></form>"
    ) % ui.h(event["id"])
