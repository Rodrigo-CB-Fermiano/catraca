# Relatório de avaliação — F02 Gestão de eventos do organizador

| Campo | Valor |
|---|---|
| Data/hora | 2026-12-10 13:05:29 (UTC−03:00) |
| Commit avaliado | `1db76a9d840e70f406a79f02ce4e5c1cab374ba1` (`main`) |
| Ferramenta | OpenCode CLI, sessão nova e isolada (agente general) |
| Modelo | `big-pickle` |
| Implementador | agente separado |

**Nota de checkout:** o checkout local estava em `4367bad` (`docs: corrigir links dos PRs da onda paralela`); `git diff 1db76a9..HEAD` altera apenas `README.md`. Nenhum arquivo de `app/` ou `tests/` difere do commit avaliado.

**Evidência automatizada:** `$env:CATRACA_DB='C:\Users\Rodrigo\AppData\Local\Temp\eval-f02.db'; $env:CATRACA_GATEWAY_FAST='1'; python -m unittest discover -s tests -t . -v` → `Ran 43 tests in 75.718s` / `OK`. Recorte F02: `python -m unittest tests.test_f02 -v` → `Ran 5 tests in 2.202s` / `OK`.

**Evidência HTTP:** servidor em `127.0.0.1:8102` com `CATRACA_DB=C:\Users\Rodrigo\AppData\Local\Temp\eval-f02-web.db` e `CATRACA_GATEWAY_FAST=1`; login e requisições via PowerShell com `CookieContainer`, sem seguir redirects.

| Item | Veredito | Evidência |
|---|---|---|
| F02-API-01 | APROVADO | `POST /org/events/create` → `303 /org/events/evt_z5cite44`; banco: `status=rascunho`, `cancelled=0`, `owner_id=usr_6rzz56ss`, `capacity=5`, `price_cents=10000`; `owner_id` igual ao da orgA (`usr_6rzz56ss`). Página: `Estado: rascunho`, `R$ 100.00`. |
| F02-API-02 | APROVADO | Criação com `2020-01-01T10:00:00-03:00` → `400` com flash `A data de início deve estar no futuro`; contagem de eventos `1/1`. Edição com a mesma data → `400`, mesmo flash, e `dbStartsAt=2027-01-20T21:00:00-03:00` (inalterado). |
| F02-API-03 | APROVADO | Criação com lotação `0` → `400`, flash `A lotação deve ser um inteiro maior ou igual a 1`, contagem `1/1`. Criação com lotação `2.5` (formulário) → `400`. Edição para `0` → `400`, flash idêntico, `dbCapacity=5` (inalterado). |
| F02-API-04 | APROVADO | Antes de publicar: `VITRINE containsName=False` e `API containsId=False`. `POST /org/events/evt_z5cite44/publish` → `303`; banco `status=publicado, cancelled=0`; depois: `VITRINE containsName=True` e `API containsId=True`. |
| F02-API-05 | APROVADO | Três compras deixaram `TICKETS_OCCUPIED=3` (`confirmed,confirmed,confirmed`). Reduzir para `1` → `400`, flash `A lotação não pode ficar menor que as 3 vagas ocupadas`, `dbCapacity=5`. Reduzir para `3` (igual às ocupadas) → `303`, `dbCapacity=3`. Reduzir para `2` → `400`, `dbCapacity=3`. Aumentar para `10` → `303`, `dbCapacity=10`. |
| F02-UI-01 | APROVADO | orgB em `GET /org/events/evt_z5cite44` → `404` com corpo exato `<h1>404 — Não encontrado</h1>`; sem vazamento: `name=False`, `location=False`, `price=False`, `id=False`. Lista da orgB não contém o evento; `POST .../edit` da orgB → `404`, com `dbName=Jazz Avaliacao`. Visitante → `303 /login`. |
| F02-UI-02 | APROVADO | Cancelamento → `303`; banco `cancelled=1, status=publicado`. `GET` da página → `200`, com `Evento cancelado`, e sem formulários: `editForm=False`, `publishButton=False`, `editAction=False`. Edição direta → `400`, flash `Evento cancelado não pode ser editado`, `dbName=Jazz Avaliacao`. Publicação direta → `400`, flash `Evento cancelado não pode ser publicado`, banco ainda `status=publicado, cancelled=1`. API pública após cancelar: `containsId=False`. |

