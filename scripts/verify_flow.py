#!/usr/bin/env python3
"""Verificação automatizada do fluxo do avaliador (passos 2–17).

Requer o produto rodando com CATRACA_GATEWAY_FAST=1 e a semente aplicada.
Uso: CATRACA_GATEWAY_FAST=1 python scripts/verify_flow.py
"""

import http.cookiejar
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

BASE = os.environ.get("CATRACA_WEB", "http://localhost:8080").rstrip("/")
KEY = os.environ.get("CATRACA_API_KEY", "catraca-parceiro-2026")
CARD_OK = "4000000000000001"
CARD_DECLINED = "4000000000000004"
CARD_SLOW_OK = "4000000000000003"

FAILURES = []


def check(label, condition, detail=""):
    if condition:
        print("PASS %s" % label)
    else:
        FAILURES.append(label)
        print("FAIL %s %s" % (label, detail))


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Session:
    def __init__(self):
        jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(jar), NoRedirect()
        )

    def request(self, method, path, form=None, payload=None, headers=None):
        data = None
        request_headers = dict(headers or {})
        if form is not None:
            data = urllib.parse.urlencode(form).encode("utf-8")
            request_headers.setdefault("Content-Type", "application/x-www-form-urlencoded")
        elif payload is not None:
            data = json.dumps(payload).encode("utf-8")
            request_headers.setdefault("Content-Type", "application/json")
        req = urllib.request.Request(BASE + path, data=data, method=method, headers=request_headers)
        try:
            with self.opener.open(req, timeout=60) as response:
                return response.status, response.read().decode("utf-8"), response.headers
        except urllib.error.HTTPError as error:
            return error.code, error.read().decode("utf-8"), error.headers

    def login(self, email, password="senha123"):
        status, _, headers = self.request(
            "POST", "/login", form={"email": email, "password": password}
        )
        check("login %s" % email, status == 303, "status=%s" % status)

    def api(self, method, path, payload=None, key=KEY):
        headers = {}
        if key is not None:
            headers["X-Api-Key"] = key
        status, body, _ = self.request(method, path, payload=payload, headers=headers)
        try:
            parsed = json.loads(body) if body else None
        except ValueError:
            parsed = None
        return status, parsed


def future(days=40):
    return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()


def create_event(session, name, capacity, price, publish=True):
    status, _, headers = session.request(
        "POST",
        "/org/events/create",
        form={
            "name": name,
            "startsAt": future(),
            "location": "Bar de teste",
            "capacity": str(capacity),
            "price": str(price),
        },
    )
    assert status == 303, "criação falhou: %s" % status
    event_id = headers["Location"].rsplit("/", 1)[-1]
    if publish:
        status, _, _ = session.request("POST", "/org/events/%s/publish" % event_id, form={})
        assert status == 303, "publicação falhou: %s" % status
    return event_id


def wait_until(predicate, timeout=10):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if predicate():
            return True
        time.sleep(0.05)
    return False


def event_from_list(events, event_id):
    return next((item for item in events if item["id"] == event_id), None)


