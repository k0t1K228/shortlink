# shortlink

![CI](https://github.com/k0t1K228/shortlink/actions/workflows/ci.yml/badge.svg)

Учебный проект по DevOps: сервис коротких ссылок на FastAPI с базой PostgreSQL. В отличие от [ci-demo](https://github.com/k0t1K228/ci-demo), здесь есть состояние: база данных и миграции схемы.

## API

| Эндпоинт | Назначение |
|---|---|
| `POST /api/links` | создать ссылку, тело `{"url": "https://..."}` |
| `GET /{code}` | редирект (307) на исходный адрес, увеличивает счётчик |
| `GET /api/links/{code}` | статистика ссылки |
| `GET /api/version` | версия образа |
| `GET /health` | проверка живости (без обращения к базе) |
| `GET /ready` | проверка готовности (с запросом к базе) |
| `GET /metrics` | метрики для Prometheus |

## Локальная разработка

Нужны Python 3.14 и Docker.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt

docker compose up -d --wait          # PostgreSQL на localhost:5433
alembic upgrade head                 # применить миграции
uvicorn app.main:app --reload --port 8100
```

Проверки (те же, что в CI):

```bash
ruff check .
pytest              # использует отдельную базу shortlink_test
alembic check       # модели и миграции не расходятся
```

`alembic check` проверяет базу из `DATABASE_URL`, по умолчанию это база разработки.

## Переменные окружения

| Переменная | По умолчанию |
|---|---|
| `DATABASE_URL` | `postgresql+psycopg://shortlink:shortlink@localhost:5433/shortlink` |
| `BASE_URL` | `http://localhost:8100` |
| `APP_VERSION` | `dev` (задаётся при сборке образа) |

## Изменение схемы базы

```bash
# после правки app/models.py
alembic revision --autogenerate -m "описание"
alembic upgrade head
```

Сгенерированный файл в `migrations/versions/` нужно прочитать перед коммитом.

## CI

- На pull request: `ruff`, `pytest` на настоящем PostgreSQL, `alembic check`.
- При пуше в `main` дополнительно: сборка образа, скан Trivy (HIGH/CRITICAL с готовым исправлением), публикация в `ghcr.io/k0t1k228/shortlink` с тегами `latest` и хэшем коммита.
- При теге `vX.Y.Z`: то же, с тегом `X.Y.Z`.
- Опубликованный образ получает SBOM и подпись Cosign (keyless).
- При теге `vX.Y.Z` бот записывает `tag@digest` в `k8s-demo`, и Argo CD обновляет приложение.
## Развёртывание в Kubernetes

Чарт и настройки Argo CD лежат в [k8s-demo](https://github.com/k0t1K228/k8s-demo) (`charts/shortlink`, `releases/shortlink.yaml`, `argocd/shortlink.yaml`).

- PostgreSQL разворачивает оператор CloudNativePG, пароль берётся из созданного им секрета `shortlink-db-app`.
- Миграции выполняет Job перед обновлением приложения (порядок задан sync-wave).
- Две реплики, обновление без простоя (`maxUnavailable: 0`).

```bash
curl -X POST http://shortlink.localhost:8080/api/links \
  -H 'Content-Type: application/json' \
  -d '{"url":"https://archlinux.org"}'
```
