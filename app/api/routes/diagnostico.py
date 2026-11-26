"""Rotas de apoio para testar a observabilidade (gerar erros 5xx e latência sob demanda)."""

import asyncio
from typing import Annotated

from fastapi import APIRouter, Query
from loguru import logger

router = APIRouter(prefix="/diagnostico", tags=["Diagnóstico (observabilidade)"])


@router.get("/erro")
def simular_erro():
    """Gera uma exceção não tratada -> HTTP 500. Serve para ver o painel de erros 5xx subir."""
    logger.warning("Erro simulado solicitado em /diagnostico/erro")
    raise RuntimeError("Erro simulado para testar a observabilidade")


@router.get("/lento")
async def simular_lentidao(ms: Annotated[int, Query(ge=0, le=3000)] = 500):
    """Espera `ms` milissegundos antes de responder. Serve para ver o painel de latência subir."""
    await asyncio.sleep(ms / 1000)
    return {"esperou_ms": ms}
