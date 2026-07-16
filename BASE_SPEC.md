# Spec: <nome do domínio/tarefa>

> Modelo de spec para uma nova feature/domínio. Copie este arquivo para
> `src/<domínio>/SPEC.md` e preencha antes de implementar. Se uma seção
> não se aplica, deixe explícito "N/A" em vez de apagar — isso evita spec
> incompleta por omissão.

## Objetivo

O que essa feature resolve e por quê. 1-2 frases. Sem detalhe técnico aqui.

## Escopo

O que **entra** nessa tarefa:
-

O que **fica de fora** (evita scope creep — se não está listado aqui, não
implementa sem voltar e atualizar a spec):
-

## Modelo de dados

Campos do `models.py` (model ORM do SQLAlchemy), tipos e constraints
(obrigatório, único, default, relacionamento). Só o que já existe hoje — não
adiciona campo especulando uso futuro.

| Campo | Tipo | Constraint | Observação |
|-------|------|------------|------------|
|       |      |            |            |

## Schemas

O que vai em `schemas.py`. Os models Pydantic de entrada e saída, e quais
campos do model ORM **não** aparecem em cada um (é aqui que se decide que
`hashed_password` não vaza numa resposta — ver Convenções no CLAUDE.md).

| Schema | Uso | Campos |
|--------|-----|--------|
| `<X>Create` | corpo do POST | |
| `<X>Read` | `response_model` | |
| `<X>Update` | corpo do PATCH | |

## Regras de negócio

O que vai em `service.py`. Validações, cálculos, condições que não são só
"salvar no banco". Se for puro CRUD sem regra nenhuma, escreva "N/A — CRUD
simples".

-

## Endpoints

O que vai em `router.py`. Um bloco por endpoint.

### `<MÉTODO> /api/<caminho>`

- **Request:** schema do corpo / query params / path params esperados
- **Response (sucesso):** `status_code` + `response_model`
- **Response (erro):** casos de erro esperados + status code. Erros seguem o
  envelope compartilhado de `src/exceptions.py`
  (`{"error":{"code","message"}}`), declarado na rota via `responses={...}`
  — ver seção "Tratamento de erros" do CLAUDE.md. O service levanta a
  subclasse de `AppError` do domínio; nunca devolver a mensagem de uma
  exceção crua pro cliente num 500.

## Casos de erro / edge cases

Situações que o service precisa tratar explicitamente (ex.: email duplicado
→ `IntegrityError` capturado e relevantado como a subclasse 409 do domínio,
registro não encontrado, usuário inativo).

-

## Critérios de aceite

- [ ] `models.py`, `schemas.py`, `service.py`, `router.py` criados seguindo o
      padrão de `src/<domínio>/` (ver CLAUDE.md). `dependencies.py`,
      `exceptions.py` e `constants.py` só se o domínio tiver o que colocar
      dentro
- [ ] `tests/<domínio>/test_service.py` cobrindo as regras de negócio e os
      edge cases acima (obrigatório — ver seção Testes do CLAUDE.md)
- [ ] Router registrado em `src/main.py` via `include_router(..., prefix="/api")`
- [ ] Toda rota com `response_model` e `status_code` explícitos, `responses={...}`
      para os casos de erro, e docstring (ver seção OpenAPI do CLAUDE.md)
- [ ] Se o domínio tem tabela nova: `models.py` importado no `alembic/env.py`
      e migration gerada com `uv run alembic revision --autogenerate`, com o
      arquivo gerado **lido e revisado** antes de commitar, e `downgrade()`
      escrito de verdade (ver seção Migrations do CLAUDE.md — nunca editar
      uma migration que já rodou, sempre somar uma nova)
- [ ] `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy src`
      e `uv run pytest` passando
- [ ] README/CLAUDE.md atualizados se a convenção mudou

## Fora de escopo / não fazer

Coisas que alguém pode ser tentado a adicionar mas que essa tarefa
explicitamente não cobre (ex.: "sem paginação nessa versão", "sem
autorização por papel/role ainda").

-
