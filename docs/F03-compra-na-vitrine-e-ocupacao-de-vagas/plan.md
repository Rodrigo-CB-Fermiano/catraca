# Plano de implementação — F03

## Pré-requisitos

- F01 (store, auth, ui, servidor) e F02 (eventos publicados, `occupied_seats`) implementados.

## Fase 1 — Domínio do ingresso e das vagas

1. Criar a tabela `tickets` no esquema e as funções de leitura em `app/tickets.py`.
2. Implementar `validate_card`, `available_seats` e `create_ticket` com a transação protegida.
3. Implementar `set_ticket_status` e a liberação de vaga na recusa.

## Fase 2 — Vitrine e compra

1. Implementar `GET /` listando eventos publicados com preço, vagas e estado de esgotado.
2. Implementar `POST /buy/{event_id}` para participantes autenticados.
3. Implementar tratamento dos erros `sold_out` e `event_not_available` na interface.

## Fase 3 — Meus ingressos

1. Implementar `GET /my-tickets` com evento, status e código de cada ingresso do participante.
2. Garantir que um ingresso pendente apareça imediatamente e mude ao recarregar.

## Fase 4 — Testes e prova de concorrência

1. Escrever `tests/test_f03.py` e `tests/test_concurrency.py`.
2. Rodar a rajada de 30 compras concorrentes em dois eventos novos e conferir 5/25.
