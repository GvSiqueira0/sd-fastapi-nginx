# Imagem da API FastAPI (usada pelo docker-compose.yml)
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATABASE_PATH=/data/registros.db

WORKDIR /code

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && mkdir -p /data /code/logs

COPY app ./app

EXPOSE 8000

# 0.0.0.0 dentro do container: só a rede interna do Docker (Nginx e Prometheus) enxerga a porta
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips=*"]
