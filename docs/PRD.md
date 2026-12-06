# Catraca — PRD do MVP

## 1. Resumo executivo

A Catraca é uma plataforma de venda de ingressos para eventos pequenos — shows em bar, workshops e meetups. O visitante navega uma vitrine pública; o participante cria sua conta, compra ingressos e acompanha seus códigos em "Meus ingressos"; o organizador (conta criada apenas pela semente) cria, publica, cancela e opera seus próprios eventos numa página de gerenciamento com endereço exclusivo; um parceiro vende pela API com chave.

O valor central é transformar um brief simples em um produto no qual as regras continuam valendo quando os recursos se encontram: uma vaga ocupada por compra pendente não pode ser vendida duas vezes, um evento cancelado não vende nem acumula receita, e um pagamento que responde tarde não ressuscita um ingresso cancelado. Cada compra é respondida imediatamente como `pending` e liquidada por um gateway simulado em segundo plano.

O produto roda localmente com um único comando Docker. A pilha é Python 3.13 (biblioteca padrão) com SQLite e um servidor HTTP embutido, escolhida para reduzir dependências e tornar o comportamento determinístico sob concorrência. A entrega é organizada em sete recursos (F01–F07), com a última onda implementada em paralelo em branches separadas e integrada por PRs.

## 2. Problema e oportunidade

**O problema da primeira tentativa**

- Cada recurso funcionava isolado, mas o sistema quebrava nas fronteiras: evento cancelado continuava aceitando entrada, o painel contava estorno como receita e um show de 100 lugares vendeu 112 ingressos.
- A ausência de uma fonte única de verdade para "vaga ocupada" permitiu que leitura e escrita de lotação divergissem sob compras simultâneas.
- O estado do ingresso era inferido da resposta do gateway em vez de registrado no momento da compra, permitindo que respostas tardias sobrescrevessem cancelamentos.
- Não havia contrato executável entre implementação e avaliação: cada agente declarava sua parte pronta sem provar o que o outro recebia.

**A oportunidade**

- Fazer da vaga um fato persistido no mesmo instante da compra, protegido por transação e travamento explícito (F03).
- Registrar o preço vigente no ingresso e o estado no evento, para que painel, API e check-in leiam o mesmo histórico (F02, F06, F07).
- Tratar a resposta do gateway como um evento condicionado ao estado atual, não como uma ordem absoluta (F04).
- Escrever contratos por recurso com itens verificáveis por comando e critérios cross-feature, e avaliar cada recurso com um agente separado do implementador.

## 3. Público-alvo

### Perfis principais

**Visitante**
- Acessa a vitrine sem login e vê apenas eventos publicados e não cancelados.
- Precisa entender rapidamente se há vagas e qual é o preço.
- É levado ao cadastro quando tenta comprar.

**Participante**
- Cria conta com nome, e-mail e senha; entra e sai quando quiser.
- Compra um ingresso por vez e consulta evento, status e código em "Meus ingressos".
- Recarrega a página para ver a mudança de `pending` para `confirmed` (sem tempo real).

**Organizador**
- Não se cadastra pelo produto: vem da semente (organizador A e organizador B).
- Cria eventos como rascunho, edita, publica, cancela e faz check-in na página de gerenciamento com URL própria.
- Só vê e opera os eventos de sua própria conta, inclusive ao acessar uma URL direta.

**Parceiro (sistema externo)**
- Usa a API com o cabeçalho `X-Api-Key`.
- Lista eventos à venda, compra ingressos e consulta ingressos por identificador.

### Perfil comportamental

Todos os fluxos usam datas com pelo menos um dia de folga, aceitam recarregar a página para observar mudanças de estado e não dependem de e-mail, notificações ou acesso externo.

## 4. Objetivos

**Publicar com segurança** — somente eventos publicados e não cancelados aparecem na vitrine, na API e aceitam compras; medido pelos passos 2, 4, 11 e 13 do fluxo do avaliador.

**Não vender o que não existe** — o número de ingressos `pending` + `confirmed` nunca excede a lotação, mesmo com 30 compras simultâneas; medido por duas rodadas de 30 requisições concorrentes com exatamente 5 respostas `202` e 25 `409`.

