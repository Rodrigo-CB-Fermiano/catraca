# Contrato de comportamento — F01

## Propósito

Garantir que o ambiente e a identidade prometidos pelo PRD existam e possam ser exercidos por qualquer avaliador, independentemente da pilha usada na implementação.

## Superfícies de verificação

- `CLI`: `bash scripts/up.sh`, `bash scripts/down.sh`, `bash scripts/gates.sh`.
- `HTTP`: `GET $WEB/login`, `POST $WEB/register`, `POST $WEB/login`, `POST $WEB/logout`.
- `BANCO`: tabela `users` com organizador A, organizador B e participante.

## Pré-requisitos

### Estado persistente
- `P-F01-DB`: arquivo de banco criado em `data/catraca.db` (ou `CATRACA_DB`) com a tabela `users`.
- `P-F01-SEED`: três usuários presentes após a subida: `orgA@catraca.test`, `orgB@catraca.test`, `ana@catraca.test`.

### Entradas estáticas
- `P-F01-CRED`: senhas da semente documentadas no README e válidas para login.

### Configuração
- `P-F01-ENV`: `CATRACA_DB`, `CATRACA_SECRET`, `CATRACA_API_KEY`, `CATRACA_GATEWAY_FAST` e `CATRACA_PORT` com valores padrão funcionais.

### Serviços de runtime
- Docker com `docker compose`; porta de `$WEB` livre.

### Dependências externas
- Nenhuma. Gateway simulado é interno e não usa chave real.

## Itens contratuais

### F01-AMB-01 — Subida única
**Dado** um clone limpo. **Quando** `bash scripts/up.sh`. **Então** `$WEB/login` responde `200` em até 60 s e a semente já está presente.

### F01-AMB-02 — Derrubada completa
**Dado** a subida anterior. **Quando** `bash scripts/down.sh`. **Então** nenhuma porta do produto responde e `docker ps` não mostra contêineres com o rótulo do projeto.

### F01-AMB-03 — Portões
**Dado** a `main`. **Quando** `bash scripts/gates.sh`. **Então** o comando termina com código `0` e imprime os testes unitários executados.

### F01-AMB-04 — Reincidência
**Dado** uma subida já derrubada. **Quando** subir de novo. **Então** a subida termina sem erro e as credenciais da semente continuam válidas.

### F01-AUTH-01 — Cadastro e login do participante
**Dado** visitante sem sessão. **Quando** envia nome, e-mail e senha válidos em `/register` e depois faz login. **Então** a conta é criada com papel `participante` e a sessão autenticada é reconhecida em `/my-tickets`.

### F01-AUTH-02 — Credenciais inválidas
**Dado** e-mail ou senha incorretos. **Quando** tenta login. **Então** nenhuma sessão é criada e a resposta não revela qual campo estava errado.

### F01-SEED-01 — Idempotência
**Dado** a semente já executada. **Quando** executada outra vez. **Então** o número de usuários com os três e-mails continua igual a três e o comando termina com código `0`.

## Mapa de cobertura

| Critério de aceitação (PRD §9) | Itens |
|---|---|
| AC-F01-01: Em clone limpo, um único comando de subida deixa `$WEB` acessível com a semente incluída, sem passos adicionais. | F01-AMB-01 |
| AC-F01-02: A semente cria organizador A, organizador B e participante, e rodar de novo não gera erro nem duplicatas. | F01-SEED-01 |
| AC-F01-03: Um comando derruba tudo o que a subida iniciou: nenhuma porta responde e nenhum contêiner do projeto continua em `docker ps`. | F01-AMB-02 |
| AC-F01-04: Um comando de portões roda testes automatizados na `main` e passa. | F01-AMB-03 |
| AC-F01-05: Participante consegue se cadastrar, entrar e sair; credenciais inválidas não autenticam. | F01-AUTH-01, F01-AUTH-02 |
| AC-X-F01-F02: A sessão fornecida por F01 chega a F02 e só o organizador autenticado consegue criar e editar seus eventos. | F01-AUTH-02 |
| AC-X-F01-F03: A conta criada em F01 é reconhecida por F03 como compradora, e seus ingressos aparecem em "Meus ingressos". | F01-AUTH-01 |
