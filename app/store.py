"""Banco SQLite compartilhado e travamento de escrita de domínio."""

import os
import secrets
import sqlite3
import string
import threading
from contextlib import contextmanager

from . import config

# Um único travamento de processo serializa as operações de domínio que leem
# vagas e escrevem ingressos. O BEGIN IMMEDIATE protege contra outro processo.
LOCK = threading.RLock()

_ID_ALPHABET = string.ascii_lowercase + string.digits
_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def connect():
    conn = sqlite3.connect(config.db_path(), timeout=30, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=30000")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


@contextmanager
def tx():
    """Transação de escrita: BEGIN IMMEDIATE, commit ou rollback."""
    conn = connect()
    try:
        conn.execute("BEGIN IMMEDIATE")
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    path = config.db_path()
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    conn = connect()
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('participante','organizador')),
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS events (
                id TEXT PRIMARY KEY,
                owner_id TEXT NOT NULL,
                name TEXT NOT NULL,
                starts_at TEXT NOT NULL,
                location TEXT NOT NULL,
                capacity INTEGER NOT NULL CHECK (capacity >= 1),
                price_cents INTEGER NOT NULL CHECK (price_cents > 0),
                status TEXT NOT NULL CHECK (status IN ('rascunho','publicado')),
                cancelled INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY (owner_id) REFERENCES users(id)
            );
            CREATE INDEX IF NOT EXISTS idx_events_owner ON events(owner_id);
            CREATE INDEX IF NOT EXISTS idx_events_status ON events(status, cancelled);
            CREATE TABLE IF NOT EXISTS tickets (
                id TEXT PRIMARY KEY,
                code TEXT NOT NULL UNIQUE,
                event_id TEXT NOT NULL,
                buyer_email TEXT NOT NULL,
                buyer_user_id TEXT,
                price_cents INTEGER NOT NULL,
                status TEXT NOT NULL CHECK (status IN
                    ('pending','confirmed','declined','cancelled','refunded')),
                checked_in INTEGER NOT NULL DEFAULT 0,
                card_last4 TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (event_id) REFERENCES events(id)
            );
            CREATE INDEX IF NOT EXISTS idx_tickets_event ON tickets(event_id, status);
            CREATE INDEX IF NOT EXISTS idx_tickets_user ON tickets(buyer_user_id);
            """
        )
        conn.commit()
    finally:
        conn.close()


def new_id(prefix):
    return prefix + "_" + "".join(secrets.choice(_ID_ALPHABET) for _ in range(8))


def new_code():
    return "".join(secrets.choice(_CODE_ALPHABET) for _ in range(8))
