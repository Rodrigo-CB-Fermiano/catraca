"""Registra o gateway como agendador de liquidação e recupera pendentes."""

from .. import gateway, tickets


def start():
    tickets.set_gateway_hook(gateway.schedule)
    return gateway.recover_pending()
