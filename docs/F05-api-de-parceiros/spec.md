# F05 — API de parceiros

## 1. Visão geral e escopo

Expõe o contrato HTTP fixo usado pelo avaliador: listagem de eventos à venda, compra de ingresso e consulta de ingresso, sempre autenticadas por `X-Api-Key`. Não cria um canal de venda paralelo: reutiliza `events.list_public_events()` e `tickets.create_ticket()` de F02/F03, e lê o estado liquidado por F04. Cobre R02, R05, R06, R09 e a isolação por chave.

**Consome de F01:** `config.api_key()`, `store.connect()`.
**Consome de F02:** `events.list_public_events()`, `events.get_event()`.
**Consome de F03:** `tickets.create_ticket()`, `tickets.get_ticket()`, `tickets.available_seats()`.
**Consome de F04:** estado final em `tickets.status`.
**Fornece:** nenhum outro recurso consome dados desta API; ela é a superfície externa.

## 2. Componentes e arquivos

| Arquivo | Papel |
|---|---|
| `app/routes/f05_partner_api.py` | `ROUTES` com as três rotas, validação de chave e serialização JSON. |

## 3. Modelo de dados

Nenhuma tabela nova. Campos serializados: do evento — `id`, `name`, `starts_at`, `price_cents`, `available_seats`; do ingresso — `id`, `code`, `event_id`, `status`, `checked_in`.

## 4. Contratos de API

### `GET /api/partner/events`
- `200` com array de objetos: `{"id":"evt_8f2k","name":"Jazz no Porão","startsAt":"2026-12-05T21:00:00-03:00","priceCents":10000,"availableSeats":2}`.
- Ordem: pela data de início; somente publicados e não cancelados.

### `POST /api/partner/events/{eventId}/purchases`
- Corpo: `{"buyerEmail":"ana@example.com","cardNumber":"4000000000000001"}`.
- `202` com `{"ticketId":"tkt_51xq","code":"K7Q2M9XA","status":"pending"}`.
- Erros nesta ordem: `422 invalid_request` (campo faltando, e-mail mal formado, cartão sem 16 dígitos); `404 event_not_available` (inexistente, rascunho ou cancelado); `409 sold_out`.
- `buyer_user_id` é nulo; o ingresso ainda conta em lotação, painel, check-in e cancelamento.

### `GET /api/partner/tickets/{ticketId}`
- `200` com `{"ticketId":"tkt_51xq","code":"K7Q2M9XA","eventId":"evt_8f2k","status":"confirmed","checkedIn":false}`.
- `404 {"error":"ticket_not_found"}` quando inexistente.

### Autenticação
- Toda rota exige `X-Api-Key` igual a `config.api_key()`; sem chave ou inválida: `401 {"error":"unauthorized"}`.

## 5. Regras de negócio e erros

- A precedência dos erros é fixa e não pode ser trocada: chave → corpo → evento → vaga.
- E-mail válido: contém `@`, parte local e domínio não vazios e sem espaços.
- Cartão válido: exatamente 16 dígitos numéricos (aceito com espaços? não — apenas dígitos).
- Nenhuma resposta de erro inclui detalhes de outros eventos ou ingressos.
- `Content-Type: application/json` é esperado em `POST`; corpo inválido como JSON também gera `422`.

## 6. Estratégia de testes

- `tests/test_f05.py`: `test_chave_obrigatoria`, `test_listagem`, `test_compra_202`, `test_erros_na_ordem`, `test_consulta_ticket`, `test_ticket_inexistente`.
- `tests/test_concurrency.py`: 30 `POST` simultâneos com `curl` ou threads → 5 `202` e 25 `409`, repetido em outro evento.
- Integração: compra pela API aparece no painel (F06) e é estornada no cancelamento (F07).

## 7. Decisões e premissas

- IDs usam prefixos `evt_` e `tkt_` com 8 caracteres aleatórios minúsculos; são strings opacas para o cliente.
- `startsAt` é devolvido no formato ISO 8601 gravado no evento, com offset.
- O gateway da compra pela API é o mesmo da vitrine, com os mesmos atrasos.
- A chave padrão é documentada no README para o avaliador; variável `CATRACA_API_KEY` permite substituí-la.
