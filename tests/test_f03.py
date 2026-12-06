"""Testes do contrato F03: compra pendente, vagas, códigos e concorrência."""

import threading
import unittest
from datetime import datetime, timedelta, timezone

from app import events, seed, store, tickets

from .helpers import call, client, reset_db, start_server, stop_server


def future(days=40):
    return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()


def ids():
    conn = store.connect()
    rows = conn.execute("SELECT id, email FROM users").fetchall()
    conn.close()
    return {row["email"]: row["id"] for row in rows}


class TestF03(unittest.TestCase):
    def setUp(self):
        reset_db()
        seed.run()
        found = ids()
        self.org = found["orgA@catraca.test"]
        self.user = found["ana@catraca.test"]

    def _event(self, capacity=2, price=10000):
        event = events.create_event(self.org, "Show", future(), "Bar", capacity, price)
        return events.publish_event(self.org, event["id"])

    def test_compra_pendente_ocupa_e_recusa_libera(self):
        event = self._event(2)
        self.assertEqual(tickets.available_seats(event), 2)
        ticket = tickets.create_ticket(event["id"], "ana@example.com", "4000000000000001", self.user)
        self.assertEqual(ticket["status"], "pending")
        self.assertEqual(tickets.available_seats(event), 1)
        tickets.set_ticket_status(ticket["id"], "declined", allowed_from={"pending"})
        self.assertEqual(tickets.available_seats(event), 2)

    def test_sold_out_e_cartao_invalido(self):
        event = self._event(1)
        tickets.create_ticket(event["id"], "a@example.com", "4000000000000001")
        with self.assertRaises(tickets.PurchaseError) as ctx:
            tickets.create_ticket(event["id"], "b@example.com", "4000000000000001")
        self.assertEqual(ctx.exception.code, "sold_out")
        with self.assertRaises(tickets.PurchaseError) as ctx:
            tickets.create_ticket(event["id"], "b@example.com", "123")
        self.assertEqual(ctx.exception.code, "invalid_request")
        self.assertEqual(len(tickets.list_tickets_for_event(event["id"])), 1)

    def test_codigo_unico_e_preco_congelado(self):
        event = self._event(3, 10000)
        first = tickets.create_ticket(event["id"], "a@example.com", "4000000000000001")
        events.update_event(self.org, event["id"], price_cents=15000)
        second = tickets.create_ticket(event["id"], "b@example.com", "4000000000000001")
        self.assertNotEqual(first["code"], second["code"])
        self.assertEqual((first["price_cents"], second["price_cents"]), (10000, 15000))

    def test_http_compra_e_meus_ingressos(self):
        httpd, base = start_server()
        try:
            org = client()
            call(org, base + "/login", {"email": "orgA@catraca.test", "password": "senha123"})
            call(
                org,
                base + "/org/events/create",
                {"name": "Vitrine Show", "startsAt": future(), "location": "Bar",
                 "capacity": "2", "price": "100,00"},
            )
            conn = store.connect()
            event_id = conn.execute("SELECT id FROM events WHERE name='Vitrine Show'").fetchone()["id"]
            conn.close()
            call(org, base + "/org/events/%s/publish" % event_id, {})

            participant = client()
            call(
                participant,
                base + "/login",
                {"email": "ana@catraca.test", "password": "senha123"},
            )
            status, body, _ = call(participant, base + "/")
            self.assertEqual(status, 200)
            self.assertIn("Vitrine Show", body)
            status, _, _ = call(
                participant, base + "/buy/" + event_id, {"cardNumber": "4000000000000001"}
            )
            self.assertEqual(status, 303)
            status, body, _ = call(participant, base + "/my-tickets")
            self.assertEqual(status, 200)
            self.assertIn("Vitrine Show", body)
            self.assertTrue("pendente" in body or "confirmado" in body)
            ticket = tickets.list_tickets_for_event(event_id)[0]
            self.assertIn(ticket["code"], body)

            # segunda vaga ocupada -> terceira compra recebe "Ingressos esgotados"
            call(participant, base + "/buy/" + event_id, {"cardNumber": "4000000000000001"})
            status, body, _ = call(
                participant, base + "/buy/" + event_id, {"cardNumber": "4000000000000001"}
            )
            self.assertEqual(status, 409)
            self.assertIn("Ingressos esgotados", body)
        finally:
            stop_server(httpd)

    def test_concorrencia_30_compras_em_duas_rodadas(self):
        for _ in range(2):
            event = self._event(5)
            barrier = threading.Barrier(30)
            outcomes = []

            def attempt(index):
                barrier.wait()
                try:
                    tickets.create_ticket(
                        event["id"], "carga%d@example.com" % index, "4000000000000001"
                    )
                    return "202"
                except tickets.PurchaseError as error:
                    return error.code

            threads = [threading.Thread(target=lambda i=i: outcomes.append(attempt(i))) for i in range(30)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
            self.assertEqual(outcomes.count("202"), 5)
            self.assertEqual(outcomes.count("sold_out"), 25)
            self.assertEqual(tickets.occupied_seats(event["id"]), 5)


if __name__ == "__main__":
    unittest.main()
