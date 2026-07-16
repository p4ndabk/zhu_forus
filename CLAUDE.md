# zhu_forus

Projeto base/esqueleto em Python usando FastAPI (HTTP) e SQLAlchemy 2.0 (ORM),
organizado por **domínio/feature** e não por camada técnica — sem interfaces
(`Protocol`), sem abstração de repositório. A lógica de negócio vive num
`service.py` por domínio que fala direto com a `AsyncSession` (o SQLAlchemy é
acoplado de propósito, não escondido atrás de um repositório — ver Convenções).

> **Status: greenfield.** Nada aqui está implementado ainda — este arquivo é a
> especificação contra a qual o código deve ser escrito, não a descrição de um
> código existente. Conforme os módulos forem nascendo, troque os marcadores
> "(ainda não implementado)" abaixo.

## Stack

- Python 3.13
- [uv](https://docs.astral.sh/uv/) — gerenciador de dependências e virtualenv
  (o lockfile `uv.lock` é commitado; sem `requirements.txt`, sem `venv` na mão)
- FastAPI — framework HTTP
- Pydantic v2 — schemas de request/response
- pydantic-settings — config tipada, carregada do ambiente/`.env`
- SQLAlchemy 2.0 (async, extensão `asyncio`) — ORM
- Alembic — migrations
- SQLite via `aiosqlite` no dev local; PostgreSQL via `asyncpg` no resto
- Ruff — linter *e* formatter (substitui black/isort/flake8)
- mypy — checagem de tipos, modo strict
- pytest + pytest-asyncio + httpx `ASGITransport` — testes

## Arquitetura

Pacote por domínio, não por camada. O layout segue a convenção da comunidade
(`fastapi-best-practices`): código da aplicação sob `src/`, preocupações
transversais (config, banco, exceções compartilhadas) como módulos soltos na
raiz de `src/`, e cada domínio como um pacote autocontido com seus próprios
models, schemas, service, router e dependências:

```
src/
  main.py              entrypoint: cria o app FastAPI, monta os routers, lifespan
  config.py            Settings(BaseSettings) — todas as env vars, uma instância
  database.py          engine async, sessionmaker, Base, dependência get_session
  exceptions.py        tipo AppError + handler (envelope de erro compartilhado)
  health/
    router.py          GET /api/health — dá ping no banco (check de infra, sem model/service)
  user/                (exemplo de domínio real, ainda não implementado)
    models.py          User(Base) — model ORM do SQLAlchemy
    schemas.py         UserCreate / UserRead / UserUpdate — models Pydantic v2
    service.py         regras de negócio + chamadas à AsyncSession
    router.py          APIRouter — só HTTP: valida entrada, status codes
    dependencies.py    Depends() reaproveitáveis deste domínio
    exceptions.py      erros específicos do domínio (herdam de AppError)
    constants.py       enums/constantes do domínio
tests/
  conftest.py          fixtures compartilhadas (sessão em memória, client httpx)
  user/
    test_service.py
alembic/
  versions/            scripts de migration
as migrations são dirigidas pelo alembic.ini na raiz do repo
```

Convenções:
- Cada domínio vive no seu próprio pacote em `src/<dominio>/`, com models,
  schemas, service e router juntos — não espalhados por pastas compartilhadas
  `models/`, `routers/`, `schemas/`.
- `health` é a exceção: é um check de infra, não um domínio de negócio, então
  não tem `models.py`/`service.py` — o router usa a sessão direto.
- Nem todo domínio precisa de todos os arquivos. Crie `dependencies.py`,
  `exceptions.py` ou `constants.py` só quando o domínio realmente tiver algo
  para colocar dentro.
- `router.py` é só HTTP: o FastAPI valida o corpo da requisição contra o schema
  Pydantic, o router chama o service e traduz o resultado em status code +
  response model. Não guarda lógica de negócio e não faz query própria.
- `service.py` guarda a lógica de negócio e chama a `AsyncSession` direto. O
  SQLAlchemy é acoplado aqui de propósito — sem classe de repositório. Não é
  por desconhecer o padrão; é escolha deliberada para um projeto base. Só
  introduza uma abstração nessa fronteira se bater uma necessidade concreta
  (trocar de ORM, ou testar o service unitariamente contra um banco mockado) —
  não adicione por especulação.
- Funções de service são `async def` simples recebendo `session: AsyncSession`
  como primeiro argumento — não métodos de uma classe de service, e nunca uma
  sessão global no módulo. Não existe container de DI; o `Depends(get_session)`
  do FastAPI é a única fiação.
- **Tudo que toca o banco é `async def`.** Uma chamada bloqueante dentro de um
  `async def` trava o event loop para todas as outras requisições. Se precisar
  chamar código bloqueante (um SDK síncrono, trabalho de CPU), ou declare a
  rota como `def` puro (o FastAPI roda em threadpool), ou empurre por
  `anyio.to_thread.run_sync` — nunca chame direto de dentro de um `async def`.
- Os routers são montados sob o prefixo `/api` no `main.py`
  (`app.include_router(user.router, prefix="/api")`), não no app pelado. Cada
  `router.py` define suas próprias `tags=[...]` para a documentação OpenAPI.
- Type hints são obrigatórios em toda assinatura de função — o mypy roda strict
  e o FastAPI deriva validação e schema OpenAPI a partir delas.
- Schemas Pydantic (`schemas.py`) e models ORM (`models.py`) são tipos
  separados e continuam separados — nunca retorne um objeto ORM direto de uma
  rota; declare `response_model=UserRead` para que o objeto ORM seja
  serializado através do schema. É isso que impede um `hashed_password` de
  vazar numa resposta.
- Novos recursos seguem o mesmo padrão: crie `src/<dominio>/` com `models.py`,
  `schemas.py`, `service.py`, `router.py`, adicione
  `tests/<dominio>/test_service.py`, gere a migration do Alembic e ligue o
  `include_router` no `src/main.py`.
- Mantenha simples — não introduza protocols, containers de DI ou camadas
  extras a menos que o projeto realmente cresça a ponto de precisar.

## Tratamento de erros

`src/exceptions.py` é a forma compartilhada e transversal de transformar um
erro em resposta HTTP — mesma exceção de infra do `health`: sem model/service,
só a classe base `AppError` e o handler registrado no app.

- Toda resposta de erro em JSON compartilha um envelope:
  `{"error": {"code": "...", "message": "..."}}`. Declare como model Pydantic
  para que apareça no schema OpenAPI via `responses={...}` nas rotas, em vez de
  um formato inline improvisado.
- `AppError(status_code, code, message)` é a base; as subclasses vivem no
  domínio dono delas (`src/user/exceptions.py`: `EmailTaken(AppError)`,
  `InvalidCredentials(AppError)`). Um único
  `@app.exception_handler(AppError)` no `main.py` renderiza qualquer uma delas
  no envelope.
- `service.py` levanta a subclasse de `AppError` do domínio. Não levanta
  `HTTPException` do FastAPI e não monta respostas — o status code é definido
  uma vez só, na definição da subclasse.
- **Nunca exponha ao cliente a mensagem de uma exceção crua/inesperada.** Um
  `@app.exception_handler(Exception)` pega-tudo loga o erro real no servidor e
  devolve um `"internal server error"` genérico — isso é deliberado (evita
  vazar detalhe de driver/SQL/interno). Não fure isso escrevendo
  `HTTPException(500, detail=str(e))` na mão dentro de uma rota. Repare que o
  FastAPI só chega nesse handler em produção; sob `TestClient` o `raise` ainda
  propaga, que é o que se quer nos testes.
- Violação de constraint unique (ex.: e-mail duplicado) tem que ser capturada
  no `service.py` (`sqlalchemy.exc.IntegrityError`) e relevantada como a
  subclasse 409 do domínio — não deixada cair num 500 genérico.

## Documentação da API (OpenAPI)

O FastAPI gera o schema OpenAPI a partir dos type hints e das declarações de
`response_model` — não existe passo de anotação separado e não há nada para
regerar ou commitar. O preço disso é disciplina na assinatura da rota:

- Toda rota declara `response_model` e `status_code` explícitos.
- Toda rota que pode falhar declara `responses={404: {"model": ErrorBody}}`
  para os casos de erro que produz, referenciando o model do envelope
  compartilhado.
- Dê docstring a cada rota — o FastAPI usa como descrição do endpoint.
- A documentação é servida em `/docs` (Swagger UI) e `/redoc`; ambas devem ser
  desabilitadas em produção pela factory do app quando
  `settings.env == "production"`.

## Testes

Sem meta de 100% de cobertura — perseguir esse número força testes em código
trivial (fiação do `main.py`, encanamento do `router.py`) que não pegam bug de
verdade.

- **Todo domínio tem que nascer com um `tests/<dominio>/test_service.py`.** Um
  `src/<dominio>/` novo não está pronto enquanto a camada de service não tiver
  testes — isso não é opcional, entra na mesma mudança que adiciona o domínio.
- Teste o `service.py` de cada domínio: lógica de negócio + chamadas
  SQLAlchemy, contra SQLite em memória (`sqlite+aiosqlite:///:memory:`), para os
  testes rodarem rápido e sem mocks. O `tests/conftest.py` é dono da fixture de
  sessão (cria o schema, entrega uma `AsyncSession`, faz rollback ao fim de
  cada teste).
- `router.py` não precisa de teste unitário dedicado; cubra a fiação HTTP só
  com um teste de integração leve via
  `httpx.AsyncClient(transport=ASGITransport(app=app))` quando ela não for
  trivial (status code customizado, dependência de auth, etc.). Sobrescreva o
  `get_session` com `app.dependency_overrides` apontando para a sessão de teste
  — não suba banco de verdade para isso.
- Marque os testes async com `@pytest.mark.asyncio` (ou configure
  `asyncio_mode = "auto"` no pytest e dispense o marker).
- Use cobertura como sinal para achar lógica de negócio sem teste, não como
  meta a bater.

## Spec-first para domínios novos

[BASE_SPEC.md](./BASE_SPEC.md) é o template de spec para qualquer
domínio/tarefa nova. Antes de implementar um `src/<domínio>/` novo, copie o
`BASE_SPEC.md` para `src/<domínio>/SPEC.md` e preencha (objetivo, escopo,
modelo de dados, schemas, regras de negócio, endpoints, casos de erro,
critérios de aceite, não-objetivos explícitos). Os critérios de aceite da spec
espelham as convenções deste arquivo (models/schemas/service/router +
`tests/<domínio>/test_service.py`), então escrever a spec já força o mesmo
formato do resto do código.

## Comandos

```
uv sync                         # instala as deps no .venv a partir do uv.lock
uv run fastapi dev src/main.py  # servidor de dev, hot reload, lê o .env
uv run ruff check --fix .       # lint
uv run ruff format .            # formatação
uv run mypy src                 # checagem de tipos
uv run pytest                   # testes
uv add <pkg>                    # adiciona dependência (atualiza pyproject + uv.lock)
```

Nunca faça `pip install` na mão dentro do venv — isso dessincroniza o `uv.lock`
do que está de fato instalado. Sempre `uv add` / `uv sync`.

## Config

`src/config.py` tem uma única classe `Settings(BaseSettings)` — toda env var
que o app lê é declarada ali como campo tipado, e nada mais no código chama
`os.getenv`. Copie `.env.example` para `.env` e ajuste:

- `PORT` — porta HTTP (padrão `8000`)
- `ENV` — `development` (padrão) ou `production`; controla as rotas `/docs`
- `DATABASE_URL` — URL async completa do SQLAlchemy. SQLite no dev local
  (`sqlite+aiosqlite:///data/zhu_forus.db`), PostgreSQL no resto
  (`postgresql+asyncpg://user:pass@localhost:5432/zhu_forus`). O driver faz
  parte da URL — é por isso que não existe uma var `DB_DRIVER` separada.
- `CORS_ALLOWED_ORIGINS` — allowlist separada por vírgula, ligada via
  `CORSMiddleware` no `main.py`. `Authorization` precisa estar em
  `allow_headers` se a API for para JWT bearer token.

`.env` e `data/` estão no gitignore — nunca commite o arquivo do banco nem
segredo real. O `.env.example` carrega as chaves com valores de placeholder.

## Migrations

Alembic, não `Base.metadata.create_all()` — o `create_all` não tem histórico
nem rollback, então uma mudança ruim de schema em produção fica sem volta. Ele
só é aceitável dentro da fixture de teste, contra um banco em memória
descartável.

- **Criando uma migration**: `uv run alembic revision --autogenerate -m
  "descricao"` e então **leia o arquivo gerado antes de commitar** — o
  autogenerate não enxerga rename de tabela/coluna (ele emite um drop + create,
  que destrói dado em silêncio) e não detecta a maioria das mudanças de
  constraint ou de tipo. Corrija na mão e só então `uv run alembic upgrade
  head`.
- O autogenerate só vê os models que já foram importados quando o
  `alembic/env.py` roda. O `models.py` de um domínio novo precisa ser importado
  lá, senão a tabela dele nunca vai aparecer numa migration.
- **Fazendo rollback**: `uv run alembic downgrade -1` desfaz a migration mais
  recente. Escreva um `downgrade()` de verdade — deixar como `pass` é o que
  torna o rollback impossível no pior momento possível.
- Nunca edite uma migration que já rodou em qualquer lugar fora do dev local —
  crie uma nova no lugar.
