# F01 — Plataforma-base, autenticação e semente

## 1. Visão geral e escopo

Recurso de fundação. Cria o esqueleto executável do produto: aplicação Python 3.13 usando apenas a biblioteca padrão, banco SQLite, despachante HTTP com descoberta automática de rotas, camada de sessão/cookie, semente idempotente e os três scripts de ambiente (subir, derrubar, portões). Entrega a identidade autenticada que F02, F03, F06 e F07 consomem.

**Incluído:** layout `app/`, servidor `ThreadingHTTPServer`, `app/store.py`, `app/auth.py`, `app/config.py`, `app/ui.py`, `app/routes/f01_auth.py`, `Dockerfile`, `docker-compose.yml`, `scripts/up.sh`, `scripts/down.sh`, `scripts/gates.sh`, `scripts/seed.py`, testes de fundação.

**Fornecido a outros recursos:** sessão com `(id, nome, papel)`; contas da semente; `store.connect()`, `store.init_db()`, `store.LOCK`, `store.tx()`, `store.new_id()`, `store.new_code()`; helpers de UI e autenticação.

**Diferido:** qualquer regra de domínio de eventos, compra, gateway ou painel.

## 2. Componentes e arquivos

| Arquivo | Papel |
|---|---|
| `app/config.py` | Leitura de variáveis de ambiente no momento da chamada: `CATRACA_DB`, `CATRACA_SECRET`, `CATRACA_API_KEY`, `CATRACA_GATEWAY_FAST`, `CATRACA_PORT`. |
| `app/store.py` | Conexões SQLite (row factory, `check_same_thread=False`, timeout 30 s), `init_db()`, `tx()` (`BEGIN IMMEDIATE`), `LOCK` global, geradores de ID/código. |
| `app/auth.py` | `hash_password`, `verify_password`, `encode_session`, `decode_session`, `current_user(handler)`, `require(handler, papeis)`. |
| `app/server.py` | Descobre módulos em `app/routes/`, `app/fragments/` e `app/workers/`; despacha `(metodo, regex, funcao)`; trata `404`, erros e cookies. |
| `app/ui.py` | `page(title, body, user)`, `escape`, `label_status`, `flash(message)`, helpers de formulário. |
| `app/routes/f01_auth.py` | `ROUTES` com `GET/POST /login`, `GET/POST /register`, `POST /logout`. |
| `scripts/seed.py` | Insere organizador A, organizador B e participante se ausentes. |
| `Dockerfile`, `docker-compose.yml` | Imagem Python e serviços `web` e `test`. |
| `scripts/up.sh`, `scripts/down.sh`, `scripts/gates.sh` | Subida, derrubada e portões. |

## 3. Modelo de dados

```sql
CREATE TABLE IF NOT EXISTS users (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  email TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  role TEXT NOT NULL CHECK (role IN ('participante','organizador')),
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS events (...);   -- criada em F02
CREATE TABLE IF NOT EXISTS tickets (...);  -- criada em F03
```

`init_db()` é idempotente e usa `CREATE TABLE IF NOT EXISTS`; nunca apaga dados existentes.

## 4. Contratos de entrada e saída

- `store.connect()` → `sqlite3.Connection` com `row_factory = sqlite3.Row`.
- `store.tx()` → context manager que executa `BEGIN IMMEDIATE`, faz `commit`/`rollback`.
- `store.new_id(prefixo)` → `prefixo_` + 8 caracteres minúsculos/ dígitos aleatórios.
- `store.new_code()` → 8 caracteres maiúsculos sem ambiguidade (`ABCDEFGHJKLMNPQRSTUVWXYZ23456789`).
- `auth.current_user(handler)` → dict ou `None`, lido do cookie `session` assinado com HMAC-SHA256.
- `auth.require(handler, papeis)` → redireciona visitante para `/login` e devolve `403` para papel errado.
- Contexto de rota recebido pela função: `ctx.handler`, `ctx.params` (grupos da regex), `ctx.query`, `ctx.body` (dict quando JSON/form), `ctx.user`.

## 5. Regras de negócio e erros

- Senhas armazenadas como `pbkdf2_hmac('sha256', senha, salt, 120000)`; comparação com `hmac.compare_digest`.
- Cookie: `base64url(payload).hex` + `.` + HMAC; expira em 7 dias; inválido equivale a visitante.
- E-mail duplicado em registro: mensagem "E-mail já cadastrado", nenhuma conta criada.
- A semente usa `INSERT ... ON CONFLICT(email) DO NOTHING` e é executada no `STARTUP` do servidor.
- As três rotas de API de parceiros não dependem de sessão: a chave é configurada por ambiente.

## 6. Estratégia de testes

- `tests/test_f01.py`: `test_seed_idempotente`, `test_hash_e_verificacao`, `test_sessao_invalida_e_valida`, `test_registro_duplicado`, `test_init_db_idempotente`.
- Comando: `python -m unittest discover -s tests -v`, executado dentro do serviço `test` por `scripts/gates.sh`.

## 7. Decisões e premissas

- Biblioteca padrão evita `pip install` na subida e reduz superfície de falha em clone limpo.
- SQLite em modo WAL com uma única conexão por operação; o `LOCK` global serializa escritas de domínio e é reutilizado por F03/F07.
- Segredo de sessão e chave de parceiro têm valores padrão documentados apenas para desenvolvimento local; o avaliador usa os padrões.
- O despachante por descoberta de arquivos permite que ondas paralelas adicionem rotas sem editar `server.py`, reduzindo conflitos de mesclagem.
