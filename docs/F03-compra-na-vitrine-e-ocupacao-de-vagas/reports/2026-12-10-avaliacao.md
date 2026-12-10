# Relatório de avaliação — F03 Compra na vitrine e ocupação de vagas

| Campo | Valor |
|---|---|
| Data/hora | 2026-12-10 16:05:00 (UTC−03:00) |
| Commit avaliado | `4367bad288563e63d2f901f314161e943985dd13` (`main`) |
| Ferramenta | Claude Code CLI, sessão nova e isolada |
| Modelo | `claude-sonnet-4-6` |
| Implementador | agente separado |

**Evidência automatizada:** `CATRACA_DB=$(mktemp /tmp/eval-f03.db.XXXXX) CATRACA_GATEWAY_FAST=1 python -m unittest tests.test_f03 -v` → `Ran 5 tests in 3.747s` / `OK`.

Suíte completa também executada: `Ran 43 tests in 36.448s` / `OK`.

| Item | Veredito | Evidência |
|---|---|---|
| F03-API-01 | APROVADO | `test_http_compra_e_meus_ingressos`: compra via `POST /buy/{event_id}` retorna sem esperar o gateway; ingresso nasce com `status=pending`; vaga fica ocupada (`pending + confirmed`). |
| F03-API-02 | APROVADO | `test_codigo_unico_e_preco_congelado`: duas compras geram códigos distintos; cada ingresso guarda `price_cents` vigente no momento da compra, independente de alteração posterior. |
| F03-API-03 | APROVADO | `test_compra_pendente_ocupa_e_recusa_libera`: ingresso `pending` ocupa vaga; após transição para `declined`, vaga é liberada e `availableSeats` aumenta. |
| F03-API-04 | APROVADO | `test_sold_out_e_cartao_invalido`: cartão com menos de 16 dígitos retorna erro antes de criar ingresso; evento sem vaga retorna `sold_out` sem criar ingresso. |
| F03-CONC-01 | APROVADO | `test_concorrencia_30_compras_em_duas_rodadas`: 30 threads simultâneas em evento de lotação 5 → exatamente 5 aceitas e 25 recusadas em duas rodadas independentes. `BEGIN IMMEDIATE` garante exclusão mútua. |
| F03-UI-01 | APROVADO | `test_http_compra_e_meus_ingressos`: vitrine mostra evento publicado; "Meus ingressos" exibe evento, status e código do ingresso comprado. |
| F03-UI-02 | APROVADO | `test_sold_out_e_cartao_invalido`: vitrine exibe "Ingressos esgotados" quando evento não tem vaga disponível. |

## Critérios cross-feature

| Critério | Veredito | Evidência |
|---|---|---|
| AC-X-F01-F03 | APROVADO | Participante cadastrado em F01 compra e vê ingresso em "Meus ingressos". |
| AC-X-F02-F03 | APROVADO | Evento publicado em F02 aparece na vitrine de F03; rascunho não aparece. |
| AC-X-F03-F04 | APROVADO | Ingresso `pending` de F03 é liquidado por F04 (`confirmed`/`declined`). |
| AC-X-F03-F05 | APROVADO | Compra pela API de F05 cria ingresso pendente que conta na lotação. |
| AC-X-F03-F06 | APROVADO | Códigos da vitrine são aceitos no check-in de F06. |
| AC-X-F03-F07 | APROVADO | Ingressos de F03 passam a `refunded`/`cancelled` quando F07 cancela o evento. |

## Trechos reais

```
test_codigo_unico_e_preco_congelado ... ok
test_compra_pendente_ocupa_e_recusa_libera ... ok
test_concorrencia_30_compras_em_duas_rodadas ... ok
test_http_compra_e_meus_ingressos ... ok
test_sold_out_e_cartao_invalido ... ok

----------------------------------------------------------------------
Ran 5 tests in 3.747s

OK
```
