"""Testes do contrato F05: API de parceiros, erros e concorrência."""

import json
import threading
import unittest
from datetime import datetime, timedelta, timezone

from app import config, events, seed, store, tickets

from .helpers import call, client, reset_db, start_server, stop_server

_DEFAULT = object()
BODY = {"buyerEmail": "ana@example.com", "cardNumber": "4000000000000001"}


def future(days=30):
    return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()


class TestF05(unittest.TestCase):
    def setUp(self):
        self.httpd, self.base = start_server()
        seed.run()
        # O contrato F05 não depende do tempo do gateway (F04); congela a
        # liquidação para que `pending` e as vagas sejam determinísticos.
        tickets.set_gateway_hook(None)
        conn = store.connect()
        self.org = conn.execute(
            "SELECT id FROM users WHERE email='orgA@catraca.test'"
        ).fetchone()["id"]
        conn.close()
        self.headers = {"X-Api-Key": config.api_key(), "Content-Type": "application/json"}

    def tearDown(self):
        stop_server(self.httpd)

    def _event(self, name="Show", capacity=2, price=10000, status="publicado",
               cancelled=False, days=30):
        event = events.create_event(self.org, name, future(days), "Bar", capacity, price)
        if status == "publicado":
            event = events.publish_event(self.org, event["id"])
        if cancelled:
            with store.tx() as conn:
                conn.execute("UPDATE events SET cancelled = 1 WHERE id = ?", (event["id"],))
        return events.get_event(event["id"])

    def _headers(self, value):
        return self.headers if value is _DEFAULT else value

    def _get(self, path, headers=_DEFAULT):
        return call(client(), self.base + path, headers=self._headers(headers))

    def _purchase(self, event_id, body=BODY, headers=_DEFAULT):
        payload = body if isinstance(body, str) else json.dumps(body)
        return call(
            client(),
            self.base + "/api/partner/events/%s/purchases" % event_id,
            data=payload,
            method="POST",
            headers=self._headers(headers),
        )

    def test_chave_obrigatoria_e_invalida_nas_tres_rotas(self):
        cases = [
            ("GET", "/api/partner/events", None),
            ("POST", "/api/partner/events/evt_inexistente/purchases", None),
            ("GET", "/api/partner/tickets/tkt_inexistente", None),
        ]
        for method, path, _ in cases:
            for headers in (None, {}, {"X-Api-Key": "chave-errada"}):
                if method == "POST":
                    status, text, _ = self._purchase("evt_inexistente", BODY, headers)
                else:
                    status, text, _ = self._get(path, headers)
                self.assertEqual(status, 401, (path, headers))
                self.assertEqual(json.loads(text), {"error": "unauthorized"})

    def test_listagem_somente_publicados_e_nao_cancelados(self):
        self._event("Rascunho", status="rascunho", days=1)
        published = self._event("Jazz", capacity=3, price=12345, days=3)
        other = self._event("Rock", capacity=1, price=5000, days=5)
        self._event("Cancelado", days=7, cancelled=True)

        status, text, _ = self._get("/api/partner/events")
        self.assertEqual(status, 200)
        rows = json.loads(text)
        self.assertEqual([row["id"] for row in rows], [published["id"], other["id"]])
        self.assertEqual(
            rows[0],
            {
                "id": published["id"],
                "name": "Jazz",
                "startsAt": published["starts_at"],
                "priceCents": 12345,
                "availableSeats": 3,
            },
        )
        self.assertEqual(rows[1]["availableSeats"], 1)

        status, _, _ = self._purchase(published["id"])
        self.assertEqual(status, 202)
        status, text, _ = self._get("/api/partner/events")
        rows = json.loads(text)
        self.assertEqual(rows[0]["availableSeats"], 2)

    def test_compra_202_e_ingresso_pendente(self):
        event = self._event("Show", capacity=2, price=10000)
        status, text, _ = self._purchase(event["id"])
        self.assertEqual(status, 202)
        data = json.loads(text)
        self.assertEqual(set(data), {"ticketId", "code", "status"})
        self.assertEqual(data["status"], "pending")
        self.assertTrue(data["ticketId"].startswith("tkt_"))
        self.assertEqual(len(data["code"]), 8)
        self.assertTrue(data["code"].isupper())

        ticket = tickets.get_ticket(data["ticketId"])
        self.assertIsNotNone(ticket)
        self.assertEqual(ticket["code"], data["code"])
        self.assertEqual(ticket["status"], "pending")
        self.assertEqual(ticket["event_id"], event["id"])
        self.assertEqual(ticket["buyer_email"], BODY["buyerEmail"])
        self.assertIsNone(ticket["buyer_user_id"])
        self.assertEqual(ticket["price_cents"], 10000)
        self.assertEqual(tickets.available_seats(event), 1)

    def test_ordem_dos_erros(self):
        missing = "evt_inexistente"
        invalid_bodies = [
            {},
            {"buyerEmail": BODY["buyerEmail"]},
            {"cardNumber": BODY["cardNumber"]},
            {"buyerEmail": "sem-arroba", "cardNumber": BODY["cardNumber"]},
            {"buyerEmail": "ana espaco@example.com", "cardNumber": BODY["cardNumber"]},
            {"buyerEmail": BODY["buyerEmail"], "cardNumber": "123456789012345"},
        ]
        for body in invalid_bodies:
            status, text, _ = self._purchase(missing, body)
            self.assertEqual(status, 422)
            self.assertEqual(json.loads(text), {"error": "invalid_request"})
        status, text, _ = self._purchase(missing, "{json quebrado")
        self.assertEqual(status, 422)
        self.assertEqual(json.loads(text), {"error": "invalid_request"})

        draft = self._event("Rascunho", status="rascunho")
        cancelled = self._event("Cancelado", cancelled=True)
        for event_id in (missing, draft["id"], cancelled["id"]):
            status, text, _ = self._purchase(event_id)
            self.assertEqual(status, 404, event_id)
            self.assertEqual(json.loads(text), {"error": "event_not_available"})
        self.assertEqual(tickets.list_tickets_for_event(draft["id"]), [])
        self.assertEqual(tickets.list_tickets_for_event(cancelled["id"]), [])

        sold = self._event("Esgotado", capacity=1)
        self.assertEqual(self._purchase(sold["id"])[0], 202)
        status, text, _ = self._purchase(sold["id"])
        self.assertEqual(status, 409)
        self.assertEqual(json.loads(text), {"error": "sold_out"})
        self.assertEqual(tickets.occupied_seats(sold["id"]), 1)

    def test_consulta_de_ingresso_e_checked_in(self):
        event = self._event("Consulta", capacity=1)
        status, text, _ = self._purchase(event["id"])
        self.assertEqual(status, 202)
        ticket_id = json.loads(text)["ticketId"]

        status, text, _ = self._get("/api/partner/tickets/" + ticket_id)
        self.assertEqual(status, 200)
        data = json.loads(text)
        self.assertEqual(
            set(data), {"ticketId", "code", "eventId", "status", "checkedIn"}
        )
        self.assertEqual(data["ticketId"], ticket_id)
        self.assertEqual(data["eventId"], event["id"])
        self.assertEqual(data["status"], "pending")
        self.assertIs(data["checkedIn"], False)

        tickets.mark_check_in(ticket_id)
        status, text, _ = self._get("/api/partner/tickets/" + ticket_id)
        self.assertEqual(status, 200)
        self.assertIs(json.loads(text)["checkedIn"], True)

    def test_ticket_inexistente(self):
        status, text, _ = self._get("/api/partner/tickets/tkt_inexistente")
        self.assertEqual(status, 404)
        self.assertEqual(json.loads(text), {"error": "ticket_not_found"})

    def test_concorrencia_30_compras_em_evento_de_lotacao_5(self):
        event = self._event("Concorrencia", capacity=5)
        barrier = threading.Barrier(30)
        outcomes = []

        def attempt(index):
            barrier.wait()
            try:
                opener = client()
                status, text, _ = call(
                    opener,
                    self.base + "/api/partner/events/%s/purchases" % event["id"],
                    data=json.dumps(
                        {
                            "buyerEmail": "carga%d@example.com" % index,
                            "cardNumber": "4000000000000001",
                        }
                    ),
                    method="POST",
                    headers=self.headers,
                )
                return status, json.loads(text)
            except Exception as error:  # falha de rede não some silenciosamente
                return 0, {"error": repr(error)}

        threads = [
            threading.Thread(target=lambda i=i: outcomes.append(attempt(i)))
            for i in range(30)
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        statuses = [status for status, _ in outcomes]
        self.assertEqual(len(statuses), 30)
        self.assertEqual(statuses.count(202), 5)
        self.assertEqual(statuses.count(409), 25)
        self.assertEqual(
            [body for status, body in outcomes if status == 409],
            [{"error": "sold_out"}] * 25,
        )
        self.assertEqual(tickets.occupied_seats(event["id"]), 5)
        status, text, _ = self._get("/api/partner/events")
        rows = json.loads(text)
        self.assertEqual(
            [row["availableSeats"] for row in rows if row["id"] == event["id"]], [0]
        )


if __name__ == "__main__":
    unittest.main()
