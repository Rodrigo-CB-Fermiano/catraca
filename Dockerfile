FROM python:3.13-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    CATRACA_DB=/app/data/catraca.db \
    CATRACA_PORT=8080

COPY app /app/app
COPY scripts /app/scripts
COPY tests /app/tests

EXPOSE 8080

CMD ["python", "-m", "app.server"]