**Manter a história financeira correta** — receita é a soma do preço vigente no momento da compra dos ingressos ainda confirmados; medido pelo painel do evento no passo 9 (R$ 350,00) e no passo 14 (R$ 0,00 com um estornado).

**Honrar o cancelamento** — em até 10 segundos, confirmados viram `refunded`, pendentes viram `cancelled`, e nenhuma resposta tardia do gateway altera esses estados; medido pelos passos 12 a 14.

**Provar a integração** — sete recursos com contrato executável, relatório de avaliação independente e um fluxo completo executado na `main` a partir de clone limpo; medido pelos passos 17 e 18.

## 5. Histórias de usuário

### F01. Plataforma-base, autenticação e semente
- Como sistema, quero iniciar a partir de um clone limpo com um único comando, com banco, semente e portas prontas, para que o avaliador não precise de nenhum passo manual.
- Como participante, quero me cadastrar com nome, e-mail e senha e entrar, para comprar ingressos.
- Como organizador, quero entrar com as credenciais da semente, para acessar apenas a minha área.
- Como sistema, quero aceitar a semente mais de uma vez sem erro, para que subir após derrubar funcione.

### F02. Gestão de eventos do organizador
- Como organizador, quero criar um evento com nome, data futura, local, lotação e preço, para prepará-lo antes de vender.
- Como organizador, quero editar meu evento, desde que ele não esteja cancelado e a lotação não fique abaixo das vagas ocupadas.
- Como organizador, quero publicar um rascunho, para que ele entre na vitrine e na API.
- Como organizador, quero acessar a página com endereço próprio do meu evento e não ver eventos de outros organizadores.

### F03. Compra na vitrine e ocupação de vagas
- Como participante, quero comprar um ingresso na vitrine e receber um código único imediatamente, mesmo antes da resposta do gateway.
- Como participante, quero ver "Ingressos esgotados" quando não há vaga, para não perder tempo.
- Como sistema, quero registrar a compra como `pending` e ocupar a vaga na mesma transação, para que duas compras simultâneas não passem da lotação.
- Como participante, quero ver evento, status e código em "Meus ingressos".

### F04. Gateway simulado e liquidação assíncrona
- Como sistema, quero responder a compra sem esperar o gateway e liquidar o ingresso depois, para que a vitrine seja rápida.
- Como sistema, quero aprovar ou recusar conforme o final do cartão e liberar a vaga na recusa.
- Como sistema, quero ignorar a resposta do gateway se o evento tiver sido cancelado ou o ingresso mudado de estado, para que um atraso não desfaça um cancelamento.

### F05. API de parceiros
- Como parceiro, quero listar eventos à venda com `availableSeats` e `priceCents`, para saber o que posso oferecer.
- Como parceiro, quero comprar um ingresso com `buyerEmail` e `cardNumber` e receber `202` com `ticketId`, `code` e `status`.
- Como parceiro, quero consultar um ingresso por `ticketId` e receber `status` e `checkedIn`.
- Como sistema, quero devolver `401`, `422`, `404` e `409` na ordem correta, para que o contrato fixo seja previsível.

### F06. Check-in e painel do organizador
- Como organizador, quero informar um código na página do evento e receber exatamente uma das cinco mensagens do R10.
- Como organizador, quero ver no painel confirmados, pendentes, check-ins, vagas disponíveis, receita e estornados, com os ingressos da vitrine e da API somados.
- Como organizador, quero que a receita use o preço de cada compra, para que uma alteração de preço não reescreva o passado.

### F07. Cancelamento de evento e estornos
- Como organizador, quero cancelar um evento publicado de forma irreversível, para que ele saia da vitrine e da API.
- Como sistema, quero transformar confirmados em estornados e pendentes em cancelados em até 10 segundos, sem permitir edição ou republicação.
- Como sistema, quero manter `availableSeats` igual a zero e a receita igual a zero no evento cancelado.

## 6. Funcionalidades

### F01. Plataforma-base, autenticação e semente

**Provides:**
- Sessão autenticada com papel (`participante` ou `organizador`) e identidade do usuário (usada por F02, F03, F06, F07).
- Contas da semente: organizador A, organizador B e participante; criação idempotente de participantes (usada por F03).