## Trechos reais

Suíte completa:

```text
test_criacao_rascunho_e_publicacao (tests.test_f02.TestF02...) ... ok
...
test_sai_da_vitrine_e_compra_recusada (tests.test_f07.TestF07...) ... ok

----------------------------------------------------------------------
Ran 43 tests in 75.718s

OK
```

Criação, publicação, validação de data e de lotação:

```text
LOGIN_A status=303 location=/org/events
CREATE_VALID status=303 location=/org/events/evt_z5cite44
DB_CREATED=rascunho|0|usr_6rzz56ss|5|10000
DB_OWNER_A=usr_6rzz56ss
PAST_CREATE status=400 msgFuture=True count=1/1
PAST_EDIT status=400 msgFuture=True dbStartsAt=2027-01-20T21:00:00-03:00
CAP_ZERO_CREATE status=400 msgCap=True count=1/1
NONINT_CREATE status=400 msgCap=True
CAP_ZERO_EDIT status=400 msgCap=True dbCapacity=5
VITRINE_BEFORE_PUBLISH containsName=False
API_BEFORE_PUBLISH status=200 containsId=False
PUBLISH status=303 location=/org/events/evt_z5cite44?msg=Evento+publicado
DB_AFTER_PUBLISH=publicado|0
VITRINE_AFTER_PUBLISH containsName=True
API_AFTER_PUBLISH status=200 containsId=True
```

Mensagens exatas devolvidas ao formulário:

```text
FLASH_PAST_CREATE=A data de início deve estar no futuro
FLASH_PAST_EDIT=A data de início deve estar no futuro
FLASH_CAP_ZERO_EDIT=A lotação deve ser um inteiro maior ou igual a 1
FLASH_CAP_OCCUPIED=A lotação não pode ficar menor que as 2 vagas ocupadas
```

Lotação versus vagas ocupadas:

```text
TICKETS_OCCUPIED=3 statuses=confirmed,confirmed,confirmed
CAP_BELOW_OCCUPIED status=400 msgOccupied=True dbCapacity=5
CAP_EQUAL_OCCUPIED status=303 dbCapacity=3
CAP_BELOW_AGAIN status=400 dbCapacity=3
CAP_INCREASE status=303 dbCapacity=10
```

Isolamento do organizador:

```text
ORG_B_DIRECT status=404 body=<h1>404 — Não encontrado</h1>
ORG_B_LEAK name=False location=False price=False id=False
ORG_B_LIST status=200 containsId=False containsName=False
ORG_B_EDIT status=404 dbName=Jazz Avaliacao
ANON_DIRECT status=303 location=/login
```

Evento cancelado:

```text
CANCEL status=303 location=/org/events/evt_z5cite44?msg=Evento+cancelado
DB_CANCELLED=1|publicado
GET_CANCELLED status=200 notice=True editForm=False publishButton=False editAction=False
HTML_CANCELLED_DIV=<div class='event'><p><strong>Jazz Avaliacao</strong></p><p>Início: 2027-01-20T21:00:00-03:00 | Local: Bar do Porto</p><p>Lotação: 10 | Preço: R$ 100.00 | Estado: cancelado</p></div>
CANCELLED_EDIT_FLASH=Evento cancelado não pode ser editado status=400
CANCELLED_PUBLISH_FLASH=Evento cancelado não pode ser publicado status=400
API_AFTER_CANCEL status=200 containsId=False
```

## Resumo

- Todos aprovados: **sim**.
- Reprovados: **nenhum**.
- Aprovados: F02-API-01, F02-API-02, F02-API-03, F02-API-04, F02-API-05, F02-UI-01, F02-UI-02.

## Observações

- `tests/test_f02.py` tem 5 testes e não usa exatamente os nomes listados na estratégia da spec (`test_lotacao_minima`, `test_aumento_lotacao`, `test_publicacao`, `test_isolamento_owner`, `test_cancelled_nao_editavel`). A redução abaixo das vagas ocupadas e a página de evento cancelado foram verificadas por HTTP neste relatório; o bloqueio de edição/publicação de cancelado também é exercitado por `tests/test_f07.py`.
- Nenhuma falha de comportamento foi observada nos 7 itens contratuais avaliados.
