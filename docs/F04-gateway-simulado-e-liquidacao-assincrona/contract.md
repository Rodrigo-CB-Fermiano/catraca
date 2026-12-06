# Contrato de comportamento — F04

## Propósito

Garantir que a liquidação assíncrona seja rápida quando prometido e que nunca reescreva o estado de um ingresso já cancelado ou estornado.

## Superfícies de verificação

- `CLI`: funções puras `delay_for` e `approved`, testes unitários e consultas ao banco.
- `HTTP`: "Meus ingressos" e consulta de ingresso pela API de parceiros após a liquidação.
- `BANCO`: `tickets.status` e `events.cancelled`.

## Pré-requisitos

### Estado persistente
- `P-F04-TICKET`: ingresso `pending` com `card_last4` gravado e evento não cancelado.

### Entradas estáticas
- `P-F04-CARDS`: cartões terminados em `0001`, `0002`, `0003`, `0004` e outros.

### Configuração
- `P-F04-MODE`: modo padrão com atrasos reais; `CATRACA_GATEWAY_FAST=1` apenas nos testes automatizados.

### Serviços de runtime
- Servidor com worker do gateway iniciado.

### Dependências externas
- Nenhuma: o gateway é simulado e não exige chave de pagamento.

## Itens contratuais

### F04-API-01 — Tabela de atrasos e decisão
**Dado** os finais `0001`, `0002`, `0003`, `0004` e `9999`. **Quando** o gateway é acionado. **Então** `0001` aprova em 2–5 s, `0002` recusa em 2–5 s, `0003` aprova em 30–40 s, `0004` recusa em 30–40 s e `9999` recusa em 2–5 s.

### F04-API-02 — Aprovação e recusa
**Dado** ingresso pendente ocupando vaga. **Quando** o gateway aprova. **Então** o ingresso fica `confirmed` e a vaga continua ocupada. **Quando** recusa. **Então** fica `declined` e a vaga é liberada.

### F04-API-03 — Resposta tardia não muda cancelado
**Dado** ingresso `pending` de cartão final `0003` e evento cancelado antes de 30 s. **Quando** a resposta aprovada chega depois. **Então** o ingresso permanece `cancelled` e nenhuma vaga ou receita é criada.

### F04-API-04 — Recuperação
**Dado** ingresso `pending` órfão após reinício. **Quando** o servidor sobe. **Então** o worker reagenda e liquidza o ingresso conforme o cartão.

## Mapa de cobertura

| Critério de aceitação (PRD §9) | Itens |
|---|---|
| AC-F04-01 (R08): Cartão final `0001` aprova em 2–5 s e o ingresso fica `confirmed`; final `0002` recusa em 2–5 s e libera a vaga. | F04-API-01, F04-API-02 |
| AC-F04-02 (R08): Finais `0003` e `0004` respondem em 30–40 s; qualquer outro final é recusado em 2–5 s. | F04-API-01 |
| AC-F04-03 (R11): Resposta que chega depois do cancelamento não muda o status do ingresso. | F04-API-03 |
| AC-X-F03-F04: O ingresso `pending` criado por F03 é liquidado por F04, passando a `confirmed` com a vaga preservada ou a `declined` com a vaga liberada. | F04-API-02 |
| AC-X-F04-F05: A consulta de ingresso pela API em F05 devolve o estado atualizado por F04 e o campo `checkedIn`. | F04-API-02 |
| AC-X-F04-F06: Somente ingressos confirmados por F04 recebem "Entrada liberada" no check-in de F06; pendentes e recusados recebem "Ingresso não confirmado". | F04-API-02 |
| AC-X-F04-F07: Resposta tardia de F04 não altera os ingressos `refunded`/`cancelled` produzidos por F07. | F04-API-03 |
