"""Testes do contrato F07: cancelamento atômico, irreversível e sem estorno tardio."""

import unittest
from datetime import datetime, timedelta, timezone

from app import cancellation, events, gateway, seed, store, tickets
from app.fragments import f07_cancel

from .helpers import call, client, start_server, stop_server


def future(days=40):
    return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()


class TestF07(unittest.TestCase):
    def setUp(self):
        # start_server() já zera o banco e roda a semente; os dados de cada
        # teste são criados depois disso para não serem apagados pela subida.
        self.httpd, self.base = start_server()
        tickets.set_gateway_hook(None)
        seed.run()
        conn = store.connect()
        self.owner_a = conn.execute(
            "SELECT id FROM users WHERE email='orgA@catraca.test'"
        ).fetchone()["id"]
        self.owner_b = conn.execute(
            "SELECT id FROM users WHERE email='orgB@catraca.test'"
        ).fetchone()["id"]
        conn.close()
        created = events.create_event(
            self.owner_a, "Jazz no Porão", future(), "Bar do A", 5, 10000
        )
        self.event = events.publish_event(self.owner_a, created["id"])

    def tearDown(self):
        stop_server(self.httpd)

    def _ticket(self, last4="0001"):
        return tickets.create_ticket(
            self.event["id"], "ana@catraca.test", "400000000000" + last4
        )

    def _statuses(self):
        return {
            row["id"]: row["status"]
            for row in tickets.list_tickets_for_event(self.event["id"])
        }

    def _login(self, email):
        session = client()
        call(session, self.base + "/login", {"email": email, "password": "senha123"})
        return session

    def test_cancelamento_atomico_converte_ingressos(self):
        confirmed = self._ticket("0001")
        self.assertIsNotNone(gateway.resolve(confirmed["id"], "0001"))
        pending = self._ticket("0003")
        declined = self._ticket("0002")
        tickets.set_ticket_status(declined["id"], "declined")
        already_refunded = self._ticket("0001")
        tickets.set_ticket_status(already_refunded["id"], "refunded")

        updated = cancellation.cancel_event(self.owner_a, self.event["id"])

        self.assertEqual(updated["cancelled"], 1)
        statuses = self._statuses()
        self.assertEqual(statuses[confirmed["id"]], "refunded")
        self.assertEqual(statuses[pending["id"]], "cancelled")
        self.assertEqual(statuses[declined["id"]], "declined")
        self.assertEqual(statuses[already_refunded["id"]], "refunded")
        self.assertEqual(tickets.available_seats(updated), 0)

    def test_irreversibilidade_e_rascunho_nao_cancelavel(self):
        draft = events.create_event(self.owner_a, "Rascunho", future(), "Bar", 5, 10000)
        with self.assertRaises(cancellation.CancellationError) as error:
            cancellation.cancel_event(self.owner_a, draft["id"])
        self.assertEqual(error.exception.code, "not_cancellable")
        self.assertEqual(events.get_event(draft["id"])["cancelled"], 0)

        ticket = self._ticket("0001")
        gateway.resolve(ticket["id"], "0001")
        cancellation.cancel_event(self.owner_a, self.event["id"])

        with self.assertRaises(events.ValidationError):
            events.update_event(self.owner_a, self.event["id"], name="Alterado")
        with self.assertRaises(events.ValidationError):
            events.publish_event(self.owner_a, self.event["id"])
        with self.assertRaises(cancellation.CancellationError) as error:
            cancellation.cancel_event(self.owner_a, self.event["id"])
        self.assertEqual(error.exception.code, "not_cancellable")

        after = events.get_event(self.event["id"])
        self.assertEqual(after["name"], "Jazz no Porão")
        self.assertEqual(after["cancelled"], 1)
        self.assertEqual(tickets.get_ticket(ticket["id"])["status"], "refunded")

    def test_sai_da_vitrine_e_compra_recusada(self):
        self.assertIn(self.event["id"], [e["id"] for e in events.list_public_events()])
        visitor = client()
        _, before, _ = call(visitor, self.base + "/")
        self.assertIn("Jazz no Porão", before)

        org = self._login("orgA@catraca.test")
        _, detail, _ = call(org, self.base + "/org/events/" + self.event["id"])
        self.assertIn("Cancelar evento", detail)

        status, _, headers = call(
            org, self.base + "/org/events/" + self.event["id"] + "/cancel", data={}
        )
        self.assertEqual(status, 303)
        self.assertEqual(
            headers.get("Location"),
            "/org/events/%s?msg=Evento+cancelado" % self.event["id"],
        )

        _, after, _ = call(visitor, self.base + "/")
        self.assertNotIn("Jazz no Porão", after)
        self.assertNotIn(self.event["id"], [e["id"] for e in events.list_public_events()])
        self.assertEqual(tickets.available_seats(events.get_event(self.event["id"])), 0)

        with self.assertRaises(tickets.PurchaseError) as error:
            tickets.create_ticket(self.event["id"], "ana@catraca.test", "4000000000000001")
        self.assertEqual(error.exception.code, "event_not_available")

        participant = self._login("ana@catraca.test")
        status, _, _ = call(
            participant,
            self.base + "/buy/" + self.event["id"],
            {"cardNumber": "4000000000000001"},
        )
        self.assertEqual(status, 404)

    def test_resposta_tardia_do_gateway_ignorada(self):
        arrivals = []
        tickets.set_gateway_hook(lambda ticket_id, last4: arrivals.append((ticket_id, last4)))
        try:
            pending = self._ticket("0003")
            confirmed = self._ticket("0001")
            gateway.resolve(confirmed["id"], "0001")
            cancellation.cancel_event(self.owner_a, self.event["id"])

            self.assertEqual(arrivals, [(pending["id"], "0003"), (confirmed["id"], "0001")])
            for ticket_id, last4 in arrivals:
                self.assertIsNone(gateway.resolve(ticket_id, last4))

            statuses = self._statuses()
            self.assertEqual(statuses[pending["id"]], "cancelled")
            self.assertEqual(statuses[confirmed["id"]], "refunded")
            revenue = sum(
                row["price_cents"]
                for row in tickets.list_tickets_for_event(self.event["id"])
                if row["status"] == "confirmed"
            )
            self.assertEqual(revenue, 0)
        finally:
            tickets.set_gateway_hook(None)

    def test_painel_com_receita_zero_e_um_estornado(self):
        confirmed = self._ticket("0001")
        gateway.resolve(confirmed["id"], "0001")
        tickets.mark_check_in(confirmed["id"])
        self._ticket("0003")

        cancellation.cancel_event(self.owner_a, self.event["id"])
        rows = tickets.list_tickets_for_event(self.event["id"])

        self.assertEqual(sum(1 for row in rows if row["status"] == "confirmed"), 0)
        self.assertEqual(sum(1 for row in rows if row["status"] == "pending"), 0)
        self.assertEqual(
            sum(1 for row in rows if row["status"] == "confirmed" and row["checked_in"]), 0
        )
        self.assertEqual(
            sum(row["price_cents"] for row in rows if row["status"] == "confirmed"), 0
        )
        self.assertEqual(sum(1 for row in rows if row["status"] == "refunded"), 1)
        self.assertEqual(tickets.available_seats(events.get_event(self.event["id"])), 0)

        org = self._login("orgA@catraca.test")
        status, body, _ = call(org, self.base + "/org/events/" + self.event["id"])
        self.assertEqual(status, 200)
        self.assertIn("Evento cancelado", body)
        self.assertNotIn("Cancelar evento", body)
        self.assertNotIn("Salvar alterações", body)
        self.assertNotIn("Publicar evento", body)

    def test_isolamento_por_owner(self):
        with self.assertRaises(cancellation.CancellationError) as error:
            cancellation.cancel_event(self.owner_b, self.event["id"])
        self.assertEqual(error.exception.code, "not_owner")
        with self.assertRaises(cancellation.CancellationError) as error:
            cancellation.cancel_event(self.owner_a, "evt_inexistente")
        self.assertEqual(error.exception.code, "not_found")
        self.assertEqual(events.get_event(self.event["id"])["cancelled"], 0)

        other = self._login("orgB@catraca.test")
        status, body, _ = call(
            other, self.base + "/org/events/" + self.event["id"] + "/cancel", data={}
        )
        self.assertEqual(status, 404)
        self.assertNotIn("Jazz no Porão", body)
        self.assertEqual(events.get_event(self.event["id"])["cancelled"], 0)

        visitor = client()
        status, _, headers = call(
            visitor, self.base + "/org/events/" + self.event["id"] + "/cancel", data={}
        )
        self.assertEqual(status, 303)
        self.assertTrue(headers.get("Location").endswith("/login"))

    def test_fragmento_apenas_para_evento_publicado_e_vivo(self):
        user = {"id": self.owner_a, "role": "organizador"}
        html = f07_cancel.render(self.event, user)
        self.assertIn("Cancelar evento", html)
        self.assertIn("/org/events/%s/cancel" % self.event["id"], html)

        draft = events.create_event(self.owner_a, "Rascunho", future(), "Bar", 5, 10000)
        self.assertEqual(f07_cancel.render(draft, user), "")
        cancelled = cancellation.cancel_event(self.owner_a, self.event["id"])
        self.assertEqual(f07_cancel.render(cancelled, user), "")


if __name__ == "__main__":
    unittest.main()
