# F04 — Gateway simulado e liquidação assíncrona

## 1. Visão geral e escopo

Recebe a ordem de pagamento depois que a compra já foi respondida e liquida o ingresso em segundo plano. Implementa o gateway simulado com os atrasos do brief e, principalmente, a regra de que uma resposta tardia não pode alterar um ingresso cancelado ou estornado. Fornece a F05, F06 e F07 a garantia de que os estados `confirmed`/`declined` são definitivos dentro das condições vigentes.

**Consome de F03:** `tickets.get_ticket`, `tickets.set_ticket_status` e o `card_last4` registrado na compra.
**Fornece:** `gateway.schedule(ticket_id, last4)`, `gateway.resolve(ticket_id, last4)`, `gateway.recover_pending()` e o worker inicializado automaticamente pelo servidor.

## 2. Componentes e arquivos

| Arquivo | Papel |
|---|---|
| `app/gateway.py` | Tabela de atrasos, decisão aprova/recusa, atualização condicional do ingresso e recuperação de pendentes. |
| `app/workers/f04_gateway.py` | Expõe `start()`; o servidor chama todos os `start()` após `init_db()` e `STARTUP`. |

## 3. Modelo de dados

Não cria tabelas. Usa `tickets.status`, `tickets.card_last4` e `events.cancelled` como estado compartilhado. Nenhum registro de job é persistido: a recuperação percorre ingressos `pending` na inicialização e reagenda cada um.

## 4. Contratos de entrada e saída

- `gateway.delay_for(last4)` → segundos: `0001` e `0002` entre 2 e 5; `0003` e `0004` entre 30 e 40; outros entre 2 e 5. Com `CATRACA_GATEWAY_FAST=1`, reduz para 0,05 s (somente testes).
- `gateway.approved(last4)` → `True` para `0001` e `0003`; `False` para os demais.
- `gateway.schedule(ticket_id, last4)` → inicia `threading.Thread(daemon=True)` que dorme o atraso e chama `resolve`.
- `gateway.resolve(ticket_id, last4)` → dentro de `store.LOCK` + `store.tx()`, relê o ingresso; se `status != 'pending'` ou evento cancelado, não faz nada; senão grava `confirmed` ou `declined`.
- `gateway.recover_pending()` → reagenda todos os ingressos pendentes existentes.

## 5. Regras de negócio e erros

- A compra responde antes do gateway: o agendamento ocorre depois do `commit` da criação do ingresso (R06/R08).
- Aprovação mantém a vaga ocupada; recusa muda o ingresso para `declined` e libera a vaga (R08).
- Cancelamento do evento muda `pending` → `cancelled` e `confirmed` → `refunded`; a resposta tardia encontra `status` diferente de `pending` e é descartada (R11).
- Mesmo que o evento ainda não esteja marcado como cancelado no instante da leitura, a transação de cancelamento e a de liquidação são serializadas pelo `LOCK`, preservando a precedência do cancelamento.
- Falha no worker não altera o ingresso; ele permanece `pending` para a recuperação.

## 6. Estratégia de testes

- `tests/test_f04.py`: `test_tabela_atrasos`, `test_aprovacao_e_recusa`, `test_resposta_tardia_ignorada`, `test_recuperacao_pendentes`.
- Integração: `test_fluxo_apos_5s` (cartão `0001` confirma), `test_liberacao_apos_recusa`, `test_cancelamento_antes_da_resposta_lenta`.

## 7. Decisões e premissas

- Thread daemon por ingresso evita dependência de fila externa e mantém o MVP com biblioteca padrão.
- Os atrasos são sorteados por `random.uniform(low, high)`; o limite superior de 5 s é respeitado para garantir "em até 5 segundos".
- O modo acelerado por variável de ambiente existe apenas para testes locais; o modo padrão segue a tabela do brief.
- A decisão é feita pelo último dígito gravado no momento da compra, não por reenvio do número completo.
