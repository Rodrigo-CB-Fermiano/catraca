"""Ingressos e vagas: fonte única de verdade para lotação (F03)."""

import re
from datetime import datetime, timezone

from . import store

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_CARD = re.compile(r"^\d{16}$")


class PurchaseError(Exception):
    def __init__(self, code, message=None):
        self.code = code
        super().__init__(message or code)


# O gateway registra seu agendador aqui na inicialização (F04). Testes de
# domínio que não sobem o servidor não agendam liquidação nenhuma.
_gateway_hook = None


def set_gateway_hook(function):
    global _gateway_hook
    _gateway_hook = function


def validate_card(card_number):
    return bool(_CARD.fullmatch(str(card_number or "")))


def _email_ok(email):
    return bool(_EMAIL.fullmatch(str(email or "")))


def _occupied(conn, event_id):
    row = conn.execute(
        "SELECT COUNT(*) AS n FROM tickets "
        "WHERE event_id = ? AND status IN ('pending','confirmed')",
        (event_id,),
    ).fetchone()
    return row["n"]


def occupied_seats(event_id):
    conn = store.connect()
    try:
        return _occupied(conn, event_id)
    finally:
        conn.close()


def available_seats(event):
    if event["cancelled"]:
        return 0
    return max(0, int(event["capacity"]) - occupied_seats(event["id"]))


def get_ticket(ticket_id):
    conn = store.connect()
    try:
        row = conn.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def get_ticket_by_code(code, event_id=None):
    conn = store.connect()
    try:
        if event_id:
            row = conn.execute(
                "SELECT * FROM tickets WHERE code = ? AND event_id = ?", (code, event_id)
            ).fetchone()
        else:
            row = conn.execute("SELECT * FROM tickets WHERE code = ?", (code,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def list_tickets_for_event(event_id):
    conn = store.connect()
    try:
        rows = conn.execute(
            "SELECT * FROM tickets WHERE event_id = ? ORDER BY created_at", (event_id,)
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def list_tickets_for_user(user_id):
    conn = store.connect()
    try:
        rows = conn.execute(
            "SELECT * FROM tickets WHERE buyer_user_id = ? ORDER BY created_at", (user_id,)
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def create_ticket(event_id, buyer_email, card_number, buyer_user_id=None):
    """Cria ingresso pendente e ocupa a vaga na mesma transação."""
    if not _email_ok(buyer_email) or not validate_card(card_number):
        raise PurchaseError("invalid_request")
    card = str(card_number)
    with store.LOCK, store.tx() as conn:
        event = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
        if event is None or event["status"] != "publicado" or event["cancelled"]:
            raise PurchaseError("event_not_available")
        occupied = _occupied(conn, event_id)
        available = 0 if event["cancelled"] else max(0, event["capacity"] - occupied)
        if available <= 0:
            raise PurchaseError("sold_out")
        code = None
        for _ in range(50):
            candidate = store.new_code()
            if conn.execute("SELECT 1 FROM tickets WHERE code = ?", (candidate,)).fetchone() is None:
                code = candidate
                break
        if code is None:
            raise PurchaseError("invalid_request", "Não foi possível gerar um código único")
        ticket_id = store.new_id("tkt")
        conn.execute(
            "INSERT INTO tickets (id, code, event_id, buyer_email, buyer_user_id, "
            "price_cents, status, checked_in, card_last4, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, 'pending', 0, ?, ?)",
            (
                ticket_id,
                code,
                event_id,
                str(buyer_email),
                buyer_user_id,
                event["price_cents"],
                card[-4:],
                datetime.now(timezone.utc).isoformat(),
            ),
        )
    if _gateway_hook is not None:
        _gateway_hook(ticket_id, card[-4:])
    return get_ticket(ticket_id)


def set_ticket_status(ticket_id, status, allowed_from=None):
    """Muda o estado do ingresso; `allowed_from` protege contra respostas tardias."""
    with store.LOCK, store.tx() as conn:
        row = conn.execute("SELECT status FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
        if row is None:
            return None
        if allowed_from is not None and row["status"] not in allowed_from:
            return None
        conn.execute("UPDATE tickets SET status = ? WHERE id = ?", (status, ticket_id))
    return get_ticket(ticket_id)


def mark_check_in(ticket_id):
    with store.LOCK, store.tx() as conn:
        conn.execute("UPDATE tickets SET checked_in = 1 WHERE id = ?", (ticket_id,))
    return get_ticket(ticket_id)
