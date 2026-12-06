# Plano de implementação — F07

## Pré-requisitos

- F01, F02, F03 e F04 implementados; F02 já esconde formulários quando `cancelled=1`.

## Fase 1 — Regra de cancelamento

1. Implementar `cancel_event()` com transação única, validação de dono e de evento publicado.
2. Atualizar os ingressos `confirmed → refunded` e `pending → cancelled`, preservando os demais estados.

## Fase 2 — Interface e efeitos

1. Implementar a rota `POST /org/events/{id}/cancel` e o fragmento do botão.
2. Garantir que vitrine, API, edição e publicação respeitem o marcador de cancelado.

## Fase 3 — Testes

1. Escrever `tests/test_f07.py` cobrindo conversão, irreversibilidade, isolamento e painel zerado.
2. Verificar que resposta tardia do gateway não altera os ingressos cancelados.
