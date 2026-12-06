"""Vitrine, compra do participante e Meus ingressos (F03)."""

from .. import auth, events, store, tickets, ui
from ..http import redirect, text


def _user_email(user_id):
    conn = store.connect()
    try:
        row = conn.execute("SELECT email FROM users WHERE id = ?", (user_id,)).fetchone()
        return row["email"] if row else ""
    finally:
        conn.close()


def _vitrine_body(user, message=""):
    parts = [ui.flash(message), "<div class='event'><h2>Eventos disponíveis</h2></div>"]
    rows = events.list_public_events()
    if not rows:
        parts.append("<p>Nenhum evento publicado no momento.</p>")
    for event in rows:
        available = tickets.available_seats(event)
        parts.append(
            "<div class='event'><strong>%s</strong><p>Início: %s</p><p>Local: %s</p>"
            "<p>Preço: R$ %.2f</p><p>Vagas disponíveis: %d</p>"
            % (
                ui.h(event["name"]),
                ui.h(event["starts_at"]),
                ui.h(event["location"]),
                event["price_cents"] / 100,
                available,
            )
        )
        if available <= 0:
            parts.append("<p><strong>Ingressos esgotados</strong></p>")
        elif user and user.get("role") == "participante":
            parts.append(
                "<form method='post' action='/buy/%s'>"
                "<label>Cartão (16 dígitos) <input name='cardNumber' required></label>"
                "<button type='submit'>Comprar ingresso</button></form>" % ui.h(event["id"])
            )
        else:
            parts.append("<p><a href='/login'>Entre para comprar</a></p>")
        parts.append("</div>")
    return "".join(parts)


def vitrine(ctx):
    return text(ui.page("Vitrine de eventos", _vitrine_body(ctx.user, ctx.query.get("msg", "")), ctx.user))


def buy(ctx):
    user = auth.require(ctx.handler, "participante")
    if not isinstance(user, dict):
        return user
    event_id = ctx.params[0]
    try:
        tickets.create_ticket(
            event_id,
            _user_email(user["id"]),
            ctx.body.get("cardNumber", ctx.body.get("card_number", "")),
            user["id"],
        )
    except tickets.PurchaseError as error:
        if error.code == "sold_out":
            return text(ui.page("Vitrine", _vitrine_body(user, "Ingressos esgotados"), user), status=409)
        if error.code == "invalid_request":
            return text(ui.page("Vitrine", _vitrine_body(user, "Cartão inválido"), user), status=422)
        return text(ui.page("Vitrine", _vitrine_body(user, "Evento indisponível"), user), status=404)
    return redirect("/my-tickets?msg=Compra+criada")


def my_tickets(ctx):
    user = auth.require(ctx.handler, "participante")
    if not isinstance(user, dict):
        return user
    rows = tickets.list_tickets_for_user(user["id"])
    conn = store.connect()
    try:
        names = {
            row["id"]: row["name"]
            for row in conn.execute("SELECT id, name FROM events").fetchall()
        }
    finally:
        conn.close()
    items = "".join(
        "<li>%s — %s — código <strong>%s</strong></li>"
        % (
            ui.h(names.get(row["event_id"], row["event_id"])),
            ui.h(ui.label_status(row["status"])),
            ui.h(row["code"]),
        )
        for row in rows
    )
    body = "<h2>Meus ingressos</h2>%s%s" % (
        ui.flash(ctx.query.get("msg", "")),
        "<ul>%s</ul>" % (items or "<li>Você ainda não comprou ingressos.</li>"),
    )
    return text(ui.page("Meus ingressos", body, user))


ROUTES = [
    ("GET", r"/", vitrine),
    ("POST", r"/buy/([^/]+)", buy),
    ("GET", r"/my-tickets", my_tickets),
]
