# Plano de implementação — F01

## Pré-requisitos

- Docker com `docker compose`, Python 3.13 local para testes rápidos e PRD em `docs/PRD.md`.
- Nenhum outro recurso implementado: este é a fundação.

## Fase 1 — Estrutura executável e banco

1. Criar `app/` com `config.py`, `store.py` e o esquema idempotente de `users`.
2. Criar `Dockerfile` e `docker-compose.yml` com serviços `web` e `test`, volume de dados e variáveis de ambiente.
3. Criar `scripts/up.sh`, `scripts/down.sh` e `scripts/gates.sh` com `set -euo pipefail`.

## Fase 2 — Servidor e descoberta de rotas

1. Implementar `app/server.py` com despacho por regex, leitura de corpo, cookies e descoberta automática de módulos em `app/routes/`.
2. Implementar `app/ui.py` com layout HTML, escaping e helpers de formulário.
3. Fazer o servidor executar funções `STARTUP` e `WORKERS` descobertas automaticamente.

## Fase 3 — Autenticação e semente

1. Implementar `app/auth.py` com hash, cookie assinado e helpers de exigência de papel.
2. Implementar `app/routes/f01_auth.py` com cadastro, login e logout.
3. Implementar `scripts/seed.py` com os três usuários da semente e registrá-lo como `STARTUP`.

## Fase 4 — Testes e verificação de ambiente

1. Escrever `tests/test_f01.py` cobrindo semente repetida, sessão e cadastro.
2. Rodar os portões, subir, consultar `$WEB` e derrubar; conferir que nenhuma porta ou contêiner permanece.
