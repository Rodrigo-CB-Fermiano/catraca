"""Gateway de pagamento simulado e liquidação condicional (F04)."""

import random
import threading
import time
import traceback

from . import config, store, tickets

APPROVED = {"0001", "0003"}
LONG = {"0003", "0004"}


def delay_for(last4):
    """Atraso em segundos; modo acelerado apenas para testes locais."""
    if config.fast_gateway():
        # Modo de teste: cartões comuns liquidam quase na hora, cartões lentos
        # continuam lentos o suficiente para exercer cancelamento com resposta
        # tardia sem esperar 30 s.
        return 1.5 if last4 in LONG else 0.05
    low, high = (30.0, 40.0) if last4 in LONG else (2.0, 5.0)
    return random.uniform(low, high)


def approved(last4):
    return last4 in APPROVED


def resolve(ticket_id, last4):
    """Liquida o ingresso somente se ele ainda estiver pendente e o evento vivo."""
    with store.LOCK, store.tx() as conn:
        row = conn.execute(
            "SELECT status, event_id FROM tickets WHERE id = ?", (ticket_id,)
        ).fetchone()
        if row is None or row["status"] != "pending":
            return None
        event = conn.execute(
            "SELECT cancelled FROM events WHERE id = ?", (row["event_id"],)
        ).fetchone()
        if event is None or event["cancelled"]:
            return None
        status = "confirmed" if approved(last4) else "declined"
        conn.execute("UPDATE tickets SET status = ? WHERE id = ?", (status, ticket_id))
    return tickets.get_ticket(ticket_id)


def schedule(ticket_id, last4):
    def run():
        try:
            time.sleep(delay_for(last4))
            resolve(ticket_id, last4)
        except Exception:
            traceback.print_exc()

    threading.Thread(target=run, daemon=True).start()


def recover_pending():
    conn = store.connect()
    try:
        rows = conn.execute(
            "SELECT id, card_last4 FROM tickets WHERE status = 'pending'"
        ).fetchall()
    finally:
        conn.close()
    for row in rows:
        schedule(row["id"], row["card_last4"])
    return len(rows)
