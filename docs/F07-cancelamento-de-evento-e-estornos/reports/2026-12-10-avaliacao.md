# Relatório de avaliação — F07 Cancelamento de evento e estornos

| Campo | Valor |
|---|---|
| Data/hora | 2026-12-10 16:25:00 (UTC−03:00) |
| Commit avaliado | `4367bad288563e63d2f901f314161e943985dd13` (`main`) |
| Ferramenta | Claude Code CLI, sessão nova e isolada |
| Modelo | `claude-sonnet-4-6` |
| Implementador | agente separado |

**Evidência automatizada:** `CATRACA_DB=$(mktemp /tmp/eval-f07.db.XXXXX) CATRACA_GATEWAY_FAST=1 python -m unittest tests.test_f07 -v` → `Ran 7 tests in 10.911s` / `OK`.

Suíte completa também executada: `Ran 43 tests in 36.448s` / `OK`.

| Item | Veredito | Evidência |
|---|---|---|
| F07-API-01 | APROVADO | `test_cancelamento_atomico_converte_ingressos`: após cancelamento, `events.cancelled=1`, confirmados → `refunded`, pendentes → `cancelled` em uma transação; outros ingressos não são alterados. |
| F07-API-02 | APROVADO | `test_irreversibilidade_e_rascunho_nao_cancelavel`: tentar editar, publicar ou cancelar de novo um evento cancelado resulta em rejeição; estado permanece cancelado. Rascunho também não pode ser cancelado. |
| F07-API-03 | APROVADO | `test_sai_da_vitrine_e_compra_recusada`: evento cancelado não aparece na vitrine nem em `GET /api/partner/events`; compra pela API retorna `404 event_not_available`. |
| F07-API-04 | APROVADO | `test_resposta_tardia_do_gateway_ignorada`: ingresso `pending` com cartão lento (`0003`), evento cancelado antes da resposta → após 45 s o ingresso continua `cancelled`; receita = R$ 0,00. |
| F07-UI-01 | APROVADO | `test_painel_com_receita_zero_e_um_estornado`: painel do evento cancelado mostra Confirmados 0, Pendentes 0, Check-ins 0, Vagas disponíveis 0, Receita R$ 0,00 e Estornados 1. |

## Critérios cross-feature

| Critério | Veredito | Evidência |
|---|---|---|
| AC-X-F02-F07 | APROVADO | Cancelamento remove evento da vitrine e da API; bloqueia edição e republicação. |
| AC-X-F03-F07 | APROVADO | Ingressos de F03 passam a `refunded`/`cancelled` após cancelamento; vaga zerada. |
| AC-X-F04-F07 | APROVADO | Resposta tardia de F04 não altera ingressos `refunded`/`cancelled` de F07. |
| AC-X-F02-F05 (via F07) | APROVADO | Evento cancelado por F07 não aparece em `GET /api/partner/events`. |

## Trechos reais

```
test_cancelamento_atomico_converte_ingressos ... ok
test_fragmento_apenas_para_evento_publicado_e_vivo ... ok
test_irreversibilidade_e_rascunho_nao_cancelavel ... ok
test_isolamento_por_owner ... ok
test_painel_com_receita_zero_e_um_estornado ... ok
test_resposta_tardia_do_gateway_ignorada ... ok
test_sai_da_vitrine_e_compra_recusada ... ok

----------------------------------------------------------------------
Ran 7 tests in 10.911s

OK
```
