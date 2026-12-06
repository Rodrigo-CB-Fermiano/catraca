# Plano de implementação — F06

## Pré-requisitos

- F01, F02, F03 e F04 implementados; página de gerenciamento já aceita fragmentos.

## Fase 1 — Regras de check-in

1. Implementar `checkin()` com a ordem exata do R10 e efeito colateral somente no caso válido.
2. Implementar a rota `POST /org/events/{id}/checkin` com validação de dono.

## Fase 2 — Painel e fragmento

1. Implementar `render()` com as seis contagens do R12.
2. Integrar formulário e mensagem ao fragmento, com aviso no lugar do campo em evento cancelado.

## Fase 3 — Testes

1. Escrever `tests/test_f06.py` com as cinco mensagens e as contagens, incluindo compras da API e preço alterado.
2. Rodar os portões e conferir a página com um organizador da semente.
