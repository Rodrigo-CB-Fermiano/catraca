"""Domínio dos eventos: criação, edição, publicação e leitura (F02)."""

import sqlite3
from datetime import datetime, timezone

from . import store


class ValidationError(Exception):
    """Violação de uma regra de negócio de evento."""


class NotFoundError(Exception):
    """Evento inexistente ou de outro organizador."""


def _starts_at(value):
    text = str(value).strip()
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        raise ValidationError("A data de início deve estar no futuro")
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    if parsed <= datetime.now(timezone.utc):
        raise ValidationError("A data de início deve estar no futuro")
    return parsed.isoformat()


def _name(value):
    result = str(value or "").strip()
    if not result:
        raise ValidationError("O nome do evento é obrigatório")
    return result


def _location(value):
    result = str(value or "").strip()
    if not result:
        raise ValidationError("O local do evento é obrigatório")
    return result


def _capacity(value):
    try:
        result = int(value)
    except (TypeError, ValueError):
        raise ValidationError("A lotação deve ser um inteiro maior ou igual a 1")
    if result < 1:
        raise ValidationError("A lotação deve ser um inteiro maior ou igual a 1")
    return result


def _price_cents(value):
    try:
        result = int(value)
    except (TypeError, ValueError):
        raise ValidationError("O preço deve ser maior que zero")
    if result <= 0:
        raise ValidationError("O preço deve ser maior que zero")
    return result


def _occupied(conn, event_id):
    try:
        row = conn.execute(
            "SELECT COUNT(*) AS n FROM tickets "
            "WHERE event_id = ? AND status IN ('pending','confirmed')",
            (event_id,),
        ).fetchone()
        return row["n"]
    except sqlite3.OperationalError:
        # A tabela tickets é criada por F03; antes disso não há vagas ocupadas.
        return 0


def occupied_seats(event_id):
    conn = store.connect()
    try:
        return _occupied(conn, event_id)
    finally:
        conn.close()


def _row_to_dict(row):
    return dict(row) if row is not None else None


def get_event(event_id):
    conn = store.connect()
    try:
        row = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
        return _row_to_dict(row)
    finally:
        conn.close()


def list_events_for_owner(owner_id):
    conn = store.connect()
    try:
        rows = conn.execute(
            "SELECT * FROM events WHERE owner_id = ? ORDER BY starts_at", (owner_id,)
        ).fetchall()
        return [_row_to_dict(row) for row in rows]
    finally:
        conn.close()


def list_public_events():
    conn = store.connect()
    try:
        rows = conn.execute(
            "SELECT * FROM events WHERE status = 'publicado' AND cancelled = 0 "
            "ORDER BY starts_at"
        ).fetchall()
        return [_row_to_dict(row) for row in rows]
    finally:
        conn.close()


def create_event(owner_id, name, starts_at, location, capacity, price_cents):
    values = (
        _name(name),
        _starts_at(starts_at),
        _location(location),
        _capacity(capacity),
        _price_cents(price_cents),
    )
    event_id = store.new_id("evt")
    with store.LOCK, store.tx() as conn:
        conn.execute(
            "INSERT INTO events (id, owner_id, name, starts_at, location, capacity, "
            "price_cents, status, cancelled, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, "
            "'rascunho', 0, strftime('%Y-%m-%dT%H:%M:%SZ','now'))",
            (event_id, owner_id) + values,
        )
    return get_event(event_id)


def update_event(owner_id, event_id, **fields):
    with store.LOCK, store.tx() as conn:
        row = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
        if row is None or row["owner_id"] != owner_id:
            raise NotFoundError("Evento não encontrado")
        if row["cancelled"]:
            raise ValidationError("Evento cancelado não pode ser editado")
        current = dict(row)
        updates = {}
        if "name" in fields and fields["name"] is not None:
            updates["name"] = _name(fields["name"])
        if "location" in fields and fields["location"] is not None:
            updates["location"] = _location(fields["location"])
        if "starts_at" in fields and fields["starts_at"] is not None:
            updates["starts_at"] = _starts_at(fields["starts_at"])
        if "price_cents" in fields and fields["price_cents"] is not None:
            updates["price_cents"] = _price_cents(fields["price_cents"])
        if "capacity" in fields and fields["capacity"] is not None:
            capacity = _capacity(fields["capacity"])
            occupied = _occupied(conn, event_id)
            if capacity < occupied:
                raise ValidationError(
                    "A lotação não pode ficar menor que as %d vagas ocupadas" % occupied
                )
            updates["capacity"] = capacity
        if updates:
            assignments = ", ".join("%s = ?" % key for key in updates)
            conn.execute(
                "UPDATE events SET %s WHERE id = ?" % assignments,
                tuple(updates.values()) + (event_id,),
            )
    return get_event(event_id)


def publish_event(owner_id, event_id):
    with store.LOCK, store.tx() as conn:
        row = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
        if row is None or row["owner_id"] != owner_id:
            raise NotFoundError("Evento não encontrado")
        if row["cancelled"]:
            raise ValidationError("Evento cancelado não pode ser publicado")
        conn.execute(
            "UPDATE events SET status = 'publicado' WHERE id = ?", (event_id,)
        )
    return get_event(event_id)
