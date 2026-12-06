# F03 — Compra na vitrine e ocupação de vagas

## 1. Visão geral e escopo

Transforma eventos publicados em ingressos. Implementa a vitrine pública, a compra do participante, a reserva atômica da vaga, o código único e "Meus ingressos". É a fonte única de verdade para vagas ocupadas e para o preço pago, que F04, F05, F06 e F07 consomem. Cobre R05, R06, R07 e R09.

**Consome de F01:** sessão do participante, `store.LOCK`, `store.tx()`, `store.new_id()`, `store.new_code()`, helpers de UI.
**Consome de F02:** `list_public_events()`, `get_event()`, `occupied_seats()`, preço vigente e lotação.
**Fornece a F04/F05/F06/F07:** `tickets.create_ticket`, `tickets.set_ticket_status`, `tickets.get_ticket`, `tickets.list_tickets_for_event`, `tickets.list_tickets_for_user`, `tickets.available_seats`, `tickets.validate_card`.

## 2. Componentes e arquivos

| Arquivo | Papel |
|---|---|
| `app/tickets.py` | Domínio do ingresso e das vagas. Toda escrita usa `store.LOCK` + `store.tx()` (`BEGIN IMMEDIATE`). |
| `app/routes/f03_purchase.py` | `ROUTES` com `GET /`, `POST /buy/{event_id}`, `GET /my-tickets`. |

## 3. Modelo de dados

```sql
CREATE TABLE IF NOT EXISTS tickets (
  id TEXT PRIMARY KEY,                 -- tkt_xxxxxxxx
  code TEXT NOT NULL UNIQUE,           -- 8 caracteres maiúsculos
  event_id TEXT NOT NULL,
  buyer_email TEXT NOT NULL,
  buyer_user_id TEXT,                  -- nulo para compras pela API
  price_cents INTEGER NOT NULL,        -- preço vigente no momento da compra
  status TEXT NOT NULL CHECK (status IN
    ('pending','confirmed','declined','cancelled','refunded')),
  checked_in INTEGER NOT NULL DEFAULT 0,
  card_last4 TEXT NOT NULL,
  created_at TEXT NOT NULL,
  FOREIGN KEY (event_id) REFERENCES events(id)
);
CREATE INDEX IF NOT EXISTS idx_tickets_event ON tickets(event_id, status);
CREATE INDEX IF NOT EXISTS idx_tickets_user ON tickets(buyer_user_id);
```

## 4. Contratos de entrada e saída

- `validate_card(card_number)` → `True` somente para 16 dígitos numéricos.
- `available_seats(event)` → `0` se `cancelled`; senão `max(0, capacity − (pending + confirmed))`.
- `create_ticket(event_id, buyer_email, card_number, buyer_user_id=None)` → dict com `status='pending'`; lança `PurchaseError` com `code` em `invalid_request`, `event_not_available` ou `sold_out`.
- `set_ticket_status(ticket_id, status)` → atualiza somente se o estado atual permitir (implementado em F04, mas a função é criada aqui).
- `list_tickets_for_user(user_id)` e `list_tickets_for_event(event_id)` → listas de dicts.
- `GET /` renderiza eventos de `list_public_events()`; sem vaga, mostra "Ingressos esgotados" no lugar do botão.
- `POST /buy/{id}` exige sessão de participante; responde redirecionamento para `/my-tickets` com aviso.

## 5. Regras de negócio e erros

- Compra nasce `pending`, responde sem esperar o gateway (R06) e já ocupa vaga (R05).
- `available = capacity − (pending + confirmed)`; vaga de pendente é liberada na recusa (R08).
- Sem vaga, vitrine exibe "Ingressos esgotados" e API usa `409 sold_out` (R07).
- Concorrência: `with store.LOCK`, `with store.tx()`: recontar ocupadas dentro da transação e inserir o ingresso antes de `commit`. `BEGIN IMMEDIATE` impede que outra conexão inicie escrita; o travamento de processo cobre múltiplas threads no mesmo servidor.
- Código único gerado com retry em caso de colisão ínfima.
- "Meus ingressos" mostra evento, status e código de cada compra do participante (R09).
- Cartão fora do formato de 16 dígitos: erro `invalid_request` antes de criar o ingresso.
- Evento em rascunho ou cancelado: erro `event_not_available`; nenhuma vaga é tocada.

## 6. Estratégia de testes

- `tests/test_f03.py`: `test_compra_pendente_ocupa_vaga`, `test_recusa_libera_vaga`, `test_sold_out`, `test_codigo_unico`, `test_preço_congelado`, `test_meus_ingressos`.
- `tests/test_concurrency.py`: 30 threads em evento de lotação 5; exatamente 5 compras criadas e 25 recusas, repetido em dois eventos.
- Integração: vitrine com eventos publicados/rascunho e API de parceiros (F05).

## 7. Decisões e premissas

- Um ingresso por compra, sem carrinho (fora de escopo).
- `buyer_user_id` nulo identifica compra da API; ela ainda conta para lotação painel, check-in e cancelamento.
- O bloqueio é feito no processo por `threading.RLock`, adequado ao servidor único; o `BEGIN IMMEDIATE` protege também contra um segundo processo usando o mesmo arquivo.
- O preço é copiado do evento para o ingresso no instante da compra; mudanças futuras no evento não afetam o ingresso.
