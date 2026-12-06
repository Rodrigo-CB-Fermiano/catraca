"""Semente idempotente: dois organizadores e um participante."""

from datetime import datetime, timezone

from . import auth, store

USERS = [
    ("orgA@catraca.test", "Organizador A", "organizador", "senha123"),
    ("orgB@catraca.test", "Organizador B", "organizador", "senha123"),
    ("ana@catraca.test", "Ana Participante", "participante", "senha123"),
]


def run():
    """Insere os usuários da semente que ainda não existem. Pode repetir."""
    store.init_db()
    created = 0
    with store.tx() as conn:
        for email, name, role, password in USERS:
            exists = conn.execute(
                "SELECT 1 FROM users WHERE email = ?", (email,)
            ).fetchone()
            if exists:
                continue
            conn.execute(
                "INSERT INTO users (id, name, email, password_hash, role, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (
                    store.new_id("usr"),
                    name,
                    email,
                    auth.hash_password(password),
                    role,
                    datetime.now(timezone.utc).isoformat(),
                ),
            )
            created += 1
    return created
