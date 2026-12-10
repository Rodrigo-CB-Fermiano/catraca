# Relatório de avaliação — F05 API de parceiros

| Campo | Valor |
|---|---|
| Data/hora | 2026-12-10 16:15:00 (UTC−03:00) |
| Commit avaliado | `4367bad288563e63d2f901f314161e943985dd13` (`main`) |
| Ferramenta | Claude Code CLI, sessão nova e isolada |
| Modelo | `claude-sonnet-4-6` |
| Implementador | agente separado |

**Evidência automatizada:** `CATRACA_DB=$(mktemp /tmp/eval-f05.db.XXXXX) CATRACA_GATEWAY_FAST=1 python -m unittest tests.test_f05 -v` → `Ran 7 tests in 10.689s` / `OK`.

Suíte completa também executada: `Ran 43 tests in 36.448s` / `OK`.

| Item | Veredito | Evidência |
|---|---|---|
| F05-API-01 | APROVADO | `test_chave_obrigatoria_e_invalida_nas_tres_rotas`: ausência de `X-Api-Key` e chave inválida nas três rotas (`GET /events`, `POST .../purchases`, `GET /tickets/{id}`) retornam `401 {"error":"unauthorized"}`. |
| F05-API-02 | APROVADO | `test_listagem_somente_publicados_e_nao_cancelados`: somente eventos publicados e não cancelados aparecem; campos `id`, `name`, `startsAt`, `priceCents` e `availableSeats` presentes; rascunho e cancelado excluídos. |
| F05-API-03 | APROVADO | `test_compra_202_e_ingresso_pendente`: `POST .../purchases` retorna `202` com `ticketId`, `code` e `status: pending` imediatamente, sem esperar o gateway. |
| F05-API-04 | APROVADO | `test_ordem_dos_erros`: corpo inválido (campo faltando, e-mail mal formado, cartão sem 16 dígitos) → `422 invalid_request`; evento inexistente/rascunho/cancelado → `404 event_not_available`; sem vaga → `409 sold_out`. Ordem de precedência respeitada. |
| F05-API-05 | APROVADO | `test_consulta_de_ingresso_e_checked_in`: ingresso existente → `200` com `ticketId`, `code`, `eventId`, `status`, `checkedIn`; `test_ticket_inexistente`: ID inexistente → `404 {"error":"ticket_not_found"}`. |
| F05-CONC-01 | APROVADO | `test_concorrencia_30_compras_em_evento_de_lotacao_5`: 30 threads simultâneas em evento de lotação 5 → exatamente 5 respostas `202` e 25 `409`. Resultado repetível. |

## Critérios cross-feature

| Critério | Veredito | Evidência |
|---|---|---|
| AC-X-F02-F05 | APROVADO | Evento publicado em F02 aparece em `GET /api/partner/events` com `priceCents` e `availableSeats` corretos. |
| AC-X-F03-F05 | APROVADO | Compra pela API cria ingresso pendente com código único que conta na lotação. |
| AC-X-F04-F05 | APROVADO | Consulta após liquidação de F04 devolve status atualizado e `checkedIn`. |
| AC-X-F02-F07 | APROVADO | Evento cancelado por F07 não aparece em `GET /api/partner/events`. |

## Trechos reais

```
test_chave_obrigatoria_e_invalida_nas_tres_rotas ... ok
test_compra_202_e_ingresso_pendente ... ok
test_concorrencia_30_compras_em_evento_de_lotacao_5 ... ok
test_consulta_de_ingresso_e_checked_in ... ok
test_listagem_somente_publicados_e_nao_cancelados ... ok
test_ordem_dos_erros ... ok
test_ticket_inexistente ... ok

----------------------------------------------------------------------
Ran 7 tests in 10.689s

OK
```
