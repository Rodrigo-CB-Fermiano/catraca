"""Cadastro, login e logout (F01)."""

from datetime import datetime, timezone

from .. import auth, store, ui
from ..http import redirect, text, with_cookie

LOGIN_FORM = """
<form method="post" action="/login">
  <label>E-mail <input type="email" name="email" required></label>
  <label>Senha <input type="password" name="password" required></label>
  <button type="submit">Entrar</button>
</form>
"""

REGISTER_FORM = """
<form method="post" action="/register">
  <label>Nome <input type="text" name="name" required></label>
  <label>E-mail <input type="email" name="email" required></label>
  <label>Senha <input type="password" name="password" required></label>
  <button type="submit">Cadastrar</button>
</form>
"""


def login_get(ctx):
    message = ctx.query.get("msg", "")
    return text(ui.page("Entrar", LOGIN_FORM + ui.flash(message), ctx.user))


def login_post(ctx):
    email = str(ctx.body.get("email", "")).strip()
    password = str(ctx.body.get("password", ""))
    conn = store.connect()
    try:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    finally:
        conn.close()
    if row is None or not auth.verify_password(password, row["password_hash"]):
        body = LOGIN_FORM + ui.flash("Credenciais inválidas")
        return text(ui.page("Entrar", body, ctx.user), status=401)
    cookie = "session=%s; Path=/; HttpOnly; SameSite=Lax" % auth.encode_session(row)
    target = "/org/events" if row["role"] == "organizador" else "/"
    return with_cookie(redirect(target), cookie)


def register_get(ctx):
    return text(ui.page("Cadastrar", REGISTER_FORM, ctx.user))


def register_post(ctx):
    name = str(ctx.body.get("name", "")).strip()
    email = str(ctx.body.get("email", "")).strip().lower()
    password = str(ctx.body.get("password", ""))
    if not name or "@" not in email or not password:
        return text(
            ui.page("Cadastrar", REGISTER_FORM + ui.flash("Dados inválidos"), ctx.user),
            status=422,
        )
    with store.tx() as conn:
        if conn.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone():
            return text(
                ui.page("Cadastrar", REGISTER_FORM + ui.flash("E-mail já cadastrado"), ctx.user),
                status=409,
            )
        conn.execute(
            "INSERT INTO users (id, name, email, password_hash, role, created_at) "
            "VALUES (?, ?, ?, ?, 'participante', ?)",
            (
                store.new_id("usr"),
                name,
                email,
                auth.hash_password(password),
                datetime.now(timezone.utc).isoformat(),
            ),
        )
    return redirect("/login?msg=Cadastro+concluido")


def logout(ctx):
    cookie = "session=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0"
    return with_cookie(redirect("/"), cookie)


ROUTES = [
    ("GET", r"/login", login_get),
    ("POST", r"/login", login_post),
    ("GET", r"/register", register_get),
    ("POST", r"/register", register_post),
    ("POST", r"/logout", logout),
]
