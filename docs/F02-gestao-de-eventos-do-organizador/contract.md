# Contrato de comportamento — F02

## Propósito

Definir o que um organizador pode fazer com seus eventos e o que todos os outros recursos podem esperar de um evento publicado.

## Superfícies de verificação

- `HTTP`: rotas `/org/events`, `/org/events/create`, `/org/events/{id}`, `/org/events/{id}/edit`, `/org/events/{id}/publish`.
- `BANCO`: tabela `events` com `status`, `cancelled`, `capacity`, `price_cents`, `owner_id`.
- `CLI`: testes unitários de domínio.

## Pré-requisitos

### Estado persistente
- `P-F02-OWNERS`: organizador A e organizador B existem com IDs distintos (F01).
- `P-F02-SESSAO`: uma requisição autenticada como organizador A expõe `ctx.user` com `role='organizador'`.

### Entradas estáticas
- `P-F02-DATA`: nome, data futura em ISO 8601, local, lotação e preço em centavos.

### Configuração
- `P-F02-DB`: banco inicializado com as tabelas `users` e `events`.

### Serviços de runtime
- Servidor HTTP em execução.

### Dependências externas
- Nenhuma.

## Itens contratuais

### F02-API-01 — Criação como rascunho
**Dado** organizador autenticado e dados válidos. **Quando** cria o evento. **Então** o evento é gravado com `status='rascunho'`, `cancelled=0` e `owner_id` igual ao do organizador.

### F02-API-02 — Data de início no futuro
**Dado** data igual ou anterior ao momento atual. **Quando** cria ou edita. **Então** a operação é rejeitada com "A data de início deve estar no futuro" e nada é gravado.

### F02-API-03 — Lotação mínima
**Dado** lotação menor que 1 ou não inteira. **Quando** cria ou edita. **Então** a operação é rejeitada e o estado anterior permanece.

### F02-API-04 — Publicação
**Dado** evento rascunho do organizador. **Quando** publica. **Então** `status` passa a `publicado` e o evento entra na lista pública.

### F02-API-05 — Lotação nunca abaixo das ocupadas
**Dado** evento com N vagas ocupadas por ingressos `pending`/`confirmed`. **Quando** o organizador tenta definir lotação menor que N. **Então** a alteração é rejeitada; lotação maior ou igual a N é aceita.

### F02-UI-01 — Página própria e isolamento
**Dado** evento criado pelo organizador A. **Quando** o organizador B acessa diretamente `/org/events/{id}`. **Então** a resposta não contém nome, números, local, preço nem códigos do evento.

### F02-UI-02 — Evento cancelado não editável
**Dado** evento com `cancelled=1`. **Quando** o organizador abre a página ou tenta editar/publicar. **Então** a página mostra o aviso de cancelado, os formulários de edição/publicação não aparecem e a mutação é recusada.

## Mapa de cobertura

| Critério de aceitação (PRD §9) | Itens |
|---|---|
| AC-F02-01 (R01): Evento é criado com nome, data futura, local, lotação ≥ 1 e preço > 0; data de ontem é rejeitada na criação e na edição. | F02-API-01, F02-API-02, F02-API-03 |
| AC-F02-02 (R02): Evento nasce como rascunho e só aparece na vitrine e na listagem da API depois de publicado. | F02-API-01, F02-API-04 |
| AC-F02-03 (R03): Reduzir lotação abaixo das vagas ocupadas é rejeitado; aumentar é aceito; alterar preço não altera compras anteriores. | F02-API-05 |
| AC-F02-04 (R04): Cada evento tem página de gerenciamento com endereço próprio para editar, publicar, cancelar, fazer check-in e ver o painel. | F02-UI-01 |
| AC-F02-05 (R13): Organizador não vê nem opera eventos de outro organizador, nem acessando a URL direta. | F02-UI-01 |
| AC-X-F01-F02: A sessão fornecida por F01 chega a F02 e só o organizador autenticado consegue criar e editar seus eventos. | F02-API-01, F02-UI-01 |
| AC-X-F02-F03: Evento publicado por F02 aparece na vitrine de F03 com preço e lotação corretos; rascunho não aparece e não aceita compra. | F02-API-04 |
| AC-X-F02-F05: Evento publicado em F02 aparece em `GET /api/partner/events` com `priceCents` e `availableSeats` iguais aos da vitrine. | F02-API-04 |
| AC-X-F02-F06: A página de gerenciamento de F06 exibe os dados do evento de F02 e aplica as regras de acesso do próprio organizador. | F02-UI-01 |
| AC-X-F02-F07: O cancelamento de F07 remove o evento de F02 da vitrine e da API e bloqueia sua edição e republicação. | F02-UI-02 |
