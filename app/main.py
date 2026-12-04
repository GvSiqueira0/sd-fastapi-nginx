"""Ponto de entrada: cria a aplicação, registra middlewares e rotas."""

import os
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from loguru import logger

from app.api import api_router
from app.core.database import init_db
from app.core.observability import configurar_logs, instrumentar

# Nome da instância (útil para ver o balanceamento de carga do Nginx funcionando)
INSTANCIA = os.getenv("INSTANCIA", f"pid-{os.getpid()}")

configurar_logs()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()  # cria as tabelas na subida
    logger.info("API iniciada (instância {}) - métricas em /metrics", INSTANCIA)
    yield
    logger.info("API finalizada")


app = FastAPI(
    title="API de Registros – Sistemas Distribuídos",
    description="FastAPI + Uvicorn atrás de um proxy reverso Nginx, com observabilidade (Prometheus + Grafana).",
    version="0.3.0",
    lifespan=lifespan,
)


@app.middleware("http")
async def tempo_de_processamento(request: Request, call_next):
    """Mede o tempo de cada requisição e informa qual instância respondeu."""
    inicio = time.perf_counter()
    response = await call_next(request)
    response.headers["X-Process-Time"] = f"{time.perf_counter() - inicio:.4f}"
    response.headers["X-Instancia"] = INSTANCIA
    return response


# Métricas Prometheus + logs Loguru (middleware de medição e endpoint GET /metrics)
instrumentar(app)


@app.get("/", tags=["Status"])
def raiz():
    return {"mensagem": "API no ar", "docs": "/docs", "frontend": "/app/", "metricas": "/metrics"}


@app.get("/health", tags=["Status"])
def health():
    return {"status": "ok", "instancia": INSTANCIA}


@app.get("/info", tags=["Status"])
def info(request: Request):
    """Mostra como a requisição chegou: direto no Uvicorn ou passando pelo Nginx."""
    return {
        "instancia": INSTANCIA,
        "ip_cliente": request.client.host if request.client else None,
        "esquema": request.url.scheme,
        "x_real_ip": request.headers.get("x-real-ip"),
        "x_forwarded_for": request.headers.get("x-forwarded-for"),
        "x_forwarded_proto": request.headers.get("x-forwarded-proto"),
        "passou_pelo_nginx": request.headers.get("x-real-ip") is not None,
    }


app.include_router(api_router)

# Front-end (HTML + JavaScript) servido pela própria API em /app.
# Pelo Nginx: http://localhost:8080/app/  -> as chamadas do front passam pelo proxy reverso.
FRONTEND_DIR = Path(__file__).resolve().parent / "frontend"
app.mount("/app", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
