"""Testes do contrato F06: mensagens do R10 e painel do organizador."""

import re
import unittest
from datetime import datetime, timedelta, timezone

from app import events, seed, store, tickets
from app.fragments import f06_dashboard
from app.routes import f06_checkin

from .helpers import call, client, reset_db, start_server, stop_server


def future(days=40):
    return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()


def ids():
    conn = store.connect()
    rows = conn.execute("SELECT id, email FROM users").fetchall()
    conn.close()
    return {row["email"]: row["id"] for row in rows}


class TestF06(unittest.TestCase):
    def setUp(self):
        reset_db()
        seed.run()
        found = ids()
        self.a = found["orgA@catraca.test"]
        self.user = found["ana@catraca.test"]

    def _event(self, name="Evento F06", owner=None, capacity=8, price=10000):
        owner = owner or self.a
        event = events.create_event(owner, name, future(), "Bar", capacity, price)
        return events.publish_event(owner, event["id"])

    def _ticket(self, event, status="pending", checked_in=False,
                buyer_user_id=None, price_cents=None):
        ticket = tickets.create_ticket(
            event["id"], "ana@example.com", "4000000000000001", buyer_user_id
        )
        if price_cents is not None:
            with store.LOCK, store.tx() as conn:
                conn.execute(
                    "UPDATE tickets SET price_cents = ? WHERE id = ?",
                    (price_cents, ticket["id"]),
                )
        tickets.set_ticket_status(ticket["id"], status)
        if checked_in:
            tickets.mark_check_in(ticket["id"])
        return tickets.get_ticket(ticket["id"])

    def _cancel(self, event):
        with store.LOCK, store.tx() as conn:
            conn.execute("UPDATE events SET cancelled = 1 WHERE id = ?", (event["id"],))
        return events.get_event(event["id"])

    def _metric(self, html, key):
        match = re.search(r"data-f06='%s'>(.*?)</td>" % re.escape(key), html)
        self.assertIsNotNone(match, "métrica %s ausente no painel" % key)
        return match.group(1)

    def test_mensagens_r10_em_ordem(self):
        event = self._event("Evento R10")
        other = self._event("Outro evento")
        confirmed = self._ticket(event, "confirmed")
        pending = self._ticket(event, "pending")
        used = self._ticket(event, "confirmed", checked_in=True)
        foreign = self._ticket(other, "confirmed")

        mensagens = [
            (f06_checkin.checkin(event["id"], "ZZZZZZZZ", self.a),
             "Ingresso inválido para este evento"),
            (f06_checkin.checkin(event["id"], foreign["code"], self.a),
             "Ingresso inválido para este evento"),
            (f06_checkin.checkin(event["id"], pending["code"], self.a),
             "Ingresso não confirmado"),
            (f06_checkin.checkin(event["id"], used["code"], self.a),
             "Ingresso já utilizado"),
            (f06_checkin.checkin(event["id"], confirmed["code"], self.a),
             "Entrada liberada"),
        ]
        for actual, expected in mensagens:
            self.assertEqual(actual, expected)

        # O código inválido vem antes mesmo do evento cancelado; um código
        # válido em evento cancelado recebe "Evento cancelado" e não marca check-in.
        cancelled = self._event("Evento cancelado R10")
        ticket = self._ticket(cancelled, "confirmed")
        cancelled = self._cancel(cancelled)
        self.assertEqual(
            f06_checkin.checkin(cancelled["id"], "ZZZZZZZZ", self.a),
            "Ingresso inválido para este evento",
        )
        self.assertEqual(
            f06_checkin.checkin(cancelled["id"], ticket["code"], self.a),
            "Evento cancelado",
        )
        self.assertEqual(tickets.get_ticket(ticket["id"])["checked_in"], 0)
        self.assertEqual(tickets.get_ticket(used["id"])["checked_in"], 1)

    def test_checkin_nao_confirmado(self):
        event = self._event()
        pending = self._ticket(event, "pending")
        declined = self._ticket(event, "declined")
        for ticket in (pending, declined):
            self.assertEqual(
                f06_checkin.checkin(event["id"], ticket["code"], self.a),
                "Ingresso não confirmado",
            )
            self.assertEqual(tickets.get_ticket(ticket["id"])["checked_in"], 0)

    def test_checkin_duplicado(self):
        event = self._event()
        ticket = self._ticket(event, "confirmed", buyer_user_id=self.user)

        self.assertEqual(
            f06_checkin.checkin(event["id"], ticket["code"], self.a), "Entrada liberada"
        )
        after = tickets.get_ticket(ticket["id"])
        self.assertEqual((after["status"], after["checked_in"]), ("confirmed", 1))

        self.assertEqual(
            f06_checkin.checkin(event["id"], ticket["code"], self.a),
            "Ingresso já utilizado",
        )
        again = tickets.get_ticket(ticket["id"])
        self.assertEqual((again["status"], again["checked_in"]), ("confirmed", 1))

    def test_painel_contagens(self):
        event = self._event(capacity=8)
        # Compra da vitrine (buyer_user_id preenchido) e da API (None).
        self._ticket(event, "confirmed", buyer_user_id=self.user)
        self._ticket(event, "confirmed", buyer_user_id=None)
        self._ticket(event, "confirmed", checked_in=True, buyer_user_id=None)
        self._ticket(event, "pending", buyer_user_id=None)
        self._ticket(event, "pending", buyer_user_id=self.user)
        self._ticket(event, "declined", buyer_user_id=None)
        self._ticket(event, "refunded", buyer_user_id=None)

        html = f06_dashboard.render(events.get_event(event["id"]), {"role": "organizador"})
        self.assertEqual(self._metric(html, "confirmed"), "3")
        self.assertEqual(self._metric(html, "pending"), "2")
        self.assertEqual(self._metric(html, "checkins"), "1")
        self.assertEqual(self._metric(html, "available"), "3")
        self.assertEqual(self._metric(html, "revenue"), "R$ 300,00")
        self.assertEqual(self._metric(html, "refunded"), "1")
        for label in ("Confirmados", "Pendentes", "Check-ins",
                      "Vagas disponíveis", "Receita", "Estornados"):
            self.assertIn(label, html)

        cancelled = self._cancel(event)
        html = f06_dashboard.render(cancelled, {"role": "organizador"})
        self.assertEqual(self._metric(html, "available"), "0")

    def test_receita_preco_pago(self):
        event = self._event("Preço antigo", capacity=4, price=10000)
        self._ticket(event, "confirmed", buyer_user_id=self.user)  # R$ 100,00
        events.update_event(self.a, event["id"], price_cents=15000)
        self._ticket(event, "confirmed", buyer_user_id=None)       # R$ 150,00
        refunded = self._ticket(event, buyer_user_id=None)
        tickets.set_ticket_status(refunded["id"], "refunded")       # não conta

        html = f06_dashboard.render(events.get_event(event["id"]), {"role": "organizador"})
        self.assertEqual(self._metric(html, "revenue"), "R$ 250,00")
        self.assertNotIn("R$ 400,00", html)

    def test_mensagem_abaixo_do_campo(self):
        httpd, base = start_server()
        try:
            a = client()
            call(a, base + "/login", {"email": "orgA@catraca.test", "password": "senha123"})
            owner_id = ids()["orgA@catraca.test"]
            event = self._event("Check-in HTTP", owner=owner_id, capacity=2)
            ticket = self._ticket(event, "confirmed", buyer_user_id=None)

            f06_dashboard.set_message(event["id"], "Entrada liberada")
            fragment = f06_dashboard.render(events.get_event(event["id"]), {"role": "organizador"})
            self.assertLess(fragment.index("name='code'"), fragment.index("Entrada liberada"))

            status, body, _ = call(
                a, base + "/org/events/%s/checkin" % event["id"], {"code": ticket["code"]}
            )
            self.assertEqual(status, 200)
            self.assertIn("Check-in HTTP", body)
            self.assertIn("Entrada liberada", body)
            self.assertIn("Confirmados", body)
            self.assertEqual(tickets.get_ticket(ticket["id"])["checked_in"], 1)

            status, body, _ = call(
                a, base + "/org/events/%s/checkin" % event["id"], {"code": ticket["code"]}
            )
            self.assertEqual(status, 200)
            self.assertIn("Ingresso já utilizado", body)
        finally:
            stop_server(httpd)

    def test_evento_cancelado_sem_campo(self):
        httpd, base = start_server()
        try:
            a = client()
            call(a, base + "/login", {"email": "orgA@catraca.test", "password": "senha123"})
            owner_id = ids()["orgA@catraca.test"]
            event = self._event("Cancelado F06", owner=owner_id)
            ticket = self._ticket(event, "confirmed", buyer_user_id=None)
            self._cancel(event)

            status, body, _ = call(a, base + "/org/events/" + event["id"])
            self.assertEqual(status, 200)
            self.assertIn("<p><strong>Evento cancelado</strong></p>", body)
            self.assertNotIn("name='code'", body)

            status, body, _ = call(
                a, base + "/org/events/%s/checkin" % event["id"], {"code": ticket["code"]}
            )
            self.assertEqual(status, 200)
            self.assertIn("Evento cancelado", body)
            self.assertEqual(tickets.get_ticket(ticket["id"])["checked_in"], 0)
        finally:
            stop_server(httpd)

    def test_isolamento(self):
        httpd, base = start_server()
        try:
            a = client()
            call(a, base + "/login", {"email": "orgA@catraca.test", "password": "senha123"})
            b = client()
            call(b, base + "/login", {"email": "orgB@catraca.test", "password": "senha123"})
            participant = client()
            call(
                participant,
                base + "/login",
                {"email": "ana@catraca.test", "password": "senha123"},
            )
            visitor = client()

            owner_id = ids()["orgA@catraca.test"]
            event = self._event("Secreto de A", owner=owner_id, capacity=2)
            ticket = self._ticket(event, "confirmed", buyer_user_id=None)
            url = base + "/org/events/" + event["id"]
            checkin_url = url + "/checkin"

            status, body, _ = call(a, url)
            self.assertEqual(status, 200)
            self.assertIn("Secreto de A", body)

            for opener in (b, participant, visitor):
                status, body, _ = call(opener, url)
                self.assertNotEqual(status, 200)
                self.assertNotIn("Secreto de A", body)
                self.assertNotIn(ticket["code"], body)

                status, body, _ = call(
                    opener, checkin_url, {"code": ticket["code"]}
                )
                self.assertNotEqual(status, 200)
                self.assertNotIn("Secreto de A", body)
                self.assertNotIn(ticket["code"], body)
            self.assertEqual(tickets.get_ticket(ticket["id"])["checked_in"], 0)
        finally:
            stop_server(httpd)


if __name__ == "__main__":
    unittest.main()
