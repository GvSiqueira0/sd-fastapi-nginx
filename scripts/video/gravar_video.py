"""Grava o vídeo de demonstração da A3 (até 5 min) de forma automática.

Pré-requisito: a stack no ar (docker compose up -d --build) e o Playwright instalado.
Use o scripts/video/gravar_video.sh, que faz tudo na ordem certa.

O vídeo mostra: integrantes, serviços no ar, CRUD pelo front-end (passando pelo Nginx),
Swagger com respostas 404 e 422, rate limiting (429), API fora do ar (503) e o
dashboard do Grafana. Resultado: docs/video_demonstracao_A3.mp4
"""

import html
import shutil
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parents[2]
SAIDA = RAIZ / "docs" / "video_demonstracao_A3.mp4"
TMP = RAIZ / "scripts" / "video" / "_gravacao"
FRONT = "http://localhost:8080"
GRAFANA = "http://localhost:3000/d/api-registros-obs/?orgId=1&from=now-5m&to=now&refresh=5s&kiosk"
LARGURA, ALTURA = 1280, 720

INTEGRANTES = [
    "Daniel Fernandes", "Gabriel Siqueira", "Gustavo Ferreira", "Gustavo Teixeira",
    "João Vitor Fonseca Matos", "Mateus Aguiar", "Pedro Rufino", "Vinicius Marques",
]


def rodar(cmd: str) -> str:
    """Executa um comando no terminal e devolve a saída (para mostrar no vídeo)."""
    res = subprocess.run(cmd, shell=True, cwd=RAIZ, capture_output=True, text=True)
    return (res.stdout + res.stderr).strip()


def slide(page, titulo: str, linhas: list[str] | None = None, terminal: str | None = None, segundos: float = 6):
    corpo = "".join(f"<li>{html.escape(l)}</li>" for l in (linhas or []))
    term = f"<pre>{html.escape(terminal)}</pre>" if terminal else ""
    page.set_content(f"""
    <html><body style="margin:0;background:#0f172a;color:#e2e8f0;font-family:system-ui,Segoe UI,Roboto,sans-serif;
      display:flex;flex-direction:column;justify-content:center;height:100vh;padding:0 80px;box-sizing:border-box">
      <div style="font-size:15px;letter-spacing:.12em;color:#60a5fa;text-transform:uppercase">A3 · Sistemas Distribuídos e Mobile · UniBH</div>
      <h1 style="font-size:42px;margin:14px 0 22px">{html.escape(titulo)}</h1>
      <ul style="font-size:22px;line-height:1.6;margin:0;padding-left:26px">{corpo}</ul>
      <style>pre{{background:#020617;border:1px solid #334155;border-radius:8px;padding:18px;font-size:17px;
        color:#a7f3d0;white-space:pre-wrap;max-height:420px;overflow:hidden;margin-top:8px}}</style>
      {term}
    </body></html>""")
    time.sleep(segundos)


def legenda(page, texto: str):
    """Faixa de legenda fixa no rodapé da tela (o vídeo não tem narração)."""
    page.evaluate(
        """(t) => {
            let el = document.getElementById('__legenda');
            if (!el) {
                el = document.createElement('div');
                el.id = '__legenda';
                el.style.cssText = 'position:fixed;left:0;right:0;bottom:0;z-index:99999;padding:14px 24px;' +
                  'background:rgba(15,23,42,.92);color:#fff;font:600 20px system-ui,Segoe UI,Roboto,sans-serif;' +
                  'text-align:center;border-top:3px solid #3b82f6';
                document.body.appendChild(el);
            }
            el.textContent = t;
        }""",
        texto,
    )


def pausa(segundos: float):
    time.sleep(segundos)


def cena_front(page):
    page.goto(f"{FRONT}/app/")
    page.wait_for_selector("#lista")
    legenda(page, "Front-end em http://localhost:8080/app/ — todas as chamadas passam pelo Nginx até a API")
    pausa(5)

    registros = [
        ("Estudar para a A3", "Revisar Nginx, Prometheus e Grafana"),
        ("Gravar o vídeo da entrega", "Demonstrar o front-end consumindo a API"),
        ("Registro para excluir", "Vai ser removido com DELETE"),
    ]
    for titulo, descricao in registros:
        legenda(page, f"POST /registros — cadastrando \"{titulo}\" (resposta esperada: 201 Created)")
        page.locator("#titulo").press_sequentially(titulo, delay=45)
        page.locator("#descricao").press_sequentially(descricao, delay=25)
        pausa(0.6)
        page.click("#btn-salvar")
        pausa(2.2)

    legenda(page, "GET /registros — a lista é recarregada da API e os dados ficam salvos no SQLite")
    page.click("#btn-atualizar")
    pausa(3)

    primeiro = page.locator("[data-editar]").first
    legenda(page, "GET /registros/{id} e PUT /registros/{id} — editando um registro (resposta: 200 OK)")
    primeiro.click()
    pausa(1.5)
    page.fill("#titulo", "")
    page.locator("#titulo").press_sequentially("Estudar para a A3 (revisado)", delay=45)
    pausa(0.8)
    page.click("#btn-salvar")
    pausa(3)

    legenda(page, "DELETE /registros/{id} — excluindo um registro (resposta: 204 No Content)")
    page.once("dialog", lambda d: d.accept())
    page.locator("[data-remover]").last.click()
    pausa(3.5)

    legenda(page, "O painel de baixo mostra cada chamada feita à API com o código de status HTTP")
    page.locator("#log").scroll_into_view_if_needed()
    pausa(5)


