# ЛР4 – Физическая безопасность

Full-stack приложение: **PostgreSQL** + **FastAPI (REST, JWT)** + **React SPA**.

Пропускной режим: выдача постоянных/временных пропусков, фиксация входа/выхода на КПП, блокировка пропусков, автоматическое оповещение охраны (создание инцидента) при нарушении.

## Стек

| Слой | Технологии |
|------|------------|
| БД | PostgreSQL 16 |
| API | FastAPI, SQLAlchemy, JWT (python-jose), bcrypt |
| Frontend | React 19, React Router, Axios |
| Деплой | Docker Compose, nginx |
| CI | GitHub Actions (pytest + npm build) |

## Быстрый старт (Docker, разработка)

```bash
git clone <url-репозитория>
cd physsec-lr4
cp backend/.env.example backend/.env   # при необходимости настройте SMTP
docker compose up --build
```

- Frontend: http://localhost:3000  
- API docs: http://localhost:8080/docs  
- API health: http://localhost:8080/api/health  

## Деплой на сервер (production)

```bash
cp .env.production.example .env
# отредактируйте .env — пароли, JWT, SMTP, admin
docker compose -f docker-compose.prod.yml --env-file .env up -d --build
```

Подробная инструкция: **[DEPLOY.md](DEPLOY.md)** (HTTPS, бэкапы, обновление, troubleshooting).

После деплоя с `SEED_DEMO_DATA=false` используйте `ADMIN_USERNAME` / `ADMIN_PASSWORD` из `.env`, а не демо-аккаунты ниже.

## Учётные записи (после seed, только dev)

| Логин | Пароль | Роль |
|-------|--------|------|
| admin | admin123 | admin – полный доступ |
| operator | operator123 | operator – создание/редактирование |
| viewer | viewer123 | viewer – только просмотр |

Регистрация на `/register` создаёт пользователя с ролью **viewer**.

## Локальная разработка

### Backend

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Вариант A — Docker (порт 5434): docker compose up db -d
#   DATABASE_URL=postgresql://physsec:physsec@localhost:5434/physsec
# Вариант B — локальный Homebrew Postgres (порт 5432, см. .env.example):
#   brew services start postgresql@16
#   createuser -s physsec 2>/dev/null; createdb -O physsec physsec 2>/dev/null
uvicorn app.main:app --reload --port 8080
```

### Frontend

```bash
cd frontend
npm install
npm start
```

Прокси CRA (`package.json` → `proxy`) перенаправляет `/api` на `http://localhost:8080`.

## API (основное)

- `POST /api/auth/register` – регистрация  
- `POST /api/auth/login` – JWT  
- `GET /api/auth/me` – профиль  
- `GET/POST/PUT/DELETE /api/security-objects` – объекты охраны  
- `GET /api/security-objects/stats` – статистика  
- `GET/POST/PUT/DELETE /api/incidents` – инциденты  
- `GET/POST /api/passes`, `POST /api/passes/{id}/block` – пропуска  
- `POST /api/access-events/register` – регистрация прохода на КПП  
- `GET /api/access-events` – журнал входов/выходов  
- `DELETE /api/access-events/{id}` – удаление записи журнала (admin + пароль администратора в теле запроса)  

Пагинация: `?page=1&limit=12`. Фильтры: `status`, `type`, `search`.

### Сценарии пропускного режима (демо)

| Действие | Где в UI |
|----------|----------|
| Выдача пропуска | Пропуска → Выдать пропуск (можно выбрать несколько КПП) |
| Проход на КПП | КПП → ввести номер → Вход/Выход |
| Заблокированный пропуск | КПП → `P-999999` → отказ + инцидент |
| Неизвестный пропуск | КПП → `X-000000` → отказ + инцидент |
| Журнал проходов | Журнал |

## Тесты

```bash
cd backend
DATABASE_URL=postgresql://physsec:physsec@localhost:5432/physsec_test pytest -q
```

## Структура проекта

```
physsec-lr4/
  backend/                 # FastAPI API
    app/                   # код приложения
    tests/                 # pytest
    Dockerfile
    requirements.txt
    .env.example           # шаблон переменных (скопировать в .env)
  frontend/                # React SPA
    src/
    public/
    Dockerfile
    nginx.conf
    vercel.json            # маршрутизация SPA на Vercel
  database/
    db.json                # начальные данные объектов
  .github/workflows/       # CI
  docker-compose.yml       # локальная разработка
  docker-compose.prod.yml  # production
  .env.production.example
  DEPLOY.md
  scripts/deploy.sh
  README.md
```

Перед первым запуском: `cp backend/.env.example backend/.env` и при необходимости настройте SMTP.
