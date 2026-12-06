# F07 — Cancelamento de evento e estornos

## 1. Visão geral e escopo

Implementa o cancelamento irreversível de eventos publicados e a conversão imediata de ingressos: confirmados viram `refunded`, pendentes viram `cancelled`. Remove o evento da vitrine e da API e zera vagas e receita, sem permitir edição ou republicação. Cobre R11 e completa R05/R12 no cenário cancelado.

**Consome de F02:** `events.get_event()`, `events.publish_event()` (bloqueio), `events.list_public_events()` (filtragem).
**Consome de F03:** `tickets.list_tickets_for_event()`, `tickets.set_ticket_status()`, `tickets.available_seats()`.
**Consome de F04:** garantia de que a resposta tardia revalida o estado antes de escrever.
**Fornece a F05/F06:** evento fora da listagem da API e painel com receita zero e estornados contabilizados.

## 2. Componentes e arquivos

| Arquivo | Papel |
|---|---|
| `app/cancellation.py` | `cancel_event(owner_id, event_id)` com transação única e atualização de todos os ingressos. |
| `app/routes/f07_cancel.py` | `ROUTES` com `POST /org/events/{id}/cancel`. |
| `app/fragments/f07_cancel.py` | Expõe `render(event, user)` com o botão de cancelar, quando aplicável. |

## 3. Modelo de dados

Nenhuma tabela nova. Muta `events.cancelled = 1` e `tickets.status` (`confirmed → refunded`, `pending → cancelled`) na mesma transação `BEGIN IMMEDIATE`.

## 4. Contratos de interface

- `cancel_event(owner_id, event_id)` → dict do evento cancelado; lança `CancellationError` com `event_not_found`, `not_owner` ou `not_cancellable`.
- `POST /org/events/{id}/cancel` → redireciona para a página de gerenciamento com aviso; `404` para não dono.
- `render(event, user)` → botão "Cancelar evento" somente se `status='publicado'` e `cancelled=0`; senão string vazia.

## 5. Regras de negócio e erros

- Cancelamento permitido somente para evento publicado e não cancelado; irreversível.
- Todas as mudanças ocorrem em uma transação, antes de qualquer resposta de gateway: em até 10 s é sempre satisfeito (normalmente em milissegundos).
- Evento cancelado: `available_seats` retorna `0`; vitrine e API não o listam; compra pela API responde `404 event_not_available`.
- Edição e publicação são recusadas; a página não mostra formulários (F02 já trata `cancelled=1`).
- Gateway que responde depois vê `status` diferente de `pending` e não altera nada.
- Receita do painel é zero porque nenhum ingresso permanece `confirmed`; estornados aparecem na contagem.

## 6. Estratégia de testes

- `tests/test_f07.py`: `test_cancelamento_converte_ingressos`, `test_resposta_tardia_ignorada`, `test_nao_editavel`, `test_sai_da_vitrine_e_api`, `test_painel_zero`, `test_idempotente_e_owner`.
- Integração: evento cancelado após compra de cartão lento `0003` permanece `cancelled` após 45 s (teste com gateway acelerado configurado para simular atraso longo controlado).

## 7. Decisões e premissas

- O cancelamento é síncrono e atômico, mais forte que o prazo de 10 s exigido.
- Ingressos `declined` e já `cancelled`/`refunded` não são alterados.
- Um ticket estornado mantém `checked_in` original, mas não conta como check-in no painel porque a contagem exige `status='confirmed'`.
- O botão é um fragmento separado para evitar conflito com a página de F02 em branches paralelas.