def executar_swagger(page, bloco, preencher):
    bloco.locator(".opblock-summary").first.click()
    pausa(1.2)
    bloco.locator("button.try-out__btn").click()
    pausa(0.8)
    preencher()
    pausa(0.8)
    bloco.locator("button.execute").click()
    bloco.locator(".live-responses-table").wait_for(timeout=10000)
    bloco.locator(".live-responses-table").scroll_into_view_if_needed()
    pausa(5)


def cena_swagger(page):
    page.goto(f"{FRONT}/docs")
    page.wait_for_selector(".opblock")
    legenda(page, "Documentação da API no Swagger (OpenAPI) — http://localhost:8080/docs")
    pausa(5)
    page.mouse.wheel(0, 500)
    pausa(3)

    legenda(page, "Swagger: GET /registros/{registro_id} com um id que não existe → 404 Not Found")
    bloco_get = page.locator(".opblock-get", has_text="/registros/{registro_id}").first
    bloco_get.scroll_into_view_if_needed()
    executar_swagger(page, bloco_get, lambda: bloco_get.locator("input[placeholder='registro_id']").fill("9999"))
    bloco_get.locator(".opblock-summary").first.click()

    legenda(page, "Swagger: POST /registros com título vazio → 422 (dados inválidos, validação do Pydantic)")
    bloco_post = page.locator(".opblock-post", has_text="/registros").first
    bloco_post.scroll_into_view_if_needed()
    executar_swagger(
        page, bloco_post,
        lambda: bloco_post.locator("textarea.body-param__text").fill('{\n  "titulo": "",\n  "descricao": "sem título"\n}'),
    )


def cena_rate_limit(page):
    saida = rodar(f"{sys.executable} scripts/teste_rate_limit.py")
    slide(page, "Rate limiting no Nginx",
          ["60 requisições simultâneas em http://localhost:8080/health",
           "O Nginx aceita 10 req/s (+20 de pico) e recusa o excesso com 429, sem chegar ao Python"],
          terminal="$ python scripts/teste_rate_limit.py\n" + saida, segundos=10)
    return saida


def cena_api_fora(page):
    rodar("docker compose stop api")
    page.goto(f"{FRONT}/registros")
    legenda(page, "API parada (docker compose stop api): o Nginx responde 503 em JSON em vez de uma página de erro")
    pausa(7)
    rodar("docker compose start api")
    for _ in range(30):
        if "ok" in rodar("curl -s http://localhost:8080/health"):
            break
        time.sleep(1)
    page.goto(f"{FRONT}/registros")
    legenda(page, "API de volta (docker compose start api): GET /registros responde 200 com os dados salvos")
    pausa(5)


def cena_grafana(page):
    page.goto(GRAFANA)
    page.wait_for_timeout(6000)
    legenda(page, "Grafana: vazão, taxa de erros (4xx e 5xx) e latência coletadas pelo Prometheus durante o teste de carga")
    pausa(16)


def main():
    if TMP.exists():
        shutil.rmtree(TMP)
    TMP.mkdir(parents=True)

    carga = None

    with sync_playwright() as p:
        navegador = p.chromium.launch()
        contexto = navegador.new_context(
            viewport={"width": LARGURA, "height": ALTURA},
            record_video_dir=str(TMP), record_video_size={"width": LARGURA, "height": ALTURA},
            locale="pt-BR",
        )
        page = contexto.new_page()

        slide(page, "API de Registros: FastAPI + Nginx + Observabilidade",
              ["Integrantes: " + ", ".join(INTEGRANTES[:4]) + ",",
               ", ".join(INTEGRANTES[4:]) + ".",
               "API REST em camadas, banco SQLite, Swagger, proxy reverso Nginx,",
               "métricas no Prometheus, painel no Grafana e front-end web."], segundos=9)

        slide(page, "Serviços no ar com Docker Compose",
              ["api (FastAPI + Uvicorn) · nginx (porta 8080) · prometheus (9090) · grafana (3000)"],
              terminal="$ docker compose ps\n" + rodar("docker compose ps --format 'table {{.Service}}\t{{.Status}}\t{{.Ports}}'"),
              segundos=8)

        cena_front(page)
        # Teste de carga em segundo plano (depois do front-end, para nao poluir a lista)
        carga = subprocess.Popen(
            [sys.executable, "scripts/teste_carga.py", "120", "5"], cwd=RAIZ,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        cena_swagger(page)
        saida_rate = cena_rate_limit(page)
        cena_api_fora(page)
        cena_grafana(page)

        slide(page, "Resumo",
              ["GET, POST, PUT e DELETE com os códigos 200, 201, 204, 404 e 422",
               "Dados persistidos no SQLite e documentação no Swagger",
               "Nginx: proxy reverso, rate limiting (429) e erro padronizado (503)",
               "Prometheus + Grafana: vazão, erros e latência",
               "Repositório: github.com/fonseca1811/sd-fastapi-nginx"], segundos=8)

        video = page.video
        contexto.close()
        navegador.close()
        webm = video.path()

    carga.terminate()

    SAIDA.parent.mkdir(exist_ok=True)
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(webm), "-c:v", "libx264", "-preset", "veryfast",
         "-crf", "28", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(SAIDA)],
        check=True,
    )
    shutil.rmtree(TMP)
    duracao = rodar(f"ffprobe -v error -show_entries format=duration -of csv=p=0 {SAIDA}")
    print(f"\nVídeo salvo em {SAIDA.relative_to(RAIZ)} ({float(duracao):.0f} s)")
    print("\nResultado do teste de rate limit:\n" + saida_rate)


if __name__ == "__main__":
    main()
