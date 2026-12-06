# Catraca — MVP de ingressos para eventos pequenos

Produto construído em modo agente a partir do brief em `desafio_tecnico.txt`. Vitrine pública, compra de ingressos, API de parceiros, check-in, painel e cancelamento, com as regras R01–R13 rastreadas no PRD e verificadas por contratos executáveis.

## Como rodar

Pré-requisitos: **Docker** com `docker compose`, **Git** e **curl**. O runtime da aplicação roda inteiro em container, então não é preciso instalar Python na máquina. Para conveniência, os scripts também funcionam no WSL.

```bash
git clone https://github.com/Rodrigo-CB-Fermiano/catraca.git
cd catraca

bash scripts/up.sh      # sobe tudo com semente incluída, um único comando
bash scripts/gates.sh   # portões: testes automatizados (inclui concorrência)
bash scripts/down.sh    # derruba portas e contêineres do projeto
```

A subida espera o servidor responder em `$WEB` e executa a semente na inicialização. A semente é idempotente: subir de novo depois de derrubar não gera erro nem duplicatas.

## Endereços

- `$WEB` = `http://localhost:8080` — vitrine, autenticação, área do organizador, Meus ingressos.
- `$API` = `http://localhost:8080` — API de parceiros sob `/api/partner`.
- Chave de parceiro (`X-Api-Key`): **`catraca-parceiro-2026`**

Exemplos:

```bash
curl -s -H "X-Api-Key: catraca-parceiro-2026" "$API/api/partner/events"

curl -s -X POST "$API/api/partner/events/$E1/purchases" \
  -H "X-Api-Key: catraca-parceiro-2026" -H "Content-Type: application/json" \
  -d '{"buyerEmail":"t2@example.com","cardNumber":"4000000000000001"}'

curl -s -H "X-Api-Key: catraca-parceiro-2026" "$API/api/partner/tickets/$T2"
```

## Credenciais da semente

| Conta | E-mail | Senha | Papel |
|---|---|---|---|
| Organizador A | `orgA@catraca.test` | `senha123` | organizador |
| Organizador B | `orgB@catraca.test` | `senha123` | organizador |
| Participante | `ana@catraca.test` | `senha123` | participante |

Participantes adicionais são criados em `/register`. Organizadores **não** são criados pelo produto.

### Gateway simulado (modo padrão)

| Final do cartão | Resultado | Atraso |
|---|---|---|
| `0001` | aprovado | 2–5 s |
| `0002` | recusado | 2–5 s |
| `0003` | aprovado | 30–40 s |
| `0004` | recusado | 30–40 s |
| qualquer outro | recusado | 2–5 s |

Cartões têm 16 dígitos (ex.: `4000000000000001`). Nenhuma chave de pagamento real é usada. Para testes locais rápidos, `CATRACA_GATEWAY_FAST=1` reduz os atrasos; o modo padrão do avaliador segue a tabela acima.

## Mapa dos artefatos

| Artefato | Caminho |
|---|---|
| Brief | `desafio_tecnico.txt` |
| PRD (7 recursos, dependências, ondas, critérios cross-feature) | `docs/PRD.md` |
| Estado do projeto | `docs/prd_progress.json` |
| Especificação / plano / contrato por recurso | `docs/<ID>-<nome>/spec.md`, `plan.md`, `contract.md` |
| Relatórios de avaliação independente | `docs/<ID>-<nome>/reports/*.md` |
| Código | `app/` (`routes/`, `fragments/`, `startup/`, `workers/`) |
| Testes automatizados | `tests/` |
| Porta de entrada dos agentes | `AGENTS.md` (`CLAUDE.md` aponta para ele) |
| Scripts de ambiente | `scripts/up.sh`, `scripts/down.sh`, `scripts/gates.sh` |
| Verificação local do fluxo do avaliador | `scripts/verify_flow.py` |

Recursos: F01 plataforma/autenticação, F02 eventos, F03 compra/vagas, F04 gateway, F05 API de parceiros, F06 check-in/painel, F07 cancelamento.

### PRs da onda paralela (Onda 5)

A onda 5 foi implementada em três branches simultâneos, cada um com seus próprios commits, e integrada por PRs:

- F05 — API de parceiros: `feature/f05-api-parceiros` → [PR #1](https://github.com/Rodrigo-CB-Fermiano/catraca/pull/1)
- F06 — Check-in e painel: `feature/f06-checkin-painel` → [PR #3](https://github.com/Rodrigo-CB-Fermiano/catraca/pull/3)
- F07 — Cancelamento e estornos: `feature/f07-cancelamento` → [PR #2](https://github.com/Rodrigo-CB-Fermiano/catraca/pull/2)

## Decisões técnicas

- **Pilha:** Python 3.13 com biblioteca padrão, SQLite e `ThreadingHTTPServer` em container `python:3.13-slim`. Sem `pip install`, sem framework e sem serviços externos: um clone limpo sobe com `docker compose up`, e o avaliador só precisa de Docker, Git e Node LTS (que não é usado pela aplicação). Rotas e fragmentos são descobertos por arquivo, o que permitiu escrever a onda paralela sem editar `app/server.py`.
- **R07 sob concorrência:** `tickets.create_ticket` executa, dentro de `store.LOCK` ( Lock global de processo) e `store.tx()` (`BEGIN IMMEDIATE`), a recontagem de `pending + confirmed` e a inserção do ingresso antes do commit. Qualquer thread que chegue depois vê a vaga já ocupada e recebe `sold_out`. A prova automatizada roda 30 compras simultâneas em dois eventos de lotação 5 e exige exatamente 5 respostas `202` e 25 `409` (`tests/test_f03.py`, `tests/test_f05.py`).
- **Resposta assíncrona do gateway:** a compra é gravada como `pending` e respondida antes do agendamento. O worker dorme o atraso configurado e só escreve `confirmed`/`declined` se o ingresso continuar `pending` **e** o evento não estiver cancelado, tudo na mesma transação. Assim, um gateway lento que responde depois do cancelamento não ressuscita o ingresso.
- **Avaliação isolada:** cada recurso foi avaliado por um agente com sessão nova, que não participou da implementação, contra o `contract.md` do recurso. Cada relatório registra data, commit avaliado, ferramenta/modelo e o veredito de cada item com evidência; relatórios são imutáveis após o commit que os cria. Um fluxo completo é rodado na `main` ao final para capturar regressões entre recursos (`scripts/verify_flow.py`).
- **Receita:** o preço é copiado para o ingresso na compra (R03) e a receita soma apenas ingressos ainda `confirmed`; estornados não entram (R12).
- **Check-in:** `checkedIn` é um campo à parte do status; as cinco mensagens do R10 são aplicadas na ordem exata de precedência.

## Verificação do fluxo do avaliador

Com o produto no modo acelerado e a semente pronta:

```bash
CATRACA_GATEWAY_FAST=1 python scripts/verify_flow.py
```

O script percorre os passos 2–17 do fluxo público (eventos E1–E5, compras mistas, sold out, painel, check-in, isolamento entre organizadores, cancelamento com resposta tardia, rajada concorrente e autenticação da API) e imprime `PASS` para cada verificação.

## Regras de entrega

- Um projeto por repositório, tudo na branch `main`.
- Os PRs da onda paralela ficam visíveis no GitHub; as branches podem ser excluídas depois do merge.
- Relatórios de avaliação não são alterados depois do commit que os cria.
