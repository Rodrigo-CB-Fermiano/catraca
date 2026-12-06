# Plano de implementação — F05

## Pré-requisitos

- F01, F02, F03 e F04 implementados; `app/server.py` descobre automaticamente `app/routes/*.py`.

## Fase 1 — Autenticação e serialização

1. Implementar a verificação de `X-Api-Key` e a resposta `401` nas três rotas.
2. Implementar a serialização dos campos exigidos em `startsAt`, `priceCents` e `availableSeats`.

## Fase 2 — Rotas de leitura e compra

1. Implementar `GET /api/partner/events` com somente eventos publicados e não cancelados.
2. Implementar `POST /api/partner/events/{id}/purchases` com a ordem de erros `422` → `404` → `409` e resposta `202`.
3. Implementar `GET /api/partner/tickets/{id}` com `200` ou `404 ticket_not_found`.

## Fase 3 — Testes e concorrência

1. Escrever `tests/test_f05.py` cobrindo chave, erros e formato exato das respostas.
2. Rodar a rajada de 30 compras concorrentes contra a rota da API.
