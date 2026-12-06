# Contrato de comportamento — F06

## Propósito

Fixar as mensagens exatas do check-in e as contagens do painel, incluindo a origem mista (vitrine e API) dos ingressos.

## Superfícies de verificação

- `HTTP`: `POST $WEB/org/events/{id}/checkin` e visualização de `/org/events/{id}`.
- `BANCO`: `tickets.status`, `tickets.checked_in`, `tickets.price_cents`.

## Pré-requisitos

### Estado persistente
- `P-F06-EVENT`: evento do organizador A com ingressos em cinco estados distintos.
- `P-F06-OWNER`: sessão de organizador A; sessões de B e participante disponíveis para teste de acesso.

### Entradas estáticas
- `P-F06-CODES`: códigos válidos, inválido, de outro evento e já utilizado.

### Configuração
- `P-F06-MODE`: gateway acelerado nos testes para produzir ingressos confirmados rapidamente.

### Serviços de runtime
- Servidor HTTP em execução.

### Dependências externas
- Nenhuma.

## Itens contratuais

### F06-API-01 — Precedência do R10
**Dado** um evento com um ingresso confirmado, um pendente, um já com check-in, um código de outro evento e um código inexistente. **Quando** cada código é enviado ao check-in. **Então** as mensagens são, exatamente e nesta ordem de precedência: "Ingresso inválido para este evento", "Evento cancelado", "Ingresso não confirmado", "Ingresso já utilizado", "Entrada liberada".

### F06-API-02 — Check-in irreversível na primeira vez
**Dado** ingresso confirmado sem check-in. **Quando** recebe "Entrada liberada". **Então** `checked_in` passa a `1` e uma segunda tentativa responde "Ingresso já utilizado".

### F06-UI-01 — Painel
**Dado** evento com compras da vitrine e da API em vários estados. **Quando** o dono abre a página de gerenciamento. **Então** o painel mostra Confirmados, Pendentes, Check-ins, Vagas disponíveis, Receita e Estornados conforme R12.

### F06-UI-02 — Preço vigente na receita
**Dado** ingresso comprado a R$ 100 e evento depois redefinido para R$ 150. **Quando** o painel é aberto. **Então** a receita contabiliza R$ 100 para aquele ingresso.

### F06-UI-03 — Acesso restrito
**Dado** participante, visitante e organizador B. **Quando** cada um acessa `/org/events/{id}` do organizador A. **Então** nenhum vê nome, números ou códigos do evento de A.

## Mapa de cobertura

| Critério de aceitação (PRD §9) | Itens |
|---|---|
| AC-F06-01 (R10): As cinco situações de check-in exibem, nessa ordem de precedência, "Ingresso inválido para este evento", "Evento cancelado", "Ingresso não confirmado", "Ingresso já utilizado" e "Entrada liberada". | F06-API-01, F06-API-02 |
| AC-F06-02 (R12): O painel mostra confirmados, pendentes, check-ins, vagas disponíveis, receita e estornados, incluindo vendas da vitrine e da API. | F06-UI-01 |
| AC-F06-03 (R03, R12): A receita usa o preço vigente no momento de cada compra, não o preço atual do evento. | F06-UI-02 |
| AC-F06-04 (R13): Participante, visitante e organizador de outro evento não acessam a página de gerenciamento. | F06-UI-03 |
| AC-X-F02-F06: A página de gerenciamento de F06 exibe os dados do evento de F02 e aplica as regras de acesso do próprio organizador. | F06-UI-01, F06-UI-03 |
| AC-X-F03-F06: Códigos de ingressos da vitrine e da API criados em F03 são aceitos no check-in de F06 com a mensagem correta. | F06-API-01 |
| AC-X-F04-F06: Somente ingressos confirmados por F04 recebem "Entrada liberada" no check-in de F06; pendentes e recusados recebem "Ingresso não confirmado". | F06-API-01 |
