"""Área do organizador: listar, criar, editar e publicar eventos (F02)."""

from .. import auth, events, ui
from ..http import redirect, text

CREATE_FORM = """
<form method="post" action="/org/events/create">
  <label>Nome <input type="text" name="name" required></label>
  <label>Início (ISO 8601, ex.: 2027-01-20T21:00:00-03:00)
    <input type="text" name="startsAt" required></label>
  <label>Local <input type="text" name="location" required></label>
  <label>Lotação <input type="number" name="capacity" min="1" required></label>
  <label>Preço em reais <input type="text" name="price" required></label>
  <button type="submit">Criar evento</button>
</form>
"""


def _price_cents(value):
    text_value = str(value or "").strip().replace(",", ".")
    try:
        return int(round(float(text_value) * 100))
    except ValueError:
        return 0


def _detail_body(event, message=""):
    body = [
        "<div class='event'>",
        "<p><strong>%s</strong></p>" % ui.h(event["name"]),
        "<p>Início: %s | Local: %s</p>" % (ui.h(event["starts_at"]), ui.h(event["location"])),
        "<p>Lotação: %d | Preço: R$ %.2f | Estado: %s</p>"
        % (
            event["capacity"],
            event["price_cents"] / 100,
            "cancelado" if event["cancelled"] else event["status"],
        ),
        "</div>",
        ui.flash(message),
    ]
    if not event["cancelled"]:
        body.append(
            "<form method='post' action='/org/events/%s/edit'>"
            "<label>Nome <input name='name' value='%s'></label>"
            "<label>Início <input name='startsAt' value='%s'></label>"
            "<label>Local <input name='location' value='%s'></label>"
            "<label>Lotação <input type='number' min='1' name='capacity' value='%d'></label>"
            "<label>Preço em reais <input name='price' value='%.2f'></label>"
            "<button type='submit'>Salvar alterações</button></form>"
            % (
                ui.h(event["id"]),
                ui.h(event["name"]),
                ui.h(event["starts_at"]),
                ui.h(event["location"]),
                event["capacity"],
                event["price_cents"] / 100,
            )
        )
        if event["status"] == "rascunho":
            body.append(
                "<form method='post' action='/org/events/%s/publish'>"
                "<button type='submit'>Publicar evento</button></form>" % ui.h(event["id"])
            )
    else:
        body.append("<p><strong>Evento cancelado</strong></p>")
    return "".join(body)


def events_list(ctx):
    user = ctx.user
    if not isinstance(user, dict) or user.get("role") != "organizador":
        return redirect("/login")
    rows = events.list_events_for_owner(user["id"])
    items = "".join(
        "<li><a href='/org/events/%s'>%s</a> — %s — %s</li>"
        % (
            ui.h(row["id"]),
            ui.h(row["name"]),
            ui.h(row["starts_at"]),
            "cancelado" if row["cancelled"] else row["status"],
        )
        for row in rows
    )
    body = "<h2>Meus eventos</h2><ul>%s</ul><h2>Novo evento</h2>%s" % (
        items or "<li>Nenhum evento</li>",
        CREATE_FORM + ui.flash(ctx.query.get("msg", "")),
    )
    return text(ui.page("Área do organizador", body, user))


def event_create(ctx):
    user = auth.require(ctx.handler, "organizador")
    if not isinstance(user, dict):
        return user
    try:
        event = events.create_event(
            user["id"],
            ctx.body.get("name"),
            ctx.body.get("startsAt"),
            ctx.body.get("location"),
            ctx.body.get("capacity"),
            _price_cents(ctx.body.get("price")),
        )
    except events.ValidationError as error:
        body = CREATE_FORM + ui.flash(str(error))
        return text(ui.page("Novo evento", body, user), status=400)
    return redirect("/org/events/%s" % event["id"])


def event_detail(ctx):
    user = auth.require(ctx.handler, "organizador")
    if not isinstance(user, dict):
        return user
    event_id = ctx.params[0]
    event = events.get_event(event_id)
    if event is None or event["owner_id"] != user["id"]:
        return text("<h1>404 — Não encontrado</h1>", status=404)
    body = _detail_body(event, ctx.query.get("msg", ""))
    from .. import server

    for fragment in server.FRAGMENTS:
        body += fragment(event, user)
    return text(ui.page(event["name"], body, user))


def event_edit(ctx):
    user = auth.require(ctx.handler, "organizador")
    if not isinstance(user, dict):
        return user
    event_id = ctx.params[0]
    try:
        events.update_event(
            user["id"],
            event_id,
            name=ctx.body.get("name"),
            starts_at=ctx.body.get("startsAt"),
            location=ctx.body.get("location"),
            capacity=ctx.body.get("capacity"),
            price_cents=_price_cents(ctx.body.get("price")),
        )
    except events.NotFoundError:
        return text("<h1>404 — Não encontrado</h1>", status=404)
    except events.ValidationError as error:
        event = events.get_event(event_id)
        return text(ui.page(event["name"], _detail_body(event, str(error)), user), status=400)
    return redirect("/org/events/%s?msg=Alterações+salvas" % event_id)


def event_publish(ctx):
    user = auth.require(ctx.handler, "organizador")
    if not isinstance(user, dict):
        return user
    try:
        events.publish_event(user["id"], ctx.params[0])
    except (events.NotFoundError, events.ValidationError) as error:
        return text(ui.page("Erro", ui.flash(str(error)), user), status=400)
    return redirect("/org/events/%s?msg=Evento+publicado" % ctx.params[0])


ROUTES = [
    ("GET", r"/org/events", events_list),
    ("GET", r"/org/events/create", lambda ctx: text(ui.page("Novo evento", CREATE_FORM, ctx.user))),
    ("POST", r"/org/events/create", event_create),
    ("GET", r"/org/events/([^/]+)", event_detail),
    ("POST", r"/org/events/([^/]+)/edit", event_edit),
    ("POST", r"/org/events/([^/]+)/publish", event_publish),
]
