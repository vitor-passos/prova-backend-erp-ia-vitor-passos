# Questão 6 — Produtos e estoque

API FastAPI com CRUD de produtos, validação Pydantic, PostgreSQL, JWT, cache Redis, fila arq e Docker Compose.

## Por que SQLAlchemy

SQLAlchemy 2.0 assíncrono com asyncpg e Alembic. O FastAPI já roda em event loop; o driver assíncrono não bloqueia a thread a cada query. O SQLAlchemy cobre o modelo, a sessão e as migrações no mesmo lugar. SQLModel encurtaria os arquivos, mas esconde o mapeamento que a migração precisa acompanhar.

## Por que arq

O alerta de estoque baixo é I/O: reler o produto e gravar uma linha. O arq usa o mesmo Redis e corrotinas da API. Celery acrescenta broker e mais processos; RQ é síncrono e pediria outra conexão de banco.

## Cache

`GET /api/v1/produtos/{id}` grava a resposta em `produto:{id}` com TTL de 60 segundos. `PATCH` e `DELETE` apagam essa chave antes de responder. A listagem não entra no cache: filtro e paginação mudam a cada combinação de query, e invalidar todas as páginas a cada escrita é mais frágil do que ler o banco. O TTL cobre o caso em que o processo cai depois de gravar no Postgres e antes do `DEL`. A resposta traz `X-Cache: HIT` ou `MISS`.

## Subir

Na pasta `question6`:

```bash
cp .env.example .env
docker compose up --build
```

O entrypoint da API espera o Postgres, aplica `alembic upgrade head` e cria o admin se ele ainda não existe (`ADMIN_EMAIL` e `ADMIN_PASSWORD` no `.env`). Não commite o `.env`.

A API fica em http://127.0.0.1:8000 e a documentação em http://127.0.0.1:8000/docs.

Serviços: `api`, `worker`, `postgres`, `redis`, cada um com healthcheck.

## Migração e seed

A migração já roda no start da API. Para aplicar de novo à mão:

```bash
docker compose run --rm api alembic upgrade head
```

Produtos de exemplo (só insere se a tabela estiver vazia):

```bash
docker compose exec api python -m app.db.seed_demo
```

O admin é recriado pelo entrypoint apenas quando o e-mail ainda não existe. Para forçar de novo o seed do admin sem subir outro processo:

```bash
docker compose exec api python -m app.db.seed
```

## Uso

Login:

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/auth/login \
  -H 'content-type: application/json' \
  -d '{"email":"admin@erp.local","senha":"admin123"}'
```

Use o `access_token` no header `Authorization: Bearer ...`.

Criar, listar e filtrar:

```bash
curl -s http://127.0.0.1:8000/api/v1/produtos \
  -H "authorization: Bearer $TOKEN"

curl -s "http://127.0.0.1:8000/api/v1/produtos?nome=can&preco_min=1&preco_max=20&estoque_baixo=true&page=1&page_size=10" \
  -H "authorization: Bearer $TOKEN"
```

`estoque_baixo=true` devolve produtos com quantidade menor ou igual a `ESTOQUE_BAIXO_LIMITE` (padrão 5).

Leitura com cache (a segunda chamada deve responder `X-Cache: HIT`):

```bash
curl -si http://127.0.0.1:8000/api/v1/produtos/$ID -H "authorization: Bearer $TOKEN"
```

Atualizar a quantidade para baixo do limite enfileira o alerta. O worker relê o produto e grava em `alertas_estoque`:

```bash
curl -s -X PATCH http://127.0.0.1:8000/api/v1/produtos/$ID \
  -H "authorization: Bearer $TOKEN" \
  -H 'content-type: application/json' \
  -d '{"quantidade_em_estoque":2}'

curl -s http://127.0.0.1:8000/api/v1/alertas -H "authorization: Bearer $TOKEN"
```

Validação rejeita preço negativo, nome vazio e nome só com dígitos. Preço zero é aceito.

## Testes

Na pasta `question6`, sem precisar do Docker. Os testes usam SQLite e um Redis em memória.

```bash
python -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest tests -q
```

Cobrem validação, login, CRUD, filtros, paginação, cache (`X-Cache`), a fila de estoque baixo, o worker do alerta e o `/health`.
