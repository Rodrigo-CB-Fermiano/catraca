# F02 — Gestão de eventos do organizador

## 1. Visão geral e escopo

Implementa o ciclo de vida do evento: criação como rascunho, edição, publicação e a página de gerenciamento com endereço próprio. Fornece o objeto evento — com preço vigente, lotação e estado — que F03, F05, F06 e F07 consomem. Aplica as regras R01 a R04 e a isolação de organizadores do R13.

**Incluído:** `app/events.py`, `app/routes/f02_events.py`, tabela `events`, rotas `/org/events`, `/org/events/{id}`, `/org/events/create`, `/org/events/{id}/edit`, `/org/events/{id}/publish`, renderização condicional para evento cancelado.

**Consome de F01:** sessão com `id`, `nome` e `papel`; `store.connect`, `store.tx`, `store.LOCK`, `store.new_id`; `auth.require`; `ui.page`.

**Fornece:** `events.create_event`, `events.update_event`, `events.publish_event`, `events.get_event`, `events.list_events_for_owner`, `events.list_public_events`, `events.occupied_seats`, `events.is_cancelled` — e o registro serializável do evento.

**Diferido:** cancelamento (F07), check-in e painel (F06), venda (F03).

## 2. Componentes e arquivos

| Arquivo | Papel |
|---|---|
| `app/events.py` | Funções de domínio do evento; todas as mutações usam `store.LOCK` + `store.tx()`. |
| `app/routes/f02_events.py` | `ROUTES` com as rotas de listagem, criação, edição, publicação e página de gerenciamento. |
| `app/fragments/` | A página de gerenciamento inclui dinamicamente fragmentos de outros recursos via descoberta de arquivos. |

## 3. Modelo de dados

```sql
CREATE TABLE IF NOT EXISTS events (
  id TEXT PRIMARY KEY,
  owner_id TEXT NOT NULL,
  name TEXT NOT NULL,
  starts_at TEXT NOT NULL,       -- ISO 8601 com offset
  location TEXT NOT NULL,
  capacity INTEGER NOT NULL CHECK (capacity >= 1),
  price_cents INTEGER NOT NULL CHECK (price_cents > 0),
  status TEXT NOT NULL CHECK (status IN ('rascunho','publicado')),
  cancelled INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL,
  FOREIGN KEY (owner_id) REFERENCES users(id)
);
CREATE INDEX IF NOT EXISTS idx_events_owner ON events(owner_id);
CREATE INDEX IF NOT EXISTS idx_events_status ON events(status, cancelled);
```

`occupied_seats(event_id)` conta ingressos com estado `pending` ou `confirmed` na tabela criada por F03; antes de F03 existir, retorna zero.

## 4. Contratos de entrada e saída

- `create_event(owner_id, name, starts_at, location, capacity, price_cents)` → dict do evento com `status='rascunho'`; lança `ValidationError` com mensagem em português.
- `update_event(owner_id, event_id, **campos)` → dict atualizado; recusa evento cancelado, lotação abaixo de `occupied_seats` e data passada.
- `publish_event(owner_id, event_id)` → alterna `rascunho` → `publicado`; recusa cancelado.
- `get_event(event_id)` → dict ou `None`; `list_public_events()` → publicados e não cancelados; `list_events_for_owner(owner_id)` → apenas do dono.
- Página `/org/events/{id}` devolve `404` com corpo genérico quando o evento não pertence ao organizador autenticado.

## 5. Regras de negócio e erros

- Início no futuro na criação **e** na edição (R01); data no passado rejeitada com "A data de início deve estar no futuro".
- `capacity` inteiro ≥ 1, `price_cents` > 0; preço é guardado no evento e copiado para cada ingresso na compra (R03).
- Evento nasce rascunho; só publicado e não cancelado aparece na vitrine/API (R02).
- Lotação nunca menor que `pending + confirmed` (R03/R05); aumento sempre aceito.
- Cancelado não pode ser editado nem republicado; a página mostra aviso e esconde formulários.
- Erros de validação retornam ao formulário com a mensagem e sem gravação parcial.

## 6. Estratégia de testes

- `tests/test_f02.py`: `test_criacao_rascunho`, `test_data_passado_rejeitada`, `test_lotacao_minima`, `test_aumento_lotacao`, `test_publicacao`, `test_isolamento_owner`, `test_cancelled_nao_editavel`.
- Integração: `test_vitrine_so_publicados` (com F03), `test_api_so_publicados` (com F05).

## 7. Decisões e premissas

- `starts_at` é texto ISO 8601 com offset, comparado após conversão para `datetime` com fuso; sem fuso, assume-se UTC.
- O evento cancelado continua no banco para preservar histórico e painel; `cancelled=1` é o marcador.
- A página de gerenciamento é montada por F02 com fragmentos opcionais, permitindo que F06 e F07 sejam entregues em paralelo sem editar este arquivo.
- `occupied_seats` é definido aqui, mas lê a tabela `tickets` criada por F03; o contrato de F03 garante os estados `pending` e `confirmed`.