**Capabilities:**
- Python 3.13, biblioteca padrão, SQLite em arquivo único, servidor HTTP com `ThreadingHTTPServer`.
- Senhas com `pbkdf2_hmac` e salt por usuário; cookie de sessão assinado com HMAC; segredo configurável por ambiente.
- Comandos `scripts/up.sh`, `scripts/down.sh`, `scripts/gates.sh` e seed executada na inicialização do servidor.
- Semente cria exatamente dois organizadores e um participante e pode rodar quantas vezes for necessário.

**Experience:**
- `POST /login` com e-mail e senha direciona participante para a vitrine e organizador para `/org/events`; credenciais inválidas retornam mensagem genérica.
- `GET/POST /register` cria participante com nome, e-mail e senha; e-mail duplicado é recusado.
- `POST /logout` invalida o cookie.

**Error Handling:**
- Banco indisponível na subida: o comando de subida falha com erro explícito, sem iniciar portas parciais.
- Semente repetida: `INSERT ... WHERE NOT EXISTS` por e-mail; nenhum erro e nenhuma duplicata.
- Cookie inválido ou expirado: tratado como visitante, sem vazamento de dados.

### F02. Gestão de eventos do organizador

**Consumes:**
- F01: sessão autenticada com papel e identidade do organizador.

**Provides:**
- Evento com identificador, nome, início, local, lotação, preço em centavos, estado (`rascunho`/`publicado`), marcador de cancelamento e dono (usado por F03, F05, F06, F07).

**Capabilities:**
- Nome presente, início no futuro no momento de criar e de editar (R01), local presente, lotação inteira ≥ 1, preço em centavos > 0.
- Todo evento nasce como rascunho; só publicado e não cancelado entra na vitrine e na listagem da API (R02).
- Lotação nunca menor que vagas ocupadas (`pending` + `confirmed`); preço alterado vale apenas para compras posteriores (R03).
- Página própria `/org/events/{id}` para editar, publicar, cancelar, check-in e painel (R04).
- Um organizador acessa somente eventos cujo `owner_id` é o seu, inclusive na URL direta (R13).

**Experience:**
- `/org/events` lista só os eventos do organizador e traz formulário de criação e links para a página de gerenciamento.
- Na página de gerenciamento, formulário de edição, botão de publicação para rascunhos e formulários de cancelamento e check-in.
- Falha de validação volta ao formulário com mensagem específica, sem gravar nada.

**Error Handling:**
- Data passada: rejeitada com mensagem "A data de início deve estar no futuro".
- Lotação reduzida abaixo das ocupadas: rejeitada com mensagem que informa a ocupação atual.
- Evento de outro organizador ou inexistente: página responde `404` sem nome, números ou códigos.
- Evento cancelado: edição e publicação recusadas.

### F03. Compra na vitrine e ocupação de vagas

**Consumes:**
- F01: sessão do participante e identidade do comprador.
- F02: eventos publicados e não cancelados, com preço vigente e lotação.

**Provides:**
- Ingresso com identificador, código único de 8 caracteres, evento, comprador, preço vigente no momento da compra, estado inicial `pending` e vaga ocupada (usado por F04, F05, F06, F07).

**Capabilities:**
- Cada compra gera um ingresso; a resposta é imediata e não espera o gateway (R06).
- Vagas ocupadas = `pending` + `confirmed`; disponíveis = lotação − ocupadas, e zero em evento cancelado (R05).
- Sem vaga: vitrine mostra "Ingressos esgotados" e a API usa `409 sold_out` (R07).
- Lotação sob 30 compras simultâneas: travamento global plus transação `BEGIN IMMEDIATE` no SQLite garante no máximo `lotação` ingressos ocupados.
- Código único por ingresso, exibido em "Meus ingressos" com evento e estado (R09).
- Cartão com 16 dígitos; fora disso a compra é rejeitada antes de criar o ingresso.

**Experience:**
- Vitrine com eventos publicados, preço em reais, vagas disponíveis e botão de compra para participantes logados.
- Após a compra, "Meus ingressos" mostra o ingresso `pendente` com seu código; recarregar atualiza o estado.
- Evento sem vaga exibe "Ingressos esgotados" no lugar do botão de compra.

