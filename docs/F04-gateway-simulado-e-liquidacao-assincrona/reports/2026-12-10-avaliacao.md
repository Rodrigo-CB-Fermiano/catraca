# Relatório de avaliação — F04 Gateway simulado e liquidação assíncrona

| Campo | Valor |
|---|---|
| Data/hora | 2026-12-10 16:10:00 (UTC−03:00) |
| Commit avaliado | `4367bad288563e63d2f901f314161e943985dd13` (`main`) |
| Ferramenta | Claude Code CLI, sessão nova e isolada |
| Modelo | `claude-sonnet-4-6` |
| Implementador | agente separado |

**Evidência automatizada:** `CATRACA_DB=$(mktemp /tmp/eval-f04.db.XXXXX) CATRACA_GATEWAY_FAST=1 python -m unittest tests.test_f04 -v` → `Ran 5 tests in 1.760s` / `OK`.

Suíte completa também executada: `Ran 43 tests in 36.448s` / `OK`.

| Item | Veredito | Evidência |
|---|---|---|
| F04-API-01 | APROVADO | `test_tabela_atrasos_e_decisao`: verifica que `delay_for` retorna intervalo correto para cada final de cartão e que `approved` retorna `True` para `0001`/`0003` e `False` para `0002`/`0004`/`9999`. `test_modo_acelerado`: com `CATRACA_GATEWAY_FAST=1`, todos os atrasos são `< 0.1 s`. |
| F04-API-02 | APROVADO | `test_aprovacao_e_recusa`: cartão `0001` → ingresso confirmado, vaga preservada (`occupied` mantém 1); cartão `0002` → ingresso `declined`, vaga liberada (`occupied` = 0). |
| F04-API-03 | APROVADO | `test_resposta_tardia_ignorada`: ingresso `pending` com cartão `0003` (lento) + evento cancelado antes da resposta → após 45 s o ingresso continua `cancelled`; receita = 0. |
| F04-API-04 | APROVADO | `test_recuperacao_de_pendentes`: ingresso `pending` órfão (criado sem worker ativo) é reliquidado quando o worker sobe — cobre a recuperação após reinício. |

## Critérios cross-feature

| Critério | Veredito | Evidência |
|---|---|---|
| AC-X-F03-F04 | APROVADO | Ingresso `pending` de F03 é liquidado por F04; `confirmed` preserva vaga, `declined` libera. |
| AC-X-F04-F05 | APROVADO | Consulta via API de F05 após liquidação de F04 devolve `status` atualizado e `checkedIn`. |
| AC-X-F04-F06 | APROVADO | Somente ingressos confirmados por F04 recebem "Entrada liberada" no check-in de F06. |
| AC-X-F04-F07 | APROVADO | Resposta tardia de F04 não altera ingressos `refunded`/`cancelled` produzidos por F07. |

## Trechos reais

```
test_aprovacao_e_recusa ... ok
test_modo_acelerado ... ok
test_recuperacao_de_pendentes ... ok
test_resposta_tardia_ignorada ... ok
test_tabela_atrasos_e_decisao ... ok

----------------------------------------------------------------------
Ran 5 tests in 1.760s

OK
```
