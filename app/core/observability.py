"""Observabilidade da API: métricas no formato Prometheus e logs com Loguru.

- Métricas: um middleware mede TODA requisição (quantidade, status e tempo de resposta)
  e o endpoint GET /metrics expõe os valores para o Prometheus coletar (scrape).
- Logs: o Loguru registra uma linha por requisição (método, rota, status, duração)
  e também recebe os logs do Uvicorn, deixando tudo no mesmo formato.
"""

import logging
import os
import sys
import time

from fastapi import FastAPI, Request, Response
from loguru import logger
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

# ---------------------------------------------------------------------------
# Métricas (nomes seguem a convenção do Prometheus: <nome>_<unidade>_<tipo>)
# ---------------------------------------------------------------------------
REQUISICOES = Counter(
    "http_requests_total",
    "Total de requisições HTTP atendidas pela API",
    ["method", "path", "status"],
)
LATENCIA = Histogram(
    "http_request_duration_seconds",
    "Tempo de resposta das requisições HTTP, em segundos",
    ["method", "path"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0),
)
EM_ANDAMENTO = Gauge(
    "http_requests_in_progress",
    "Requisições sendo processadas neste momento",
    ["method"],
)
EXCECOES = Counter(
    "http_exceptions_total",
    "Exceções não tratadas que viraram erro 500",
    ["path", "exception"],
)

# Rotas que não entram nas métricas (o próprio scrape do Prometheus não é tráfego de usuário)
ROTAS_IGNORADAS = {"/metrics"}


# ---------------------------------------------------------------------------
# Logs
# ---------------------------------------------------------------------------
class InterceptHandler(logging.Handler):
    """Redireciona os logs do módulo `logging` (usado pelo Uvicorn) para o Loguru."""

    def emit(self, record: logging.LogRecord) -> None:
        try:
            level = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno
        logger.opt(depth=6, exception=record.exc_info).log(level, record.getMessage())


def configurar_logs() -> None:
    """Configura o Loguru: saída no terminal (texto ou JSON) e arquivo com rotação."""
    nivel = os.getenv("LOG_LEVEL", "INFO")
    em_json = os.getenv("LOG_JSON", "false").lower() == "true"

    logger.remove()
    logger.configure(extra={"instancia": os.getenv("INSTANCIA", f"pid-{os.getpid()}")})
    logger.add(
        sys.stdout,
        level=nivel,
        serialize=em_json,  # LOG_JSON=true -> uma linha JSON por log (bom para Loki/ELK)
        format=(
            "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | <level>{level: <8}</level> | "
            "{extra[instancia]} | <level>{message}</level>"
        ),
    )
    logger.add(
        os.getenv("LOG_FILE", "logs/api.log"),
        level=nivel,
        rotation="5 MB",  # cria um arquivo novo a cada 5 MB
        retention=5,  # mantém só os 5 últimos
        enqueue=True,
    )

    # Uvicorn passa a logar pelo Loguru (o access log dele fica desligado: o middleware já loga)
    logging.basicConfig(handlers=[InterceptHandler()], level=0, force=True)
    for nome in ("uvicorn", "uvicorn.error"):
        logging.getLogger(nome).handlers = [InterceptHandler()]
        logging.getLogger(nome).propagate = False
    logging.getLogger("uvicorn.access").disabled = True


# ---------------------------------------------------------------------------
# Middleware + endpoint /metrics
# ---------------------------------------------------------------------------
def _rota_da_requisicao(request: Request) -> str:
    """Devolve o *template* da rota (/registros/{registro_id}) em vez do caminho real
    (/registros/42). Assim o número de séries no Prometheus não explode.

    O roteador do FastAPI guarda a rota encontrada em scope["route"] durante o
    processamento, por isso esta função é chamada DEPOIS de call_next().
    """
    rota = request.scope.get("route")
    return getattr(rota, "path", None) or "nao_mapeada"


def instrumentar(app: FastAPI) -> None:
    """Liga métricas e logs na aplicação e cria o endpoint GET /metrics."""

    @app.middleware("http")
    async def metricas_e_logs(request: Request, call_next):
        if request.url.path in ROTAS_IGNORADAS:
            return await call_next(request)

        metodo = request.method
        inicio = time.perf_counter()
        EM_ANDAMENTO.labels(metodo).inc()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        except Exception as erro:
            EXCECOES.labels(_rota_da_requisicao(request), type(erro).__name__).inc()
            logger.exception("Erro não tratado em {} {}", metodo, request.url.path)
            raise
        finally:
            duracao = time.perf_counter() - inicio
            rota = _rota_da_requisicao(request)
            EM_ANDAMENTO.labels(metodo).dec()
            REQUISICOES.labels(metodo, rota, str(status)).inc()
            LATENCIA.labels(metodo, rota).observe(duracao)

            cliente = request.headers.get("x-real-ip") or (request.client.host if request.client else "-")
            nivel = "ERROR" if status >= 500 else "WARNING" if status >= 400 else "INFO"
            logger.bind(metodo=metodo, rota=rota, status=status, duracao_ms=round(duracao * 1000, 2)).log(
                nivel,
                "{} {} -> {} em {:.2f} ms (cliente {})",
                metodo,
                request.url.path,
                status,
                duracao * 1000,
                cliente,
            )

    @app.get("/metrics", include_in_schema=False)
    def metrics() -> Response:
        """Endpoint lido pelo Prometheus (formato texto de exposição)."""
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