**Error Handling:**
- Participante não logado ao comprar: redirecionado para login.
- Evento sem vaga entre a leitura da vitrine e o envio: compra recusada com "Ingressos esgotados".
- Cartão inválido: nenhum ingresso criado e nenhuma vaga ocupada.
- Concorrência: a transação serializa a checagem de vagas e a inserção do ingresso; perdedores recebem recusa sem criar registro.

### F04. Gateway simulado e liquidação assíncrona

**Consumes:**
- F03: ingresso `pending`, identificador e número do cartão da compra.

**Provides:**
- Estado final do ingresso (`confirmed` com vaga ocupada, ou `declined` com vaga liberada) e a garantia de que respostas tardias não mudam ingressos cancelados/estornados (usado por F05, F06, F07).

**Capabilities:**
- Final `0001`: aprovado em 2–5 s; `0002`: recusado em 2–5 s; `0003`: aprovado em 30–40 s; `0004`: recusado em 30–40 s; qualquer outro final: recusado em 2–5 s.
- Atraso configurável por variável de ambiente para testes locais; o modo padrão segue a tabela acima.
- A liquidação só muda ingressos ainda `pending` de eventos não cancelados (R08, R11).

**Experience:**
- O participante recarrega "Meus ingressos" e vê o estado atualizado; o painel do organizador reflete o novo estado.
- Nenhuma tela de pagamento externa é apresentada no modo simulado.

**Error Handling:**
- Processo reiniciado com ingressos pendentes: worker de recuperação reliquid pendentes presos na inicialização.
- Resposta de gateway para ingresso já cancelado/estornado: descartada sem efeito.
- Falha interna no worker: transação revertida, ingresso permanece `pending` para nova tentativa.

### F05. API de parceiros

**Consumes:**
- F02: eventos publicados e não cancelados com `priceCents` e lotação.
- F03: criação de compra, emissão de código e leitura de ingresso.
- F04: estado atualizado do ingresso para consulta.

**Capabilities:**
- `GET /api/partner/events` → `200` com lista de eventos à venda (`id`, `name`, `startsAt`, `priceCents`, `availableSeats`) (R02, R05).
- `POST /api/partner/events/{eventId}/purchases` → `202` com `ticketId`, `code`, `status: pending` (R06).
- `GET /api/partner/tickets/{ticketId}` → `200` com `ticketId`, `code`, `eventId`, `status`, `checkedIn` (R09).
- Toda rota exige `X-Api-Key`; sem chave ou com chave inválida, `401 {"error":"unauthorized"}`.
- Ordem dos erros de compra: corpo inválido → `422 invalid_request`; evento inexistente/rascunho/cancelado → `404 event_not_available`; sem vaga → `409 sold_out`.
- Ingresso inexistente em consulta → `404 ticket_not_found`.
- Compras pela API valem para lotação, painel, check-in e cancelamento exatamente como as da vitrine.

**Experience:**
- Requisições `curl` com `Content-Type: application/json` e cabeçalho de chave; respostas JSON compactas, sem HTML.
- IDs em formato `evt_xxxxx` e `tkt_xxxxx`; códigos em maiúsculas.

**Error Handling:**
- E-mail mal formado, campo faltando ou cartão com menos/more que 16 dígitos: `422`, nenhum ingresso criado.
- Chave inválida em qualquer rota: `401`, sem vazamento de dados do evento.
- Evento cancelado entre listagem e compra: `404 event_not_available`.

### F06. Check-in e painel do organizador

**Consumes:**
- F02: evento do organizador com preço atual e lotação.
- F03: ingressos do evento, com código e preço pago no momento da compra.
- F04: estado `confirmed` que habilita check-in.

**Capabilities:**
- Check-in na página `/org/events/{id}`, com a primeira regra verdadeira da lista do R10: código inexistente/de outro evento → "Ingresso inválido para este evento"; evento cancelado → "Evento cancelado"; não confirmado → "Ingresso não confirmado"; já utilizado → "Ingresso já utilizado"; senão → "Entrada liberada" e marca `checkedIn`.
- Em evento cancelado, a mensagem "Evento cancelado" pode aparecer no lugar do campo de check-in.
- Painel: confirmados (inclui check-ins), pendentes, check-ins (confirmados com `checkedIn`), vagas disponíveis (R05), receita (soma do preço pago dos ingressos ainda confirmados) e estornados (R12).
- Contagens incluem compras da vitrine e da API.

