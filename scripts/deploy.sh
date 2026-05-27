#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ ! -f .env ]]; then
  echo "Файл .env не найден."
  echo "Скопируйте шаблон: cp .env.production.example .env"
  echo "Затем отредактируйте секреты и запустите снова."
  exit 1
fi

if grep -q 'CHANGE_ME' .env; then
  echo "В .env остались значения CHANGE_ME — замените их перед деплоем."
  exit 1
fi

docker compose -f docker-compose.prod.yml --env-file .env up -d --build

echo ""
echo "Деплой запущен. Проверка:"
sleep 5
curl -sf "http://localhost:${HTTP_PORT:-80}/health" && echo " — frontend OK" || echo " — frontend ещё не готов"
curl -sf "http://localhost:${HTTP_PORT:-80}/api/health" && echo " — API OK" || echo " — API ещё не готов"
