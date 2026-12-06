# Contrato de comportamento — F07

## Propósito

Garantir que cancelar um evento seja irreversível, imediato e impossível de ser desfeito por uma resposta de pagamento atrasada.

## Superfícies de verificação

- `HTTP`: `POST $WEB/org/events/{id}/cancel`, vitrine, `GET /api/partner/events`, `POST /api/partner/events/{id}/purchases`.
- `BANCO`: `events.cancelled`, `tickets.status`, `tickets.price_cents`.

## Pré-requisitos

### Estado persistente
- `P-F07-EVENT`: evento publicado do organizador A com um ingresso `confirmed`, um `pending` e um código de check-in já usado.

### Entradas estáticas
- `P-F07-CARD`: cartão lento final `0003` para compra pendente no momento do cancelamento.

### Configuração
- `P-F07-TIMING`: `CATRACA_GATEWAY_FAST=1` nos testes; atraso longo controlado para simular resposta tardia.

### Serviços de runtime
- Servidor com worker do gateway ativo.

### Dependências externas
- Nenhuma.

## Itens contratuais

### F07-API-01 — Cancelamento atômico
**Dado** evento publicado com `confirmed` e `pending`. **Quando** o dono cancela. **Então** em uma transação `events.cancelled=1`, confirmados viram `refunded` e pendentes viram `cancelled`; nenhum outro ingresso é alterado.

### F07-API-02 — Irreversibilidade
**Dado** evento cancelado. **Quando** tenta editar, publicar ou cancelar de novo. **Então** todas as operações são recusadas e o estado permanece cancelado.

### F07-API-03 — Fora da venda
**Dado** evento cancelado. **Quando** abre a vitrine, lista eventos na API ou tenta comprar pela API. **Então** o evento não aparece e a compra responde `404 event_not_available`; `availableSeats` é zero.

### F07-API-04 — Resposta tardia sem efeito
**Dado** ingresso pendente de cartão final `0003` cancelado antes da resposta. **Quando** 45 s depois o gateway responde aprovando. **Então** o ingresso continua `cancelled`; nenhuma receita aparece.

### F07-UI-01 — Painel do cancelado
**Dado** evento cancelado com um ingresso antes confirmado. **Quando** o dono abre a página de gerenciamento. **Então** o painel mostra Confirmados 0, Pendentes 0, Check-ins 0, Vagas disponíveis 0, Receita R$ 0,00 e Estornados 1.

## Mapa de cobertura

| Critério de aceitação (PRD §9) | Itens |
|---|---|
| AC-F07-01 (R11): Cancelar evento publicado é irreversível: sai da vitrine e da API, não vende mais, não pode ser editado nem republicado. | F07-API-01, F07-API-02, F07-API-03 |
| AC-F07-02 (R11): Em até 10 s, confirmados viram `refunded` e pendentes viram `cancelled`, e continuam assim após a resposta do gateway. | F07-API-01, F07-API-04 |
| AC-F07-03 (R05, R12): Evento cancelado mostra vagas disponíveis zero, receita zero e estornados no painel. | F07-UI-01 |
| AC-X-F02-F07: O cancelamento de F07 remove o evento de F02 da vitrine e da API e bloqueia sua edição e republicação. | F07-API-03, F07-API-02 |
| AC-X-F03-F07: Os ingressos de F03 passam a `refunded`/`cancelled` quando F07 cancela o evento, e a vaga deixa de estar disponível. | F07-API-01 |
| AC-X-F04-F07: Resposta tardia de F04 não altera os ingressos `refunded`/`cancelled` produzidos por F07. | F07-API-04 |
| AC-X-F02-F05: Evento publicado em F02 aparece em `GET /api/partner/events` com `priceCents` e `availableSeats` iguais aos da vitrine. | F07-API-03 |
