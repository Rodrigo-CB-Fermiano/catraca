# Contrato de comportamento — F03

## Propósito

Fixar a promessa de que uma vaga ocupada por compra pendente não pode ser vendida novamente, nem sob 30 requisições simultâneas, e que o ingresso é emitido na hora.

## Superfícies de verificação

- `HTTP`: `GET $WEB/`, `POST $WEB/buy/{event_id}`, `GET $WEB/my-tickets`.
- `BANCO`: tabela `tickets` com `status`, `code`, `price_cents`, `buyer_user_id`.
- `CLI`: `python -m unittest discover -s tests -v`, rajada concorrente via `curl`/threads.

## Pré-requisitos

### Estado persistente
- `P-F03-EVENTO`: evento publicado, não cancelado, com lotação 2 e preço 10000 centavos.
- `P-F03-USER`: participante autenticado com sessão válida.

### Entradas estáticas
- `P-F03-CARD`: cartão de 16 dígitos `4000000000000001`.

### Configuração
- `P-F03-GATEWAY`: `CATRACA_GATEWAY_FAST=1` nos testes, modo padrão no avaliador.

### Serviços de runtime
- Servidor HTTP iniciado, banco inicializado.

### Dependências externas
- Nenhuma.

## Itens contratuais

### F03-API-01 — Compra pendente e imediata
**Dado** evento publicado com vaga e participante autenticado. **Quando** a compra é enviada. **Então** a resposta chega sem esperar o gateway, cria um ingresso `pending` com código único e a vaga fica ocupada.

### F03-API-02 — Código e preço congelado
**Dado** duas compras no mesmo evento. **Quando** os ingressos são emitidos. **Então** os códigos são diferentes e cada ingresso guarda o preço vigente no momento de sua compra.

### F03-API-03 — Recusa libera vaga
**Dado** ingresso `pending` ocupando vaga. **Quando** muda para `declined`. **Então** a vaga volta a ficar disponível.

### F03-API-04 — Esgotado e validação
**Dado** evento sem vaga disponível, ou cartão com menos de 16 dígitos. **Quando** tenta comprar. **Então** nenhum ingresso é criado; o erro é `sold_out` na primeira situação e `invalid_request` na segunda.

### F03-CONC-01 — Lotação sob concorrência
**Dado** evento novo com lotação 5 e 30 compras simultâneas. **Quando** todas chegam ao mesmo tempo. **Então** exatamente 5 são aceitas e 25 recusadas; `pending + confirmed` nunca passa de 5. O resultado se repete em um segundo evento novo.

### F03-UI-01 — Vitrine e Meus ingressos
**Dado** evento publicado e participante com um ingresso. **Quando** abre `/` e `/my-tickets`. **Então** a vitrine mostra o evento e "Meus ingressos" mostra evento, estado e código.

### F03-UI-02 — Esgotados na vitrine
**Dado** evento sem vaga. **Quando** o participante abre a vitrine ou tenta comprar. **Então** vê "Ingressos esgotados" no lugar da compra.

## Mapa de cobertura

| Critério de aceitação (PRD §9) | Itens |
|---|---|
| AC-F03-01 (R06): Compra na vitrine nasce `pending`, responde sem esperar o gateway e aparece em "Meus ingressos" com evento, estado e código. | F03-API-01, F03-UI-01 |
| AC-F03-02 (R05): Ingresso pendente ocupa vaga; recusa do gateway libera a vaga; evento cancelado tem zero vagas disponíveis. | F03-API-01, F03-API-03 |
| AC-F03-03 (R07): Sem vaga, a vitrine exibe "Ingressos esgotados" e a API responde `409 sold_out`. | F03-API-04, F03-UI-02 |
| AC-F03-04 (R07): Em duas rodadas de 30 compras simultâneas em eventos de lotação 5, há exatamente 5 respostas `202` e 25 `409`, sem ultrapassar a lotação. | F03-CONC-01 |
| AC-F03-05 (R09): Cada ingresso tem código único e "Meus ingressos" mostra evento, status e código. | F03-API-02, F03-UI-01 |
| AC-X-F01-F03: A conta criada em F01 é reconhecida por F03 como compradora, e seus ingressos aparecem em "Meus ingressos". | F03-API-01, F03-UI-01 |
| AC-X-F02-F03: Evento publicado por F02 aparece na vitrine de F03 com preço e lotação corretos; rascunho não aparece e não aceita compra. | F03-UI-01, F03-API-04 |
| AC-X-F03-F04: O ingresso `pending` criado por F03 é liquidado por F04, passando a `confirmed` com a vaga preservada ou a `declined` com a vaga liberada. | F03-API-01, F03-API-03 |
| AC-X-F03-F05: A compra feita pela API em F05 cria em F03 um ingresso pendente com código único, que conta na lotação. | F03-API-01, F03-API-02 |
| AC-X-F03-F06: Códigos de ingressos da vitrine e da API criados em F03 são aceitos no check-in de F06 com a mensagem correta. | F03-API-02 |
| AC-X-F03-F07: Os ingressos de F03 passam a `refunded`/`cancelled` quando F07 cancela o evento, e a vaga deixa de estar disponível. | F03-API-03 |
