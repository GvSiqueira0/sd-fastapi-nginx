"""Teste de carga simples para alimentar o dashboard do Grafana (só biblioteca padrão).

Durante N segundos, vários "usuários" fazem uma mistura de requisições:
  - sucesso (200/201): listar, buscar, criar registros
  - erro do cliente (4xx): registro inexistente (404) e corpo inválido (422)
  - erro do servidor (5xx): /diagnostico/erro
  - requisições lentas: /diagnostico/lento

Uso:
  python scripts/teste_carga.py                       # 60 s, 10 usuários, direto na API (porta 8000)
  python scripts/teste_carga.py 120 20                # 120 s, 20 usuários
  python scripts/teste_carga.py 60 10 http://localhost:8080   # passando pelo Nginx (o rate limit vai gerar 429)
"""

import json
import random
import sys
import threading
import time
import urllib.error
import urllib.request
from collections import Counter

DURACAO = int(sys.argv[1]) if len(sys.argv) > 1 else 60
USUARIOS = int(sys.argv[2]) if len(sys.argv) > 2 else 10
BASE = (sys.argv[3] if len(sys.argv) > 3 else "http://localhost:8000").rstrip("/")

# (peso, método, caminho, corpo)
CENARIOS = [
    (40, "GET", "/registros", None),
    (15, "GET", "/registros/1", None),
    (15, "POST", "/registros", {"titulo": "Carga", "descricao": "Gerado pelo teste de carga"}),
    (10, "GET", "/health", None),
    (8, "GET", "/registros/999999", None),  # 404
    (5, "POST", "/registros", {"titulo": ""}),  # 422
    (4, "GET", "/diagnostico/lento?ms=300", None),
    (3, "GET", "/diagnostico/erro", None),  # 500
]
PESOS = [c[0] for c in CENARIOS]

status_total = Counter()
latencias: list[float] = []
trava = threading.Lock()


def requisitar(metodo: str, caminho: str, corpo: dict | None):
    dados = json.dumps(corpo).encode() if corpo is not None else None
    req = urllib.request.Request(BASE + caminho, data=dados, method=metodo)
    if dados:
        req.add_header("Content-Type", "application/json")
    inicio = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            codigo = resp.status
    except urllib.error.HTTPError as erro:
        codigo = erro.code
    except urllib.error.URLError:
        codigo = "sem conexão"
    return codigo, time.perf_counter() - inicio


def usuario(fim: float):
    while time.time() < fim:
        _, metodo, caminho, corpo = random.choices(CENARIOS, weights=PESOS)[0]
        codigo, duracao = requisitar(metodo, caminho, corpo)
        with trava:
            status_total[codigo] += 1
            latencias.append(duracao)
        time.sleep(random.uniform(0.02, 0.15))


if __name__ == "__main__":
    print(f"Teste de carga: {USUARIOS} usuários por {DURACAO}s em {BASE}")
    fim = time.time() + DURACAO
    threads = [threading.Thread(target=usuario, args=(fim,)) for _ in range(USUARIOS)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    total = sum(status_total.values())
    print(f"\nTotal de requisições: {total}  (~{total / DURACAO:.1f} req/s)")
    for codigo, qtd in sorted(status_total.items(), key=lambda item: str(item[0])):
        print(f"  HTTP {codigo}: {qtd} ({100 * qtd / total:.1f}%)")
    if latencias:
        latencias.sort()
        media = sum(latencias) / len(latencias)
        p95 = latencias[int(len(latencias) * 0.95) - 1]
        print(f"Latência média: {media * 1000:.1f} ms | p95: {p95 * 1000:.1f} ms")
    print("\nCompare com o dashboard do Grafana: http://localhost:3000")
