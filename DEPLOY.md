# Деплой «Физическая безопасность»

Инструкция для публикации на VPS или сервере с Docker.

## Архитектура

```
Браузер → nginx (frontend:80) → /api/* → FastAPI (api:8080) → PostgreSQL (db)
                ↓
           React SPA (статика)
```

В production наружу открыт только порт **frontend** (по умолчанию 80). База данных и API доступны только внутри Docker-сети.

## Требования

- Docker Engine 24+ и Docker Compose v2
- Минимум 1 GB RAM, 10 GB диск
- Домен (опционально, для HTTPS)
- SMTP для регистрации с подтверждением email (Yandex, Gmail и т.д.)

## Быстрый деплой

### 1. Подготовка сервера

```bash
git clone <url-репозитория> physsec
cd physsec
```

### 2. Переменные окружения

```bash
cp .env.production.example .env
nano .env   # или любой редактор
```

**Обязательно замените:**

| Переменная | Описание |
|------------|----------|
| `POSTGRES_PASSWORD` | Надёжный пароль БД |
| `JWT_SECRET` | Случайная строка ≥ 32 символов |
| `ADMIN_USERNAME` / `ADMIN_PASSWORD` | Первый администратор |
| `SMTP_*` | Настройки почты для регистрации |

Рекомендуется:

```bash
# Пример генерации секретов
openssl rand -hex 32   # для JWT_SECRET
openssl rand -base64 24   # для POSTGRES_PASSWORD
```

Убедитесь, что `SEED_DEMO_DATA=false` — иначе создадутся демо-аккаунты `admin123` / `operator123` / `viewer123`.

### 3. Запуск

```bash
docker compose -f docker-compose.prod.yml --env-file .env up -d --build
```

Проверка:

```bash
docker compose -f docker-compose.prod.yml ps
curl http://localhost/health          # ok
curl http://localhost/api/health      # {"status":"ok","database":"ok",...}
```

Откройте в браузере: `http://<IP-сервера>` или `http://your-domain.example`.

Войдите с учётными данными из `ADMIN_USERNAME` / `ADMIN_PASSWORD`.

### 4. Создание сотрудников

1. Войти как admin
2. **Сотрудники** → создать приглашение (код `EMP-...`)
3. Новый пользователь регистрируется на `/register` с этим кодом

## HTTPS (Let's Encrypt)

Production-compose отдаёт HTTP на порту 80. Для HTTPS используйте reverse proxy на хосте.

### Вариант A: Caddy (проще всего)

Установите [Caddy](https://caddyserver.com/) на сервер и создайте `Caddyfile`:

```
your-domain.example {
    reverse_proxy localhost:80
}
```

Caddy автоматически получит сертификат Let's Encrypt.

### Вариант B: nginx + certbot на хосте

```nginx
server {
    listen 443 ssl http2;
    server_name your-domain.example;

    ssl_certificate     /etc/letsencrypt/live/your-domain.example/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/your-domain.example/privkey.pem;

    location / {
        proxy_pass http://127.0.0.1:80;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

В `.env` укажите:

```
CORS_ORIGINS=https://your-domain.example
HTTP_PORT=8080
```

Тогда Docker слушает 8080, а внешний nginx — 443.

## Обновление версии

```bash
git pull
docker compose -f docker-compose.prod.yml --env-file .env up -d --build
```

Миграции схемы выполняются автоматически при старте API.

## Резервное копирование БД

```bash
docker compose -f docker-compose.prod.yml exec db \
  pg_dump -U physsec physsec > backup_$(date +%Y%m%d).sql
```

Восстановление:

```bash
cat backup_20260525.sql | docker compose -f docker-compose.prod.yml exec -T db \
  psql -U physsec physsec
```

## Мониторинг

| Проверка | URL / команда |
|----------|----------------|
| Frontend | `GET /health` → `ok` |
| API + БД | `GET /api/health` → `"database":"ok"` |
| Логи | `docker compose -f docker-compose.prod.yml logs -f api` |
| Статус | `docker compose -f docker-compose.prod.yml ps` |

## Переменные окружения (полный список)

См. [`.env.production.example`](.env.production.example).

## Локальная разработка vs production

| | Dev (`docker compose up`) | Prod (`docker-compose.prod.yml`) |
|--|---------------------------|----------------------------------|
| Порты | 3000, 8080, 5434 | только 80 (или `HTTP_PORT`) |
| Демо-данные | да (`SEED_DEMO_DATA=true`) | нет |
| Swagger `/docs` | доступен | отключён |
| API workers | 1 | 2 (по умолчанию) |
| Health checks | только БД | API + frontend + БД |

## Устранение неполадок

**Регистрация возвращает 503** — проверьте SMTP в `.env` и логи API:  
`docker compose -f docker-compose.prod.yml logs api | grep -i smtp`

**Не могу войти после деплоя** — убедитесь, что заданы `ADMIN_USERNAME` и `ADMIN_PASSWORD`, а БД была пустой при первом запуске. Или сбросьте volume:

```bash
docker compose -f docker-compose.prod.yml down -v   # удалит все данные!
docker compose -f docker-compose.prod.yml --env-file .env up -d --build
```

**502 / API недоступен** — дождитесь healthcheck API (`start_period: 30s`) или смотрите логи:

```bash
docker compose -f docker-compose.prod.yml logs api
```

## CI

GitHub Actions (`.github/workflows/ci.yml`) запускает pytest и `npm run build` при push. Для автодеплоя добавьте job с SSH или registry push по необходимости.
