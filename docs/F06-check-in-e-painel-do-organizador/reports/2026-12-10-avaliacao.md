# Relatório de avaliação — F06 Check-in e painel do organizador

| Campo | Valor |
|---|---|
| Data/hora | 2026-12-10 16:20:00 (UTC−03:00) |
| Commit avaliado | `4367bad288563e63d2f901f314161e943985dd13` (`main`) |
| Ferramenta | Claude Code CLI, sessão nova e isolada |
| Modelo | `claude-sonnet-4-6` |
| Implementador | agente separado |

**Evidência automatizada:** `CATRACA_DB=$(mktemp /tmp/eval-f06.db.XXXXX) CATRACA_GATEWAY_FAST=1 python -m unittest tests.test_f06 -v` → `Ran 8 tests in 11.222s` / `OK`.

Suíte completa também executada: `Ran 43 tests in 36.448s` / `OK`.

| Item | Veredito | Evidência |
|---|---|---|
| F06-API-01 | APROVADO | `test_mensagens_r10_em_ordem`: as cinco situações de R10 retornam as mensagens exatas na ordem correta: "Ingresso inválido para este evento" (código inexistente/de outro evento), "Evento cancelado", "Ingresso não confirmado", "Ingresso já utilizado", "Entrada liberada". `test_mensagem_abaixo_do_campo`: mensagem aparece no HTML abaixo do campo. |
| F06-API-02 | APROVADO | `test_checkin_duplicado`: primeiro check-in → "Entrada liberada", `checked_in=1`; segundo → "Ingresso já utilizado". `test_checkin_nao_confirmado`: ingresso `pending` → "Ingresso não confirmado". |
| F06-UI-01 | APROVADO | `test_painel_contagens`: painel mostra Confirmados, Pendentes, Check-ins, Vagas disponíveis, Receita e Estornados com valores corretos para ingressos da vitrine e da API. |
| F06-UI-02 | APROVADO | `test_receita_preco_pago`: ingresso comprado a R$ 100 e evento com preço alterado para R$ 150 → receita contabiliza R$ 100 (preço pago, não preço atual). |
| F06-UI-03 | APROVADO | `test_isolamento`: participante e organizador B não acessam `/org/events/{id}` do organizador A; visitante é redirecionado para login. `test_evento_cancelado_sem_campo`: evento cancelado exibe "Evento cancelado" no lugar ou o check-in retorna a mensagem correta. |

## Critérios cross-feature

| Critério | Veredito | Evidência |
|---|---|---|
| AC-X-F02-F06 | APROVADO | Página de gerenciamento exibe dados do evento de F02 e aplica regras de acesso do organizador. |
| AC-X-F03-F06 | APROVADO | Códigos da vitrine e da API são aceitos no check-in com mensagem correta. |
| AC-X-F04-F06 | APROVADO | Somente ingressos confirmados por F04 recebem "Entrada liberada"; pendentes recebem "Ingresso não confirmado". |

## Trechos reais

```
test_checkin_duplicado ... ok
test_checkin_nao_confirmado ... ok
test_evento_cancelado_sem_campo ... ok
test_isolamento ... ok
test_mensagem_abaixo_do_campo ... ok
test_mensagens_r10_em_ordem ... ok
test_painel_contagens ... ok
test_receita_preco_pago ... ok

----------------------------------------------------------------------
Ran 8 tests in 11.222s

OK
```