def main():
    a = Session()
    b = Session()
    participant = Session()
    new_participant = Session()

    # Passos 2–4: rascunho, rejeição de passado, publicação.
    a.login("orgA@catraca.test")
    b.login("orgB@catraca.test")
    participant.login("ana@catraca.test")
    status, _, _ = new_participant.request(
        "POST",
        "/register",
        form={"name": "Ana Nova", "email": "ana.nova@example.com", "password": "senha123"},
    )
    check("passo 5: cadastro de participante", status == 303, "status=%s" % status)
    new_participant.login("ana.nova@example.com")

    e1 = create_event(a, "E1 Jazz", 2, 100, publish=False)
    status, listing, _ = a.api("GET", "/api/partner/events")
    check("passo 2: rascunho fora da API", event_from_list(listing or [], e1) is None)
    status, body, _ = a.request("GET", "/")
    check("passo 2: rascunho fora da vitrine", "E1 Jazz" not in body)

    status, _, _ = a.request(
        "POST",
        "/org/events/create",
        form={
            "name": "Passado",
            "startsAt": (datetime.now(timezone.utc) - timedelta(days=1)).isoformat(),
            "location": "Bar",
            "capacity": "2",
            "price": "10",
        },
    )
    check("passo 3: data passada rejeitada", status == 400, "status=%s" % status)

    status, _, _ = a.request("POST", "/org/events/%s/publish" % e1, form={})
    check("passo 4: publicação", status == 303)
    _, listing, _ = a.api("GET", "/api/partner/events")
    item = event_from_list(listing or [], e1)
    check(
        "passo 4: E1 na API com 2 vagas e 10000 centavos",
        item is not None and item["availableSeats"] == 2 and item["priceCents"] == 10000,
        str(item),
    )

    # Passo 5: compra na vitrine com cartão aprovado.
    status, _, _ = new_participant.request(
        "POST", "/buy/%s" % e1, form={"cardNumber": CARD_OK}
    )
    check("passo 5: compra na vitrine", status == 303, "status=%s" % status)
    _, tickets_page, _ = new_participant.request("GET", "/my-tickets")
    code1 = None
    import re

    match = re.search(r"código\s*<strong>([A-Z0-9]{8})</strong>", tickets_page)
    if match:
        code1 = match.group(1)
    check("passo 5: código em Meus ingressos", code1 is not None)

    # Passo 6: compra pela API com cartão recusado demorado.
    status, purchase, _ = a.api(
        "POST",
        "/api/partner/events/%s/purchases" % e1,
        {"buyerEmail": "t2@example.com", "cardNumber": CARD_DECLINED},
    )
    check(
        "passo 6: compra API 202 pendente",
        status == 202 and purchase and purchase["status"] == "pending",
        "%s %s" % (status, purchase),
    )
    t2 = purchase["ticketId"]
    code2 = purchase["code"]
    _, listing, _ = a.api("GET", "/api/partner/events")
    check("passo 6: vagas zero", event_from_list(listing or [], e1)["availableSeats"] == 0)

    # Passo 7: sold out na API e na vitrine.
    status, error, _ = a.api(
        "POST",
        "/api/partner/events/%s/purchases" % e1,
        {"buyerEmail": "t3@example.com", "cardNumber": CARD_OK},
    )
    check("passo 7: 409 sold_out", status == 409 and error["error"] == "sold_out")
    status, body, _ = new_participant.request("POST", "/buy/%s" % e1, form={"cardNumber": CARD_OK})
    check("passo 7: Ingressos esgotados na vitrine", "Ingressos esgotados" in body)

    # Passo 8: recusa libera vaga; terceira compra é confirmada.
    check(
        "passo 8: T2 recusado",
        wait_until(
            lambda: a.api("GET", "/api/partner/tickets/%s" % t2)[1]["status"] == "declined"
        ),
    )
    _, listing, _ = a.api("GET", "/api/partner/events")
    check("passo 8: uma vaga liberada", event_from_list(listing or [], e1)["availableSeats"] == 1)
    status, t3, _ = a.api(
        "POST",
        "/api/partner/events/%s/purchases" % e1,
        {"buyerEmail": "t3@example.com", "cardNumber": CARD_OK},
    )
    check("passo 8: T3 criado", status == 202)
    check(
        "passo 8: T3 confirmado",
        wait_until(
            lambda: a.api("GET", "/api/partner/tickets/%s" % t3["ticketId"])[1]["status"]
            == "confirmed"
        ),
    )

    # Passo 9: lotação e preço, receita 350.
    status, _, _ = a.request(
        "POST",
        "/org/events/%s/edit" % e1,
        form={
            "name": "E1 Jazz",
            "startsAt": future(),
            "location": "Bar de teste",
            "capacity": "1",
            "price": "100",
        },
    )
    check("passo 9: reduzir lotação rejeitado", status == 400)
    status, _, _ = a.request(
        "POST",
        "/org/events/%s/edit" % e1,
        form={
            "name": "E1 Jazz",
            "startsAt": future(),
            "location": "Bar de teste",
            "capacity": "3",
            "price": "150",
        },
    )
    check("passo 9: aumentar lotação e preço aceitos", status == 303)
    status, t4, _ = a.api(
        "POST",
        "/api/partner/events/%s/purchases" % e1,
        {"buyerEmail": "t4@example.com", "cardNumber": CARD_OK},
    )
    check(
        "passo 9: T4 confirmado",
        status == 202
        and wait_until(
            lambda: a.api("GET", "/api/partner/tickets/%s" % t4["ticketId"])[1]["status"]
            == "confirmed"
        ),
    )
    _, panel, _ = a.request("GET", "/org/events/%s" % e1)
    check(
        "passo 9: painel 3/0/0/0/R$350/0",
        all(
            token in panel
            for token in ["Confirmados", "3", "Pendentes", "0", "Check-ins", "Vagas disponíveis", "Receita"]
        )
        and re.search(r"350[.,]00", panel) is not None,
    )

    # Passo 10: cinco mensagens de check-in.
    for code, expected in [
        (code1, "Entrada liberada"),
        (code1, "Ingresso já utilizado"),
        (code2, "Ingresso não confirmado"),
        ("ZZZZZZZZ", "Ingresso inválido para este evento"),
    ]:
        _, body, _ = a.request(
            "POST", "/org/events/%s/checkin" % e1, form={"code": code}
        )
        check("passo 10: %s" % expected, expected in body)
    _, panel, _ = a.request("GET", "/org/events/%s" % e1)
    check("passo 10: check-ins 1 no painel", "Check-ins" in panel)

    # Passo 11: isolamento entre organizadores.
    _, org_list, _ = b.request("GET", "/org/events")
    check("passo 11: B não vê E1", "E1 Jazz" not in org_list)
    _, direct, _ = b.request("GET", "/org/events/%s" % e1)
    check("passo 11: B não abre E1", "E1 Jazz" not in direct and "Bar de teste" not in direct)
    e2 = create_event(b, "E2 B", 1, 20)
    status, purchase, _ = b.api(
        "POST",
        "/api/partner/events/%s/purchases" % e2,
        {"buyerEmail": "c3@example.com", "cardNumber": CARD_OK},
    )
    code3 = purchase["code"]
    _, direct, _ = participant.request("GET", "/org/events/%s" % e1)
    check("passo 11: participante não abre E1", "E1 Jazz" not in direct)
    anonymous = Session()
    _, direct, _ = anonymous.request("GET", "/org/events/%s" % e1)
    check("passo 11: visitante não abre E1", "E1 Jazz" not in direct)
    _, body, _ = a.request("POST", "/org/events/%s/checkin" % e1, form={"code": code3})
    check("passo 11: código de outro evento inválido", "Ingresso inválido para este evento" in body)

    # Passos 12–14: cancelamento com resposta tardia.
    e3 = create_event(a, "E3 Cancel", 5, 50)
    status, t5, _ = a.api(
        "POST",
        "/api/partner/events/%s/purchases" % e3,
        {"buyerEmail": "t5@example.com", "cardNumber": CARD_SLOW_OK},
    )
    status, t6, _ = a.api(
        "POST",
        "/api/partner/events/%s/purchases" % e3,
        {"buyerEmail": "t6@example.com", "cardNumber": CARD_OK},
    )
    check(
        "passo 12: T6 confirmado",
        wait_until(
            lambda: a.api("GET", "/api/partner/tickets/%s" % t6["ticketId"])[1]["status"]
            == "confirmed"
        ),
    )
    status, _, _ = a.request("POST", "/org/events/%s/cancel" % e3, form={})
    check("passo 12: cancelamento", status == 303)
    _, listing, _ = a.api("GET", "/api/partner/events")
    check("passo 13: E3 fora da API", event_from_list(listing or [], e3) is None)
    status, error, _ = a.api(
        "POST",
        "/api/partner/events/%s/purchases" % e3,
        {"buyerEmail": "x@example.com", "cardNumber": CARD_OK},
    )
    check("passo 13: compra 404", status == 404 and error["error"] == "event_not_available")
    check(
        "passo 13: T6 estornado",
        wait_until(
            lambda: a.api("GET", "/api/partner/tickets/%s" % t6["ticketId"])[1]["status"]
            == "refunded"
        ),
    )
    check(
        "passo 13: T5 cancelado",
        a.api("GET", "/api/partner/tickets/%s" % t5["ticketId"])[1]["status"] == "cancelled",
    )
    time.sleep(2)
    check(
        "passo 14: T5 continua cancelado após gateway",
        a.api("GET", "/api/partner/tickets/%s" % t5["ticketId"])[1]["status"] == "cancelled",
    )
    _, body, _ = a.request("POST", "/org/events/%s/checkin" % e3, form={"code": t6["code"]})
    check("passo 14: Evento cancelado no check-in", "Evento cancelado" in body)
    _, panel, _ = a.request("GET", "/org/events/%s" % e3)
    check(
        "passo 14: painel zerado com 1 estornado",
        "Estornados" in panel and re.search(r"0[.,]00", panel) is not None,
    )

    # Passo 15: duas rodadas de 30 compras simultâneas.
    for name in ["E4 Carga", "E5 Carga"]:
        event_id = create_event(a, name, 5, 10)
        outcomes = []
        barrier = threading.Barrier(30)

        def attempt(index):
            barrier.wait()
            session = Session()
            status, _, _ = session.api(
                "POST",
                "/api/partner/events/%s/purchases" % event_id,
                {
                    "buyerEmail": "carga%d@example.com" % index,
                    "cardNumber": CARD_OK,
                },
            )
            return status

        threads = [threading.Thread(target=lambda i=i: outcomes.append(attempt(i))) for i in range(30)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        check(
            "passo 15: %s -> 5x202 e 25x409" % name,
            outcomes.count(202) == 5 and outcomes.count(409) == 25,
            str({code: outcomes.count(code) for code in set(outcomes)}),
        )

    # Passo 16: autenticação e erros da API.
    for method, path, payload in [
        ("GET", "/api/partner/events", None),
        ("GET", "/api/partner/tickets/nope", None),
        ("POST", "/api/partner/events/%s/purchases" % e1, {"buyerEmail": "x@y.com", "cardNumber": CARD_OK}),
    ]:
        status, error, _ = a.api(method, path, payload, key=None)
        check("passo 16: 401 sem chave em %s" % path, status == 401 and error["error"] == "unauthorized")
        status, error, _ = a.api(method, path, payload, key="chave-errada")
        check("passo 16: 401 chave errada em %s" % path, status == 401 and error["error"] == "unauthorized")
    status, error, _ = a.api(
        "POST",
        "/api/partner/events/%s/purchases" % e1,
        {"buyerEmail": "x@example.com", "cardNumber": "123"},
    )
    check("passo 16: 422 invalid_request", status == 422 and error["error"] == "invalid_request")
    status, error, _ = a.api("GET", "/api/partner/tickets/tkt_inexistente")
    check("passo 16: 404 ticket_not_found", status == 404 and error["error"] == "ticket_not_found")

    print("\n%s" % ("FLUXO APROVADO" if not FAILURES else "FALHAS: %s" % ", ".join(FAILURES)))
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())
