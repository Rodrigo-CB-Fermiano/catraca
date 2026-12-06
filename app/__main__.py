"""Ponto de entrada: python -m app.

Importa ``app.server`` como módulo normal (e não como ``__main__``) para que
rotas e fragmentos compartilhem o mesmo registro de descoberta.
"""

from .server import main

main()
