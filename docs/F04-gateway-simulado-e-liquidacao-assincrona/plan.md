# Plano de implementação — F04

## Pré-requisitos

- F01 (store, servidor com descoberta de workers) e F03 (tickets, `set_ticket_status`) implementados.

## Fase 1 — Regras do gateway

1. Implementar a tabela de finais de cartão, atrasos e aprovação em `app/gateway.py`.
2. Implementar a leitura de `CATRACA_GATEWAY_FAST` no momento da chamada.

## Fase 2 — Liquidação condicional

1. Implementar `resolve` com revalidação do ingresso e do evento dentro da transação.
2. Implementar `schedule` com thread daemon e `recover_pending` para pendentes órfãos.

## Fase 3 — Integração e testes

1. Registrar `app/workers/f04_gateway.py` como inicializador automático.
2. Escrever `tests/test_f04.py` cobrindo atrasos, aprovação, recusa e resposta tardia após cancelamento.
