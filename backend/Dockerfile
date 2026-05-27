FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev gcc curl \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/app ./app
COPY backend/docker-entrypoint.sh /docker-entrypoint.sh
COPY database /database

RUN chmod +x /docker-entrypoint.sh

ENV PYTHONPATH=/app
EXPOSE 8080

HEALTHCHECK --interval=15s --timeout=5s --retries=3 --start-period=30s \
    CMD curl -f http://localhost:8080/api/health || exit 1

ENTRYPOINT ["/docker-entrypoint.sh"]