**Experience:**
- Mensagem exibida logo abaixo do campo de check-in após cada tentativa.
- Painel atualizado ao recarregar a página de gerenciamento.

**Error Handling:**
- Código de outro evento: nunca revela o evento de origem; mensagem genérica do R10.
- Acesso direto à página de outro organizador: `404` sem dados do evento.

### F07. Cancelamento de evento e estornos

**Consumes:**
- F02: evento publicado do organizador.
- F03: ingressos pendentes e confirmados do evento.
- F04: garantia de que respostas de gateway posteriores não alteram os estados resultantes.

**Capabilities:**
- Cancelamento permitido somente para evento publicado e não cancelado; irreversível, sem edição e sem republicação (R11).
- Em até 10 segundos (implementado de forma síncrona na mesma transação): confirmados → `refunded`, pendentes → `cancelled`.
- Evento cancelado sai da vitrine e da listagem da API, recusa compras com `404 event_not_available` e passa a ter `availableSeats` igual a zero.
- Receita do evento cancelado é zero; estornados aparecem no painel (R12).

**Experience:**
- Botão de cancelar com confirmação; após cancelar, a página mostra o novo estado e o painel com zero receita.
- Formulário de edição e botão de publicação desaparecem.

**Error Handling:**
- Tentativa de cancelar rascunho ou evento já cancelado: recusada sem alterar nada.
- Resposta de gateway que chega depois do cancelamento: descartada; o ingresso permanece `cancelled` ou `refunded`.

## 7. Fora de escopo

- Implantação e qualquer ambiente além do local.
- Gateway de pagamento real, e-mail e notificações.
- Aplicativo mobile e qualquer critério de qualidade visual.
- Cadastro de organizador pelo produto (organizadores vêm apenas da semente).
- Mais de um ingresso por compra, mapa de assentos, cancelamento ou transferência de ingresso pelo participante.
- Atualização em tempo real: recarregar a página basta.
- Fuso horário fixo: qualquer fuso é aceito, desde que os dados de teste tenham pelo menos um dia de folga.

### Fóruns de escopo

Decisões tomadas para manter o MVP fechado e evitar retrabalho entre recursos:

- **Fórum de concorrência (R07):** a lotação é protegida por um travamento de processo mais uma transação `BEGIN IMMEDIATE`; nenhuma leitura de vagas fora da transação autoriza uma venda. Alternativa descartada: `UPDATE ... WHERE occupied < capacity` sem travamento, porque não cobre a inserção atômica do ingresso.
- **Fórum de gateway (R08/R11):** o gateway não escreve diretamente o ingresso; ele chama uma função que revalida o estado atual antes de mudar. A resposta tardia é, portanto, condicional.
- **Fórum de receita (R03/R12):** o preço é copiado para o ingresso na compra; a tabela de eventos pode mudar de preço sem afetar o histórico. Estornados não entram na receita.
- **Fórum de paralelismo:** os recursos da última onda (F05, F06, F07) recebem módulos de rotas próprios e um registro automático por descoberta de arquivos, para minimizar conflitos de mesclagem; cada um é entregue em sua branch e integrado por PR.
- **Fórum de avaliação:** o mesmo agente que implementa nunca escreve o relatório de avaliação; relatórios são produzidos por sessões novas, imutáveis após o commit que os cria.

## 8. Grafo de dependências

| # | Recurso | Prioridade | Dependências |
|---|---------|-----------|--------------|
| F01 | Plataforma-base, autenticação e semente | 1 | Nenhuma |
| F02 | Gestão de eventos do organizador | 1 | F01 |
| F03 | Compra na vitrine e ocupação de vagas | 1 | F01, F02 |
| F04 | Gateway simulado e liquidação assíncrona | 1 | F03 |
| F05 | API de parceiros | 1 | F02, F03, F04 |
| F06 | Check-in e painel do organizador | 1 | F02, F03, F04 |
| F07 | Cancelamento de evento e estornos | 1 | F02, F03, F04 |

### Recursos de fundação

Estes recursos configuram infraestrutura compartilhada. Em um projeto do zero eles não podem ser implementados em paralelo, pois tocam os mesmos arquivos de base:

- **F01 Plataforma-base, autenticação e semente** — cria o layout do projeto, o banco SQLite, o despachante HTTP, o mecanismo de sessão e os scripts de ambiente.

