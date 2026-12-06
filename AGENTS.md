# AGENTS.md — Catraca

Porta de entrada para agentes que trabalham neste repositório. Leia isto antes de qualquer mudança.

## Comandos do projeto

```bash
bash scripts/up.sh      # sobe tudo a partir de um clone limpo, com semente
bash scripts/down.sh    # derruba tudo o que a subida iniciou
bash scripts/gates.sh   # roda os portões: testes automatizados na main
```

- `$WEB` = `http://localhost:8080`
- `$API` = `http://localhost:8080` (mesmo host/porta, rotas sob `/api/partner`)
- Chave de parceiro: `catraca-parceiro-2026` (cabeçalho `X-Api-Key`)

## Credenciais da semente

| Conta | E-mail | Senha |
|---|---|---|
| Organizador A | `orgA@catraca.test` | `senha123` |
| Organizador B | `orgB@catraca.test` | `senha123` |
| Participante | `ana@catraca.test` | `senha123` |

## Regras do produto

R01–R13 estão em `desafio_tecnico.txt` e são rastreadas em `docs/PRD.md`. Resumo das armadilhas:

- Evento só vende quando está publicado e não cancelado (R02).
- Vaga ocupada = `pending` + `confirmed`; nunca ultrapassar a lotação, nem com 30 compras simultâneas (R05/R07).
- Toda escrita de domínio usa `store.LOCK` + `store.tx()` (`BEGIN IMMEDIATE`).
- Gateway responde depois; só muda ingressos ainda `pending` de eventos não cancelados (R08/R11).
- Cancelamento é atômico e irreversível: `confirmed → refunded`, `pending → cancelled` (R11).
- Receita é a soma do preço pago nos ingressos ainda confirmados; estornado não conta (R03/R12).
- Check-in segue a ordem exata do R10; `checkedIn` é campo à parte, não status.
- Organizador só vê seus eventos, inclusive na URL direta (R13).

## Mapa dos artefatos

- PRD: `docs/PRD.md`
- Estado do projeto: `docs/prd_progress.json`
- Por recurso: `docs/<ID>-<nome>/spec.md`, `plan.md`, `contract.md` e `reports/<data>-avaliacao.md`
- Código: `app/`; rotas em `app/routes/`, fragmentos em `app/fragments/`, startup em `app/startup/`, workers em `app/workers/`
- Testes: `tests/`
- README: `README.md`

## Conventions for agents

- Novas rotas são arquivos em `app/routes/` com `ROUTES = [(metodo, regex, funcao)]`; nunca edite `app/server.py` para adicionar uma rota.
- Fragmentos da página de gerenciamento ficam em `app/fragments/` com `render(event, user)`.
- Cada mudança de comportamento deve atualizar o contrato afetado e ser verificada pelos portões.
- Quem implementa um recurso não escreve o relatório de avaliação desse recurso.
