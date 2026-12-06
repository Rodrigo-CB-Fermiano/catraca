"""Renderização HTML compartilhada (sem framework, apenas escaping)."""

from html import escape

STATUS_LABELS = {
    "pending": "pendente",
    "confirmed": "confirmado",
    "declined": "recusado",
    "cancelled": "cancelado",
    "refunded": "estornado",
}


def h(value):
    return escape(str(value), quote=True)


def label_status(status):
    return STATUS_LABELS.get(status, status)


def flash(message):
    if not message:
        return ""
    return '<p class="flash">%s</p>' % h(message)


def page(title, body, user=None):
    if user and user.get("role") == "organizador":
        nav = '<a href="/org/events">Área do organizador</a>'
    elif user:
        nav = '<a href="/">Vitrine</a> <a href="/my-tickets">Meus ingressos</a>'
    else:
        nav = '<a href="/login">Entrar</a> <a href="/register">Cadastrar</a>'
    if user:
        nav += ' <form method="post" action="/logout" style="display:inline">' \
               '<button type="submit">Sair</button></form>'
    return (
        "<!doctype html><html lang=\"pt-BR\"><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
        "<title>%s — Catraca</title><style>"
        "body{font-family:system-ui,sans-serif;max-width:960px;margin:2rem auto;padding:0 1rem;"
        "color:#222;line-height:1.5}nav a{margin-right:1rem}table{border-collapse:collapse;"
        "width:100%%;margin:1rem 0}th,td{border:1px solid #ccc;padding:.4rem;text-align:left}"
        ".flash{background:#fff3cd;padding:.6rem;border:1px solid #e0c068}.event{border:1px solid #ddd;"
        "padding:1rem;margin:1rem 0}label{display:block;margin:.5rem 0}input{padding:.35rem}"
        "</style></head><body><nav>%s</nav><h1>%s</h1>%s</body></html>"
        % (h(title), nav, h(title), body)
    )
