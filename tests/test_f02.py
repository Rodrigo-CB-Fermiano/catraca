"""Testes do contrato F02: regras de evento e isolamento do organizador."""

import unittest
from datetime import datetime, timedelta, timezone

from app import events, seed, store

from .helpers import call, client, reset_db, start_server, stop_server


def future(days=40):
    return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()


def past():
    return (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()


def org_ids():
    conn = store.connect()
    rows = conn.execute(
        "SELECT id, email FROM users WHERE role='organizador' ORDER BY email"
    ).fetchall()
    conn.close()
    return {row["email"]: row["id"] for row in rows}


class TestF02(unittest.TestCase):
    def setUp(self):
        reset_db()
        seed.run()
        self.a = org_ids()["orgA@catraca.test"]
        self.b = org_ids()["orgB@catraca.test"]

    def test_criacao_rascunho_e_publicacao(self):
        event = events.create_event(self.a, "Jazz no Porão", future(), "Bar", 5, 10000)
        self.assertEqual(event["status"], "rascunho")
        self.assertEqual(event["cancelled"], 0)
        self.assertNotIn(event["id"], [e["id"] for e in events.list_public_events()])
        events.publish_event(self.a, event["id"])
        self.assertIn(event["id"], [e["id"] for e in events.list_public_events()])

    def test_data_passado_rejeitada(self):
        with self.assertRaises(events.ValidationError):
            events.create_event(self.a, "Antigo", past(), "Bar", 5, 10000)
        event = events.create_event(self.a, "Novo", future(), "Bar", 5, 10000)
        with self.assertRaises(events.ValidationError):
            events.update_event(self.a, event["id"], starts_at=past())
        self.assertEqual(events.get_event(event["id"])["starts_at"], event["starts_at"])

    def test_lotacao_e_preco(self):
        with self.assertRaises(events.ValidationError):
            events.create_event(self.a, "Zero", future(), "Bar", 0, 10000)
        with self.assertRaises(events.ValidationError):
            events.create_event(self.a, "Preco", future(), "Bar", 2, 0)
        event = events.create_event(self.a, "Novo", future(), "Bar", 2, 10000)
        bigger = events.update_event(self.a, event["id"], capacity=10, price_cents=15000)
        self.assertEqual((bigger["capacity"], bigger["price_cents"]), (10, 15000))

    def test_isolamento_por_owner(self):
        event = events.create_event(self.a, "Secreto", future(), "Bar", 2, 10000)
        with self.assertRaises(events.NotFoundError):
            events.update_event(self.b, event["id"], name="Hackeado")
        with self.assertRaises(events.NotFoundError):
            events.publish_event(self.b, event["id"])
        self.assertEqual(events.get_event(event["id"])["name"], "Secreto")

    def test_http_isolamento_e_pagina_propria(self):
        httpd, base = start_server()
        try:
            a = client()
            call(a, base + "/login", {"email": "orgA@catraca.test", "password": "senha123"})
            status, _, _ = call(
                a,
                base + "/org/events/create",
                {
                    "name": "Evento A",
                    "startsAt": future(),
                    "location": "Bar do A",
                    "capacity": "2",
                    "price": "100,00",
                },
            )
            self.assertEqual(status, 303)
            conn = store.connect()
            row = conn.execute("SELECT id FROM events WHERE name='Evento A'").fetchone()
            conn.close()
            event_id = row["id"]

            status, body, _ = call(a, base + "/org/events/" + event_id)
            self.assertEqual(status, 200)
            self.assertIn("Evento A", body)
            self.assertIn("Bar do A", body)

            b = client()
            call(b, base + "/login", {"email": "orgB@catraca.test", "password": "senha123"})
            status, body, _ = call(b, base + "/org/events/" + event_id)
            self.assertEqual(status, 404)
            self.assertNotIn("Evento A", body)
            self.assertNotIn("Bar do A", body)

            visitor = client()
            status, _, _ = call(visitor, base + "/org/events/" + event_id)
            self.assertEqual(status, 303)
        finally:
            stop_server(httpd)


if __name__ == "__main__":
    unittest.main()