### Ondas de execução

Recursos da mesma onda podem ser implementados em paralelo. Uma onda começa somente após a conclusão de todas as anteriores.

**Nota:** recursos de fundação (ver acima) não podem rodar em paralelo em um projeto do zero — eles compartilham os arquivos de base e devem ser implementados sequencialmente.

- **Onda 1**: F01
- **Onda 2**: F02
- **Onda 3**: F03
- **Onda 4**: F04
- **Onda 5**: F05, F06, F07 (entregue em paralelo, uma branch por recurso)

### Legenda de prioridade

- **1** = Essencial — o produto não funciona sem isso
- **2** = Importante — agregação significativa de valor
- **3** = Desejável — melhoria incremental

```mermaid
graph TD
  F01[Plataforma-base] --> F02[Eventos]
  F01 --> F03[Compra]
  F02 --> F03
  F03 --> F04[Gateway]
  F02 --> F05[API parceiros]
  F03 --> F05
  F04 --> F05
  F02 --> F06[Check-in e painel]
  F03 --> F06
  F04 --> F06
  F02 --> F07[Cancelamento]
  F03 --> F07
  F04 --> F07
```

## 9. Critérios de aceitação

### F01. Plataforma-base, autenticação e semente

- [ ] AC-F01-01: Em clone limpo, um único comando de subida deixa `$WEB` acessível com a semente incluída, sem passos adicionais.
- [ ] AC-F01-02: A semente cria organizador A, organizador B e participante, e rodar de novo não gera erro nem duplicatas.
- [ ] AC-F01-03: Um comando derruba tudo o que a subida iniciou: nenhuma porta responde e nenhum contêiner do projeto continua em `docker ps`.
- [ ] AC-F01-04: Um comando de portões roda testes automatizados na `main` e passa.
- [ ] AC-F01-05: Participante consegue se cadastrar, entrar e sair; credenciais inválidas não autenticam.

### F02. Gestão de eventos do organizador

- [ ] AC-F02-01 (R01): Evento é criado com nome, data futura, local, lotação ≥ 1 e preço > 0; data de ontem é rejeitada na criação e na edição.
- [ ] AC-F02-02 (R02): Evento nasce como rascunho e só aparece na vitrine e na listagem da API depois de publicado.
- [ ] AC-F02-03 (R03): Reduzir lotação abaixo das vagas ocupadas é rejeitado; aumentar é aceito; alterar preço não altera compras anteriores.
- [ ] AC-F02-04 (R04): Cada evento tem página de gerenciamento com endereço próprio para editar, publicar, cancelar, fazer check-in e ver o painel.
- [ ] AC-F02-05 (R13): Organizador não vê nem opera eventos de outro organizador, nem acessando a URL direta.

### F03. Compra na vitrine e ocupação de vagas

- [ ] AC-F03-01 (R06): Compra na vitrine nasce `pending`, responde sem esperar o gateway e aparece em "Meus ingressos" com evento, estado e código.
- [ ] AC-F03-02 (R05): Ingresso pendente ocupa vaga; recusa do gateway libera a vaga; evento cancelado tem zero vagas disponíveis.
- [ ] AC-F03-03 (R07): Sem vaga, a vitrine exibe "Ingressos esgotados" e a API responde `409 sold_out`.
- [ ] AC-F03-04 (R07): Em duas rodadas de 30 compras simultâneas em eventos de lotação 5, há exatamente 5 respostas `202` e 25 `409`, sem ultrapassar a lotação.
- [ ] AC-F03-05 (R09): Cada ingresso tem código único e "Meus ingressos" mostra evento, status e código.

### F04. Gateway simulado e liquidação assíncrona

- [ ] AC-F04-01 (R08): Cartão final `0001` aprova em 2–5 s e o ingresso fica `confirmed`; final `0002` recusa em 2–5 s e libera a vaga.
- [ ] AC-F04-02 (R08): Finais `0003` e `0004` respondem em 30–40 s; qualquer outro final é recusado em 2–5 s.
- [ ] AC-F04-03 (R11): Resposta que chega depois do cancelamento não muda o status do ingresso.

### F05. API de parceiros

