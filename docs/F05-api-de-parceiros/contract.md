# Contrato de comportamento — F05

## Propósito

Fixar o contrato HTTP externo, incluindo códigos de status, corpo JSON e ordem de precedência dos erros.

## Superfícies de verificação

- `HTTP`: `curl -s -H "X-Api-Key: $KEY" "$API/api/partner/events"`, `POST .../purchases`, `GET .../tickets/{id}`.
- `CLI`: testes unitários e rajada concorrente.

## Pré-requisitos

### Estado persistente
- `P-F05-EVENT`: evento publicado com `priceCents=10000` e duas vagas disponíveis.
- `P-F05-TICKET`: ingresso existente com código e estado conhecidos.

### Entradas estáticas
- `P-F05-KEY`: chave de parceiro documentada no README.
- `P-F05-BODY`: corpo JSON com `buyerEmail` e `cardNumber`.

### Configuração
- `P-F05-API`: `$API` aponta para o mesmo host/porta de `$WEB`.

### Serviços de runtime
- Servidor HTTP em execução.

### Dependências externas
- Nenhuma.

## Itens contratuais

### F05-API-01 — Chave obrigatória
**Dado** ausência ou erro de `X-Api-Key`. **Quando** cada uma das três rotas é chamada. **Então** a resposta é `401` com `{"error":"unauthorized"}` e nenhum dado é revelado.

### F05-API-02 — Listagem
**Dado** eventos em rascunho, publicados e cancelados. **Quando** `GET /api/partner/events` com chave válida. **Então** só os publicados e não cancelados aparecem, com `id`, `name`, `startsAt`, `priceCents` e `availableSeats` calculado por R05.

### F05-API-03 — Compra
**Dado** evento disponível com vaga e corpo válido. **Quando** `POST .../purchases`. **Então** `202` com `ticketId`, `code` e `status` igual a `pending`, sem esperar o gateway.

### F05-API-04 — Ordem dos erros
**Dado** corpo inválido e evento inexistente ao mesmo tempo; depois evento indisponível e sem vaga. **Quando** cada combinação é enviada. **Então** as respostas são, respectivamente, `422 invalid_request`, `404 event_not_available` e `409 sold_out`.

### F05-API-05 — Consulta de ingresso
**Dado** ingresso existente e inexistente. **Quando** `GET /api/partner/tickets/{id}`. **Então** o primeiro devolve `ticketId`, `code`, `eventId`, `status`, `checkedIn` com `200`; o segundo devolve `404 ticket_not_found`.

### F05-CONC-01 — Vendas concorrentes pela API
**Dado** evento de lotação 5 e 30 compras simultâneas pela rota. **Quando** as requisições terminam. **Então** há exatamente 5 respostas `202` e 25 `409`.

## Mapa de cobertura

| Critério de aceitação (PRD §9) | Itens |
|---|---|
| AC-F05-01 (R02, R05): `GET /api/partner/events` lista só eventos publicados e não cancelados, com `availableSeats` correto e `priceCents`. | F05-API-02 |
| AC-F05-02 (R06): `POST /api/partner/events/{id}/purchases` responde `202` com `ticketId`, `code` e `status: pending`. | F05-API-03 |
| AC-F05-03 (R09): `GET /api/partner/tickets/{id}` responde `ticketId`, `code`, `eventId`, `status` e `checkedIn`; inexistente responde `404 ticket_not_found`. | F05-API-05 |
| AC-F05-04: Sem `X-Api-Key` ou com chave inválida, as três rotas respondem `401 {"error":"unauthorized"}`. | F05-API-01 |
| AC-F05-05: Corpo inválido responde `422 invalid_request`; evento indisponível responde `404 event_not_available`; sem vaga responde `409 sold_out`, nessa ordem de precedência. | F05-API-04 |
| AC-F05-06: Compras pela API contam na lotação, no painel, no check-in e no cancelamento exatamente como as da vitrine. | F05-API-03, F05-CONC-01 |
| AC-X-F02-F05: Evento publicado em F02 aparece em `GET /api/partner/events` com `priceCents` e `availableSeats` iguais aos da vitrine. | F05-API-02 |
| AC-X-F03-F05: A compra feita pela API em F05 cria em F03 um ingresso pendente com código único, que conta na lotação. | F05-API-03, F05-CONC-01 |
| AC-X-F04-F05: A consulta de ingresso pela API em F05 devolve o estado atualizado por F04 e o campo `checkedIn`. | F05-API-05 |
| AC-X-F02-F07: O cancelamento de F07 remove o evento de F02 da vitrine e da API e bloqueia sua edição e republicação. | F05-API-02 |
