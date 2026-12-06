"""Cancelamento irreversível de eventos e estornos (F07)."""

from . import events, store


class CancellationError(Exception):
    """Cancelamento recusado; `code` identifica o motivo."""

    def __init__(self, code, message=None):
        self.code = code
        super().__init__(message or code)


def cancel_event(owner_id, event_id):
    """Cancela um evento publicado e converte todos os seus ingressos.

    Confirmados viram `refunded` e pendentes viram `cancelled` na mesma
    transação que marca o evento como cancelado. Estados finais já atingidos
    (`declined`, `cancelled`, `refunded`) não são alterados.
    """
    with store.LOCK, store.tx() as conn:
        row = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
        if row is None:
            raise CancellationError("not_found", "Evento não encontrado")
        if row["owner_id"] != owner_id:
            raise CancellationError("not_owner", "Evento não encontrado")
        if row["cancelled"] or row["status"] != "publicado":
            raise CancellationError("not_cancellable", "Evento não pode ser cancelado")

        conn.execute("UPDATE events SET cancelled = 1 WHERE id = ?", (event_id,))
        conn.execute(
            "UPDATE tickets SET status = 'refunded' "
            "WHERE event_id = ? AND status = 'confirmed'",
            (event_id,),
        )
        conn.execute(
            "UPDATE tickets SET status = 'cancelled' "
            "WHERE event_id = ? AND status = 'pending'",
            (event_id,),
        )
    return events.get_event(event_id)