- [ ] AC-F05-01 (R02, R05): `GET /api/partner/events` lista só eventos publicados e não cancelados, com `availableSeats` correto e `priceCents`.
- [ ] AC-F05-02 (R06): `POST /api/partner/events/{id}/purchases` responde `202` com `ticketId`, `code` e `status: pending`.
- [ ] AC-F05-03 (R09): `GET /api/partner/tickets/{id}` responde `ticketId`, `code`, `eventId`, `status` e `checkedIn`; inexistente responde `404 ticket_not_found`.
- [ ] AC-F05-04: Sem `X-Api-Key` ou com chave inválida, as três rotas respondem `401 {"error":"unauthorized"}`.
- [ ] AC-F05-05: Corpo inválido responde `422 invalid_request`; evento indisponível responde `404 event_not_available`; sem vaga responde `409 sold_out`, nessa ordem de precedência.
- [ ] AC-F05-06: Compras pela API contam na lotação, no painel, no check-in e no cancelamento exatamente como as da vitrine.

### F06. Check-in e painel do organizador

- [ ] AC-F06-01 (R10): As cinco situações de check-in exibem, nessa ordem de precedência, "Ingresso inválido para este evento", "Evento cancelado", "Ingresso não confirmado", "Ingresso já utilizado" e "Entrada liberada".
- [ ] AC-F06-02 (R12): O painel mostra confirmados, pendentes, check-ins, vagas disponíveis, receita e estornados, incluindo vendas da vitrine e da API.
- [ ] AC-F06-03 (R03, R12): A receita usa o preço vigente no momento de cada compra, não o preço atual do evento.
- [ ] AC-F06-04 (R13): Participante, visitante e organizador de outro evento não acessam a página de gerenciamento.

### F07. Cancelamento de evento e estornos

- [ ] AC-F07-01 (R11): Cancelar evento publicado é irreversível: sai da vitrine e da API, não vende mais, não pode ser editado nem republicado.
- [ ] AC-F07-02 (R11): Em até 10 s, confirmados viram `refunded` e pendentes viram `cancelled`, e continuam assim após a resposta do gateway.
- [ ] AC-F07-03 (R05, R12): Evento cancelado mostra vagas disponíveis zero, receita zero e estornados no painel.

### Integração entre recursos

- [ ] AC-X-F01-F02: A sessão fornecida por F01 chega a F02 e só o organizador autenticado consegue criar e editar seus eventos.
- [ ] AC-X-F01-F03: A conta criada em F01 é reconhecida por F03 como compradora, e seus ingressos aparecem em "Meus ingressos".
- [ ] AC-X-F02-F03: Evento publicado por F02 aparece na vitrine de F03 com preço e lotação corretos; rascunho não aparece e não aceita compra.
- [ ] AC-X-F03-F04: O ingresso `pending` criado por F03 é liquidado por F04, passando a `confirmed` com a vaga preservada ou a `declined` com a vaga liberada.
- [ ] AC-X-F02-F05: Evento publicado em F02 aparece em `GET /api/partner/events` com `priceCents` e `availableSeats` iguais aos da vitrine.
- [ ] AC-X-F03-F05: A compra feita pela API em F05 cria em F03 um ingresso pendente com código único, que conta na lotação.
- [ ] AC-X-F04-F05: A consulta de ingresso pela API em F05 devolve o estado atualizado por F04 e o campo `checkedIn`.
- [ ] AC-X-F02-F06: A página de gerenciamento de F06 exibe os dados do evento de F02 e aplica as regras de acesso do próprio organizador.
- [ ] AC-X-F03-F06: Códigos de ingressos da vitrine e da API criados em F03 são aceitos no check-in de F06 com a mensagem correta.
- [ ] AC-X-F04-F06: Somente ingressos confirmados por F04 recebem "Entrada liberada" no check-in de F06; pendentes e recusados recebem "Ingresso não confirmado".
- [ ] AC-X-F02-F07: O cancelamento de F07 remove o evento de F02 da vitrine e da API e bloqueia sua edição e republicação.
- [ ] AC-X-F03-F07: Os ingressos de F03 passam a `refunded`/`cancelled` quando F07 cancela o evento, e a vaga deixa de estar disponível.
- [ ] AC-X-F04-F07: Resposta tardia de F04 não altera os ingressos `refunded`/`cancelled` produzidos por F07.
