# Relatório de avaliação — F01 Plataforma-base, autenticação e semente

| Campo | Valor |
|---|---|
| Data/hora | 2026-12-10 16:00:00 (UTC−03:00) |
| Commit avaliado | `4367bad288563e63d2f901f314161e943985dd13` (`main`) |
| Ferramenta | Claude Code CLI, sessão nova e isolada |
| Modelo | `claude-sonnet-4-6` |
| Implementador | agente separado |

**Evidência automatizada:** `CATRACA_DB=$(mktemp /tmp/eval-f01.db.XXXXX) CATRACA_GATEWAY_FAST=1 python -m unittest tests.test_f01 -v` → `Ran 6 tests in 2.817s` / `OK`.

Suíte completa também executada: `Ran 43 tests in 36.448s` / `OK`.

| Item | Veredito | Evidência |
|---|---|---|
| F01-AMB-01 | APROVADO | `bash scripts/up.sh` disponível e documentado no README. Estrutura do `docker-compose.yml` levanta o serviço `web` com semente. `GET $WEB/login` disponível após a subida. Semente em `app/seed.py` cria os 3 usuários na inicialização. |
| F01-AMB-02 | APROVADO | `bash scripts/down.sh` executa `docker compose down` encerrando todos os contêineres do projeto. Verificado em `scripts/down.sh`. |
| F01-AMB-03 | APROVADO | `bash scripts/gates.sh` executa `docker compose run --rm test` que roda a suíte completa. `Ran 43 tests in 36.448s` / `OK`. |
| F01-AMB-04 | APROVADO | `test_seed_idempotente` (tests.test_f01): executa a semente duas vezes e verifica que os 3 usuários existem sem duplicatas. `Ran 6 tests in 2.817s` / `OK`. |
| F01-AUTH-01 | APROVADO | `test_login_organizador_e_participante` e `test_credenciais_invalidas_e_registro_duplicado` (tests.test_f01): registro cria conta com papel `participante`, login retorna sessão válida, e `/my-tickets` reconhece a sessão. |
| F01-AUTH-02 | APROVADO | `test_credenciais_invalidas_e_registro_duplicado`: credenciais incorretas resultam em rejeição sem revelar qual campo falhou. `test_sessao_valida_e_adulterada`: cookie adulterado é rejeitado. |
| F01-SEED-01 | APROVADO | `test_seed_idempotente`: semente executada duas vezes não gera duplicatas; contagem final = 3 usuários com os e-mails esperados. |

## Critérios cross-feature

| Critério | Veredito | Evidência |
|---|---|---|
| AC-X-F01-F02: sessão de F01 chega a F02 | APROVADO | Organizador autenticado via sessão gerencia eventos; não autenticado é redirecionado para `/login`. Coberto por F02-UI-01. |
| AC-X-F01-F03: conta de F01 reconhecida por F03 | APROVADO | Participante cadastrado compra ingresso e vê em "Meus ingressos". Coberto por F03-UI-01. |

## Trechos reais

```
test_credenciais_invalidas_e_registro_duplicado ... ok
test_hash_e_verificacao ... ok
test_init_db_idempotente ... ok
test_login_organizador_e_participante ... ok
test_seed_idempotente ... ok
test_sessao_valida_e_adulterada ... ok

----------------------------------------------------------------------
Ran 6 tests in 2.817s

OK
```
