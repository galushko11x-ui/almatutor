FROM python:3.12-slim

WORKDIR /app

# Только стандартная библиотека — зависимостей нет.
COPY app/ /app/app/
COPY public/ /app/public/

# Каталог для SQLite (можно перекрыть томом)
RUN mkdir -p /app/data

ENV HOST=0.0.0.0 \
    PORT=8000 \
    DATA_DIR=/app/data \
    PYTHONUNBUFFERED=1

EXPOSE 8000

CMD ["python", "app/server.py"]
