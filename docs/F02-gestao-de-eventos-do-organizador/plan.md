# Plano de implementação — F02

## Pré-requisitos

- F01 implementado: `store`, `auth`, `ui`, servidor com descoberta de rotas e semente com dois organizadores.

## Fase 1 — Modelo e regras do evento

1. Criar a tabela `events` no `init_db()` e as funções de leitura em `app/events.py`.
2. Implementar criação e edição com validação de data futura, lotação mínima e preço positivo.
3. Implementar `occupied_seats` e a rejeição de redução abaixo das ocupadas.

## Fase 2 — Publicação e isolamento

1. Implementar publicação de rascunho e leitura de eventos públicos.
2. Garantir que todas as operações de organizador validem `owner_id`, inclusive na URL direta.
3. Garantir que evento cancelado não seja editável nem republicável.

## Fase 3 — Interface do organizador

1. Criar `/org/events` com lista, formulário de criação e links para gerenciamento.
2. Criar `/org/events/{id}` com dados, formulário de edição, publicação e aviso de cancelado.
3. Registrar o carregamento de fragmentos opcionais de `app/fragments/`.

## Fase 4 — Testes e verificação

1. Escrever `tests/test_f02.py` com os casos de validação e isolamento.
2. Rodar os portões e exercir as rotas com um organizador da semente.
