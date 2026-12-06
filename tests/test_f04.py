"""Testes do contrato F04: gateway simulado e liquidação condicional."""

import time
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

from app import config, events, gateway, seed, store, tickets

from .helpers import reset_db


def future():
    return (datetime.now(timezone.utc) + timedelta(days=40)).isoformat()


class TestF04(unittest.TestCase):
    def setUp(self):
        reset_db()
        seed.run()
        conn = store.connect()
        self.org = conn.execute(
            "SELECT id FROM users WHERE email='orgA@catraca.test'"
        ).fetchone()["id"]
        conn.close()
        event = events.create_event(self.org, "Gateway", future(), "Bar", 5, 10000)
        self.event = events.publish_event(self.org, event["id"])

    def _pending(self, last4):
        return tickets.create_ticket(
            self.event["id"], "gateway@example.com", "400000000000" + last4
        )

    def test_tabela_atrasos_e_decisao(self):
        with mock.patch.object(config, "fast_gateway", return_value=False), mock.patch.object(
            gateway.random, "uniform", side_effect=lambda low, high: (low + high) / 2
        ) as uniform:
            self.assertEqual(gateway.delay_for("0001"), 3.5)
            self.assertEqual(gateway.delay_for("0002"), 3.5)
            self.assertEqual(gateway.delay_for("0003"), 35.0)
            self.assertEqual(gateway.delay_for("0004"), 35.0)
            self.assertEqual(gateway.delay_for("9999"), 3.5)
            self.assertEqual(uniform.call_count, 5)
        self.assertTrue(gateway.approved("0001"))
        self.assertTrue(gateway.approved("0003"))
        self.assertFalse(gateway.approved("0002"))
        self.assertFalse(gateway.approved("0004"))
        self.assertFalse(gateway.approved("9999"))

    def test_modo_acelerado(self):
        with mock.patch.object(config, "fast_gateway", return_value=True):
            self.assertEqual(gateway.delay_for("0003"), 0.05)

    def test_aprovacao_e_recusa(self):
        approved = self._pending("0001")
        declined = self._pending("0002")
        self.assertEqual(tickets.available_seats(self.event), 3)
        self.assertEqual(gateway.resolve(approved["id"], "0001")["status"], "confirmed")
        self.assertEqual(gateway.resolve(declined["id"], "0002")["status"], "declined")
        self.assertEqual(tickets.available_seats(self.event), 4)

    def test_resposta_tardia_ignorada(self):
        pending = self._pending("0003")
        with store.tx() as conn:
            conn.execute("UPDATE events SET cancelled = 1 WHERE id = ?", (self.event["id"],))
            conn.execute(
                "UPDATE tickets SET status = 'cancelled' WHERE id = ?", (pending["id"],)
            )
        self.assertIsNone(gateway.resolve(pending["id"], "0003"))
        self.assertEqual(tickets.get_ticket(pending["id"])["status"], "cancelled")

    def test_recuperacao_de_pendentes(self):
        pending = self._pending("0001")
        with mock.patch.object(gateway, "delay_for", return_value=0.01):
            self.assertEqual(gateway.recover_pending(), 1)
        deadline = time.time() + 2
        while time.time() < deadline:
            if tickets.get_ticket(pending["id"])["status"] == "confirmed":
                break
            time.sleep(0.02)
        self.assertEqual(tickets.get_ticket(pending["id"])["status"], "confirmed")


if __name__ == "__main__":
    unittest.main()
