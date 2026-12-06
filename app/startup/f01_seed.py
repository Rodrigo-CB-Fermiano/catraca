"""Executa a semente na inicialização do servidor."""

from .. import seed


def start():
    return seed.run()
