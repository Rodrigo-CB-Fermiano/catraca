# F06 — Check-in e painel do organizador

## 1. Visão geral e escopo

Completa a página de gerenciamento de F02 com o formulário de check-in e o painel do evento. Aplica a ordem de precedência do R10 e as contagens do R12, incluindo compras da vitrine e da API. Não altera a página de F02: entrega um fragmento HTML descoberto automaticamente pelo servidor, o que permite o trabalho paralelo com F05 e F07.

**Consome de F02:** `events.get_event()`, `events.occupied_seats()`, `owner_id`, `cancelled`.
**Consome de F03:** `tickets.list_tickets_for_event()`, `tickets.get_ticket_by_code()`, `tickets.available_seats()`.
**Consume de F04:** estados `confirmed`/`declined` já liquidados.
**Fornece:** contadores e mensagens exibidas ao organizador; nenhum outro recurso consome diretamente esses dados.

## 2. Componentes e arquivos

| Arquivo | Papel |
|---|---|
| `app/fragments/f06_dashboard.py` | Expõe `render(event, user)` com painel e formulário de check-in. |
| `app/routes/f06_checkin.py` | `ROUTES` com `POST /org/events/{id}/checkin`. |

## 3. Modelo de dados

Nenhuma tabela nova. Usa `tickets.status`, `tickets.checked_in`, `tickets.price_cents` e `events.cancelled`.

## 4. Contratos de interface

- `f06_dashboard.render(event, user)` → fragmento HTML com:
  - tabela do painel: Confirmados, Pendentes, Check-ins, Vagas disponíveis, Receita, Estornados;
  - formulário `POST /org/events/{event_id}/checkin` com campo `code`, exceto em evento cancelado, onde aparece a mensagem "Evento cancelado" no lugar do campo;
  - último resultado de check-in exibido abaixo do campo.
- `checkin(event_id, code, user)` → mensagem exata conforme R10, com efeito colateral apenas no caso "Entrada liberada".

## 5. Regras de negócio e erros

Ordem de precedência do R10 (primeira condição verdadeira vence):
1. Código inexistente ou de outro evento → `Ingresso inválido para este evento`.
2. Evento cancelado → `Evento cancelado`.
3. Ingresso não confirmado → `Ingresso não confirmado`.
4. Ingresso já passou pelo check-in → `Ingresso já utilizado`.
5. Senão → `Entrada liberada` e `checked_in = 1`.

Contagens do painel (R12):
- Confirmados = `status='confirmed'` (inclui os já com check-in).
- Pendentes = `status='pending'`.
- Check-ins = `status='confirmed' AND checked_in=1`.
- Vagas disponíveis = R05 (`0` se cancelado).
- Receita = soma de `price_cents` de `status='confirmed'` (estornados não entram).
- Estornados = `status='refunded'`.

Acesso: somente o dono do evento; visitante, participante e outros organizadores recebem `404` sem dados.

## 6. Estratégia de testes

- `tests/test_f06.py`: `test_mensagens_r10_em_ordem`, `test_checkin_nao_confirmado`, `test_checkin_duplicado`, `test_painel_contagens`, `test_receita_preço_pago`, `test_isolamento`.
- Integração: compras da API entram no painel; ingresso estornado não entra na receita.

## 7. Decisões e premissas

- O resultado do check-in é exibido via parâmetro de query `?msg=` ou corpo renderizado na mesma resposta; a redação da mensagem é exata.
- O `checked_in` é informação à parte: status do ingresso continua `confirmed` após o check-in (R09/R10).
- Um ingresso estornado que já tinha check-in não conta como check-in, pois a contagem exige `status='confirmed'`.
- O fragmento é descoberto por `app/fragments/*.py`, sem editar os arquivos de F02.
