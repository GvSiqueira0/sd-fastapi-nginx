# API de Registros com FastAPI + Nginx (proxy reverso) + Observabilidade

Projeto da **A3 – Entrega final** da unidade curricular **Sistemas Distribuídos e Mobile** (UniBH, prof. Fabrício Valadares).

**Grupo:** FisioLight

**Integrantes do grupo:**

- Daniel Fernandes
- Gabriel Siqueira
- Gustavo Ferreira
- Gustavo Teixeira
- João Vitor Fonseca Matos
- Mateus Aguiar
- Pedro Rufino
- Vinicius Marques

O que foi feito nesta etapa:

1. **Código separado em pacotes por responsabilidade:** rotas, contratos de dados, acesso ao banco e infraestrutura.
2. **Nginx na frente da aplicação:** funciona como proxy reverso e faz o rate limiting, os cabeçalhos de segurança e as respostas de erro padronizadas. O Uvicorn fica isolado em `127.0.0.1:8000`.
3. **Observabilidade (atividade guiada):** métricas e logs na API (`prometheus-client` + `loguru`), endpoint `/metrics`, Prometheus coletando as métricas e Grafana com um dashboard de vazão, taxa de erros (4xx e 5xx) e latência média. Tudo sobe com `docker compose`. Veja a [seção 4](#4-observabilidade-prometheus--grafana).

---

## Sobre a API (A3)

### Propósito

A **API de Registros** é um serviço REST para cadastrar, consultar, alterar e remover registros (anotações com título e descrição). O objetivo do projeto é mostrar, em uma aplicação pequena e completa, os conceitos de sistemas distribuídos vistos na disciplina:

- comunicação cliente-servidor por HTTP, com os verbos **GET, POST, PUT e DELETE** e os códigos de status corretos;
- código organizado em **múltiplas camadas** (rotas, validação, acesso a dados e infraestrutura);
- **persistência** em banco de dados (SQLite);
- **proxy reverso** (Nginx) com rate limiting, cabeçalhos de segurança e balanceamento de carga;
- **observabilidade** com métricas (Prometheus), logs (Loguru) e dashboard (Grafana);
- um **front-end web** que consome a API.

### Tecnologias utilizadas

| Camada | Tecnologia |
|---|---|
| Linguagem | Python 3.12 |
| Framework da API | FastAPI + Uvicorn (ASGI) |
| Validação de dados | Pydantic |
| Banco de dados | SQLite (módulo `sqlite3` da biblioteca padrão) |
| Documentação | Swagger UI / OpenAPI (gerado pelo FastAPI) |
| Proxy reverso | Nginx 1.27 |
| Observabilidade | prometheus-client, Loguru, Prometheus 2.54, Grafana 11.2 |
| Front-end | HTML, CSS e JavaScript (Fetch API), sem framework |
| Implantação | Docker e Docker Compose |

### Como executar (resumo)

```bash
git clone https://github.com/fonseca1811/sd-fastapi-nginx.git
cd sd-fastapi-nginx
docker compose up -d --build
```

| O quê | Endereço |
|---|---|
| **Front-end** | <http://localhost:8080/app/> |
| **Swagger (documentação interativa)** | <http://localhost:8080/docs> |
| OpenAPI em JSON | <http://localhost:8080/openapi.json> |
| Prometheus | <http://localhost:9090> |
| Grafana (`admin` / `admin`) | <http://localhost:3000> |

Sem Docker, veja a [seção 2](#2-rodando-a-api) (a API sobe em `http://127.0.0.1:8000`, com o Swagger em `http://127.0.0.1:8000/docs` e o front-end em `http://127.0.0.1:8000/app/`).

### Front-end

O front-end fica em [`app/frontend/index.html`](app/frontend/index.html) e é servido pela própria API na rota `/app/`. Ele lista os registros (GET), cadastra (POST), edita (PUT) e exclui (DELETE), e mostra no rodapé cada chamada feita à API com o código de status devolvido. Como é aberto pelo Nginx (porta 8080), todas as chamadas do navegador passam pelo proxy reverso antes de chegar ao FastAPI.

### Forma de integração

Qualquer cliente HTTP (navegador, aplicativo mobile, outro serviço, Postman, `curl`) pode usar a API enviando e recebendo **JSON** pela porta pública do Nginx (`8080`). Exemplo em JavaScript:

```javascript
// Criar um registro
const resp = await fetch("http://localhost:8080/registros", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ titulo: "Estudar para a A3", descricao: "Revisar Nginx e Prometheus" }),
});
console.log(resp.status);        // 201
console.log(await resp.json());  // { id: 1, titulo: "...", descricao: "...", criado_em: "..." }
```

Formato de um registro:

```json
{
  "id": 1,
  "titulo": "Estudar para a A3",
  "descricao": "Revisar Nginx e Prometheus",
  "criado_em": "2026-12-04 16:26:19"
}
```

Regras de validação: `titulo` é obrigatório (1 a 120 caracteres) e `descricao` é opcional (até 500 caracteres). No `PUT`, os dois campos são opcionais e só o que for enviado é alterado.

### Principais retornos

| Código | Quando acontece | Exemplo de corpo |
|---|---|---|
| **200 OK** | GET, PUT e rotas de status com sucesso | o registro ou a lista de registros |
| **201 Created** | `POST /registros` criou o registro | o registro criado, já com `id` |
| **204 No Content** | `DELETE /registros/{id}` removeu o registro | sem corpo |
| **404 Not Found** | o `id` informado não existe | `{"detail": "Registro não encontrado"}` |
| **422 Unprocessable Entity** | corpo ou parâmetros inválidos (ex.: `titulo` vazio, `limite=0`) | `{"detail": [{"loc": ["body", "titulo"], "msg": "..."}]}` |
| **429 Too Many Requests** | o Nginx barrou o excesso de requisições (rate limit) | `{"detail": "Muitas requisicoes. Tente novamente em instantes."}` |
| **500 Internal Server Error** | erro inesperado no servidor (pode ser simulado em `/diagnostico/erro`) | `Internal Server Error` |
| **503 Service Unavailable** | o Nginx não conseguiu falar com a API (API fora do ar) | `{"detail": "API indisponivel no momento."}` |

### Vídeo de demonstração

▶️ **Vídeo (até 5 min):** [Assistir no Google Drive](https://drive.google.com/file/d/15gJrfgdWNMiEvBG7BU8Ip1LWbRGJRQLa/view?usp=sharing) · cópia no repositório: [docs/video_demonstracao_A3.mp4](docs/video_demonstracao_A3.mp4)

### Artigo

📄 **Artigo (PDF, modelo SBC):** [Abrir no Google Drive](https://drive.google.com/file/d/1ojtTWk76O8VDRdu1MJkRBQxUqgleWN-3/view?usp=sharing) · cópia no repositório: [docs/artigo_A3_sistemas_distribuidos.pdf](docs/artigo_A3_sistemas_distribuidos.pdf)

---

## 1. Estrutura do projeto

```
sd-fastapi-nginx/
├── app/
│   ├── __init__.py
│   ├── main.py                  # Ponto de entrada, middlewares e registro de rotas
│   ├── frontend/
│   │   └── index.html           # Front-end (HTML + JS) servido em /app/
│   ├── core/
│   │   ├── __init__.py
│   │   ├── database.py          # Conexão SQLite e inicialização do banco
│   │   └── observability.py     # Métricas Prometheus, logs Loguru e endpoint /metrics
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── registro.py          # Modelos Pydantic (validação de dados)
│   ├── repositories/
│   │   ├── __init__.py
│   │   └── registro.py          # Padrão Repository (CRUD e SQL isolado)
│   └── api/
│       ├── __init__.py          # Junta os routers (controladores modulares)
│       └── routes/
│           ├── __init__.py
│           ├── registros.py     # Endpoints /registros (@router)
│           └── diagnostico.py   # Endpoints para simular erro 500 e lentidão
├── nginx/
│   ├── fastapi.conf             # Configuração do Nginx (proxy reverso, rodando local)
│   └── fastapi.docker.conf      # Mesma configuração, para o docker-compose
├── prometheus/
│   └── prometheus.yml           # Alvos e intervalo de coleta do Prometheus
├── grafana/
│   ├── provisioning/            # Datasource e dashboards carregados automaticamente
│   └── dashboards/
│       └── api-observabilidade.json  # Dashboard: vazão, erros e latência
├── docs/
│   └── artigo_A3_sistemas_distribuidos.pdf  # Artigo do projeto (modelo SBC)
├── scripts/
│   ├── teste_rate_limit.py      # Script para testar o rate limiting
│   └── teste_carga.py           # Teste de carga para alimentar o dashboard
├── Dockerfile                   # Imagem da API
├── docker-compose.yml           # API + Nginx + Prometheus + Grafana
├── pyproject.toml
├── requirements.txt
└── README.md
```

Cada camada só conversa com a camada vizinha:

```
Rota (api/routes)  →  Repository (repositories)  →  Banco (core/database)
        ↑                                    
   Schemas (validam entrada e saída)
```

### Endpoints

| Método | Rota               | Descrição                                   |
|--------|--------------------|---------------------------------------------|
| GET    | `/`                | Mensagem de status                          |
| GET    | `/app/`            | Front-end web que consome a API             |
| GET    | `/docs`            | Documentação Swagger (OpenAPI)              |
| GET    | `/health`          | Health check da API                         |
| GET    | `/info`            | Mostra se a requisição passou pelo Nginx    |
| GET    | `/metrics`         | Métricas no formato Prometheus              |
| GET    | `/diagnostico/erro`| Simula um erro 500 (testar observabilidade) |
| GET    | `/diagnostico/lento?ms=500` | Simula uma resposta lenta          |
| GET    | `/registros`       | Lista registros (`?limite=` e `?offset=`)   |
| GET    | `/registros/{id}`  | Busca um registro                           |
| POST   | `/registros`       | Cria um registro                            |
| PUT    | `/registros/{id}`  | Atualiza um registro                        |
| DELETE | `/registros/{id}`  | Remove um registro                          |

---

## 2. Rodando a API

Com **uv** (recomendado):

```bash
uv sync
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000 --proxy-headers --forwarded-allow-ips="127.0.0.1"
```

Ou com **pip**:

```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate   |   Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000 --proxy-headers --forwarded-allow-ips="127.0.0.1"
```

> `--host 127.0.0.1` faz o Uvicorn aceitar conexões **só da própria máquina**, então ninguém de fora acessa a porta 8000.
> `--proxy-headers` e `--forwarded-allow-ips` fazem o Uvicorn confiar nos cabeçalhos `X-Forwarded-*` enviados pelo Nginx. Assim, a API enxerga o IP real do cliente.

---

## 3. Mini tutorial: configurando o Nginx

### 3.1 O que o Nginx faz aqui

O Nginx é um servidor web de alto desempenho. Neste projeto ele funciona como **proxy reverso**: é a porta de entrada do sistema. O cliente conversa só com o Nginx (porta **8080**), e o Nginx repassa a requisição para o Uvicorn (porta 8000), que fica escondido.

```
                 porta 8080                         127.0.0.1:8000
 ┌─────────┐   ┌──────────────────────────┐       ┌──────────────────┐     ┌────────┐
 │ Cliente │──▶│          NGINX           │──────▶│ Uvicorn + FastAPI│────▶│ SQLite │
 │(browser)│◀──│ rate limit · segurança · │◀──────│   (app.main:app) │◀────│        │
 └─────────┘   │ gzip · erros padronizados│       └──────────────────┘     └────────┘
               └──────────────────────────┘
```

Vantagens:
- **Isolamento:** a porta interna da aplicação não fica exposta.
- **Segurança:** o tráfego abusivo é barrado (rate limiting) antes de consumir recursos do Python.
- **Desempenho:** o Nginx atende milhares de conexões de forma assíncrona e só repassa ao Uvicorn o que precisa de processamento.
- **Escalabilidade:** o mesmo Nginx pode distribuir a carga entre várias instâncias da API (veja o bônus na seção 3.6).

### 3.2 Instalação

**Linux (Ubuntu/Debian) ou WSL**

```bash
sudo apt update
sudo apt install nginx -y
nginx -v
```

**Windows**

1. Baixe a versão *Stable* (zip) em <https://nginx.org/en/download.html>.
2. Extraia para `C:\nginx`.
3. Os comandos são executados dentro dessa pasta (PowerShell ou CMD).

**macOS**

```bash
brew install nginx
```

### 3.3 Configuração

Toda a configuração está em [`nginx/fastapi.conf`](nginx/fastapi.conf). Copie esse arquivo para o local certo do seu sistema:

| Sistema         | Onde colocar                                   | Passo extra                                                               |
|-----------------|------------------------------------------------|---------------------------------------------------------------------------|
| Linux / WSL     | `/etc/nginx/conf.d/fastapi.conf`               | Nenhum (o `nginx.conf` já inclui a pasta `conf.d`)                         |
| Windows         | `C:\nginx\conf\fastapi.conf`                   | Adicionar `include fastapi.conf;` dentro do bloco `http { }` de `conf\nginx.conf` |
| macOS (Homebrew)| `/opt/homebrew/etc/nginx/servers/fastapi.conf` | Nenhum                                                                    |

Linux / WSL:

```bash
sudo cp nginx/fastapi.conf /etc/nginx/conf.d/fastapi.conf
```

Windows, trecho do `C:\nginx\conf\nginx.conf` depois da alteração:

```nginx
http {
    include       mime.types;
    default_type  application/octet-stream;
    include       fastapi.conf;   # <- linha adicionada
    ...
}
```

#### O que cada parte do arquivo faz

| Diretiva | Função |
|---|---|
| `limit_req_zone ... rate=10r/s` | Cria a regra de rate limiting: cada IP pode fazer 10 requisições por segundo |
| `limit_conn_zone` / `limit_conn conn_limit 20` | Limita a 20 as conexões simultâneas por IP |
| `upstream fastapi_backend` | Lista os servidores da aplicação (o Uvicorn). Com mais de um servidor, o Nginx faz o balanceamento de carga |
| `listen 8080` | Porta pública que o cliente acessa |
| `server_tokens off` | Esconde a versão do Nginx (dificulta ataques direcionados) |
| `client_max_body_size 1m` | Rejeita corpos de requisição maiores que 1 MB |
| `add_header X-Content-Type-Options / X-Frame-Options / Referrer-Policy` | Cabeçalhos de segurança HTTP |
| `gzip on` | Comprime as respostas JSON |
| `limit_req ... burst=20 nodelay` | Aplica o rate limiting e aceita picos curtos de até 20 requisições extras |
| `proxy_pass http://fastapi_backend` | Repassa a requisição para o Uvicorn |
| `proxy_set_header X-Real-IP / X-Forwarded-For / X-Forwarded-Proto` | Informa à API o IP real do cliente e o protocolo original |
| `proxy_*_timeout` | Tempo máximo de espera pela API |
| `error_page 429 / 502 503 504` | Devolve erros em JSON em vez da página HTML padrão do Nginx |
| `location = /nginx-health` | Health check respondido pelo próprio Nginx, sem passar pelo Python |

### 3.4 Subindo tudo

**1. Suba a API** (terminal 1), como na seção 2:

```bash
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000 --proxy-headers --forwarded-allow-ips="127.0.0.1"
```

**2. Valide e inicie o Nginx** (terminal 2):

Linux / WSL:

```bash
sudo nginx -t                    # testa a sintaxe da configuração
sudo systemctl restart nginx     # ou: sudo service nginx restart (no WSL)
```

Windows (dentro de `C:\nginx`):

```powershell
.\nginx.exe -t        # testa a configuração
start nginx           # inicia
.\nginx.exe -s reload # recarrega após alterar a configuração
.\nginx.exe -s stop   # para
```

O `nginx -t` deve mostrar `syntax is ok` e `test is successful`.

### 3.5 Testando

> No PowerShell, use `curl.exe` em vez de `curl`.

**a) O Nginx está de pé?**

```bash
curl http://localhost:8080/nginx-health
# nginx ok
```

**b) A API responde pelo Nginx?** Abra no navegador: <http://localhost:8080/docs>

**c) A requisição passou mesmo pelo proxy?** Compare o acesso direto com o acesso pelo Nginx:

```bash
curl http://127.0.0.1:8000/info    # direto no Uvicorn → "passou_pelo_nginx": false
curl http://localhost:8080/info    # pelo Nginx       → "passou_pelo_nginx": true, com x_real_ip preenchido
```

**d) CRUD passando pelo Nginx:**

```bash
curl -X POST http://localhost:8080/registros \
     -H "Content-Type: application/json" \
     -d '{"titulo": "Teste via Nginx", "descricao": "Criado pelo proxy reverso"}'

curl http://localhost:8080/registros
curl -X PUT http://localhost:8080/registros/1 -H "Content-Type: application/json" -d '{"titulo": "Editado"}'
curl -X DELETE http://localhost:8080/registros/1 -i
```

**e) Rate limiting.** O script dispara 60 requisições simultâneas:

```bash
python scripts/teste_rate_limit.py
```

Resultado esperado (aproximado): algumas passam e o restante é barrado pelo Nginx com **429**, sem chegar no Python.

```
60 requisições para http://localhost:8080/health
  HTTP 200: 21
  HTTP 429: 39
```

**f) API fora do ar.** Pare o Uvicorn (Ctrl+C) e acesse `http://localhost:8080/registros`. O Nginx responde:

```json
{"detail": "API indisponivel no momento."}
```

### 3.6 Bônus: balanceamento de carga

Para ver o Nginx distribuindo a carga entre duas instâncias da API:

1. Em `nginx/fastapi.conf`, descomente a linha `server 127.0.0.1:8001;` dentro do `upstream`, copie o arquivo de novo e recarregue o Nginx.
2. Suba duas instâncias, cada uma em um terminal:

```bash
# Linux/macOS
INSTANCIA=api-1 uv run uvicorn app.main:app --host 127.0.0.1 --port 8000 --proxy-headers
INSTANCIA=api-2 uv run uvicorn app.main:app --host 127.0.0.1 --port 8001 --proxy-headers

# Windows (PowerShell)
$env:INSTANCIA="api-1"; uv run uvicorn app.main:app --host 127.0.0.1 --port 8000 --proxy-headers
$env:INSTANCIA="api-2"; uv run uvicorn app.main:app --host 127.0.0.1 --port 8001 --proxy-headers
```

3. Chame `curl http://localhost:8080/health` várias vezes. O campo `instancia` alterna entre `api-1` e `api-2`, porque o Nginx usa *round-robin* por padrão. O cabeçalho `X-Instancia` também mostra quem respondeu.

Se uma das instâncias cair, o Nginx passa a mandar tudo para a outra. Isso é **tolerância a falhas** na prática.

### 3.7 Problemas comuns

| Sintoma | Causa provável | Solução |
|---|---|---|
| `502 Bad Gateway` / "API indisponivel" | Uvicorn não está rodando na porta 8000 | Suba a API antes de testar |
| `bind() to 0.0.0.0:8080 failed` | Porta 8080 já está em uso | Feche o outro programa ou troque o `listen` para outra porta |
| `nginx -t` acusa `unknown directive` | Arquivo copiado com erro ou fora do bloco `http` | Confira o `include` (Windows) ou o local do arquivo |
| Alteração no `.conf` não fez efeito | Nginx não foi recarregado | `sudo systemctl reload nginx` ou `nginx -s reload` |
| No Windows, o Nginx não para | Processos ainda abertos | `.\nginx.exe -s stop` ou `taskkill /f /im nginx.exe` |

---

## 4. Observabilidade (Prometheus + Grafana)

Observabilidade é a capacidade de entender o que está acontecendo dentro do sistema olhando para o que ele produz por fora. Aqui usamos dois desses sinais:

- **Métricas:** números agregados ao longo do tempo (quantas requisições, quantos erros, quanto tempo levaram). São coletadas pelo **Prometheus** e desenhadas no **Grafana**.
- **Logs:** um registro de cada evento (cada requisição, cada erro), gerado com o **Loguru**.

### 4.1 Arquitetura

```
                                    rede interna do Docker (docker compose)
 ┌─────────┐  :8080  ┌────────┐       ┌───────────────────────────┐
 │ Cliente │────────▶│ NGINX  │──────▶│  API FastAPI  (api:8000)  │──▶ SQLite (volume)
 └─────────┘         └────────┘       │  • middleware de métricas │
                     /metrics → 403   │  • logs com Loguru ───────┼──▶ stdout + logs/api.log
                                      │  • GET /metrics           │
                                      └─────────────▲─────────────┘
                                                    │ scrape a cada 5s (pull)
                                      ┌─────────────┴─────────────┐
                                      │  Prometheus  (:9090)      │  guarda as séries temporais
                                      └─────────────▲─────────────┘
                                                    │ consultas PromQL
 ┌─────────┐  :3000                 ┌───────────────┴───────────┐
 │ Usuário │──────────────────────▶ │  Grafana  (:3000)         │  dashboard provisionado
 └─────────┘                        └───────────────────────────┘
```

| Serviço      | Imagem                     | Porta | Papel |
|--------------|----------------------------|-------|-------|
| `api`        | build do `Dockerfile`      | 8000 (só localhost) | API FastAPI instrumentada |
| `nginx`      | `nginx:1.27-alpine`        | 8080  | Proxy reverso (porta pública). Bloqueia `/metrics` para quem vem de fora |
| `prometheus` | `prom/prometheus:v2.54.1`  | 9090  | Lê `http://api:8000/metrics` a cada 5 s e armazena as séries |
| `grafana`    | `grafana/grafana:11.2.0`   | 3000  | Visualização. Datasource e dashboard já vêm configurados |

O Prometheus trabalha no modelo **pull**: é ele que vai até a API buscar as métricas. A API só precisa expor o endpoint `/metrics`. Como a coleta acontece pela rede interna do Docker, o `/metrics` não precisa ficar aberto ao público, e o Nginx devolve 403 para essa rota.

### 4.2 Etapa 1: instrumentação da API

Tudo fica em [`app/core/observability.py`](app/core/observability.py) e é ligado no `main.py` com `instrumentar(app)`.

Um **middleware** mede toda requisição que passa pela API e alimenta estas métricas:

| Métrica | Tipo | Labels | Para que serve |
|---|---|---|---|
| `http_requests_total` | Counter | `method`, `path`, `status` | Vazão e taxa de erros |
| `http_request_duration_seconds` | Histogram | `method`, `path` | Latência média e percentis (p95) |
| `http_requests_in_progress` | Gauge | `method` | Requisições sendo atendidas agora |
| `http_exceptions_total` | Counter | `path`, `exception` | Exceções não tratadas (viram 500) |

Detalhe importante: o label `path` usa o **modelo da rota** (`/registros/{registro_id}`) e não o caminho real (`/registros/42`). Se cada ID virasse uma série nova, o Prometheus ficaria com milhares de séries (problema conhecido como *alta cardinalidade*). As chamadas ao próprio `/metrics` não entram na contagem.

Os **logs** usam o Loguru. Cada requisição gera uma linha com método, rota, status, duração e IP do cliente. O nível muda conforme o resultado (`INFO` para 2xx/3xx, `WARNING` para 4xx, `ERROR` para 5xx, com o stack trace quando há exceção). Os logs do Uvicorn também passam pelo Loguru, então tudo sai no mesmo formato:

```
2026-11-26 15:40:02.118 | INFO     | api-1 | GET /registros -> 200 em 3.41 ms (cliente 172.18.0.1)
2026-11-26 15:40:02.305 | WARNING  | api-1 | GET /registros/999999 -> 404 em 2.10 ms (cliente 172.18.0.1)
2026-11-26 15:40:02.511 | ERROR    | api-1 | GET /diagnostico/erro -> 500 em 4.87 ms (cliente 172.18.0.1)
```

Variáveis de ambiente dos logs:

| Variável | Padrão | Efeito |
|---|---|---|
| `LOG_LEVEL` | `INFO` | Nível mínimo |
| `LOG_JSON` | `false` | `true` gera uma linha JSON por log (pronto para Loki, ELK etc.) |
| `LOG_FILE` | `logs/api.log` | Arquivo com rotação a cada 5 MB (mantém os 5 últimos) |

Exemplo do `/metrics`:

```
# HELP http_requests_total Total de requisições HTTP atendidas pela API
# TYPE http_requests_total counter
http_requests_total{method="GET",path="/registros",status="200"} 152.0
http_requests_total{method="GET",path="/registros/{registro_id}",status="404"} 17.0
# HELP http_request_duration_seconds Tempo de resposta das requisições HTTP, em segundos
# TYPE http_request_duration_seconds histogram
http_request_duration_seconds_bucket{le="0.005",method="GET",path="/registros"} 140.0
...
```

### 4.3 Etapa 2: orquestração com Docker Compose

Arquivos envolvidos:

- [`Dockerfile`](Dockerfile): imagem da API (Python 3.12 slim).
- [`docker-compose.yml`](docker-compose.yml): sobe os 4 serviços na mesma rede e define as portas e os volumes.
- [`prometheus/prometheus.yml`](prometheus/prometheus.yml): diz ao Prometheus para coletar `api:8000/metrics` a cada 5 s (`job_name: fastapi`).
- [`grafana/provisioning/`](grafana/provisioning): cadastra o Prometheus como datasource e carrega o dashboard automaticamente, sem clique manual.

**Subindo no GitHub Codespaces** (não precisa instalar nada):

1. No GitHub, clique em **Code → Codespaces → Create codespace on main**.
2. No terminal do Codespace:

   ```bash
   docker compose up -d --build
   docker compose ps          # os 4 serviços devem estar "running"
   ```

3. Abra a aba **Ports** (Portas) do VS Code. As portas 8080, 9090 e 3000 aparecem lá. Clique no ícone de globo para abrir cada uma no navegador.

**Subindo na máquina local** (com Docker Desktop): os mesmos comandos. Depois acesse:

| O quê | URL |
|---|---|
| API pelo Nginx (Swagger) | <http://localhost:8080/docs> |
| Métricas da API | <http://localhost:8000/metrics> |
| Prometheus → Targets (o `fastapi` deve estar **UP**) | <http://localhost:9090/targets> |
| Grafana (login `admin` / `admin`) | <http://localhost:3000> |

Para parar: `docker compose down` (adicione `-v` para apagar banco, métricas e configurações do Grafana).

> **Alternativa: Grafana Cloud.** Em vez do Grafana local, dá para usar o plano gratuito do Grafana Cloud: crie o stack, pegue a URL de *remote write* e o token em *Connections → Prometheus*, e acrescente um bloco `remote_write` no `prometheus.yml`. O dashboard pode ser importado pelo JSON em `grafana/dashboards/`.

### 4.4 Etapa 3: dashboard no Grafana

O dashboard **"API de Registros - Observabilidade"** (pasta *Sistemas Distribuídos*) já abre como página inicial do Grafana. O JSON dele foi gerado com ajuda de IA a partir da descrição dos três painéis pedidos, e as consultas PromQL foram conferidas uma a uma no Prometheus.

| Painel | Consulta PromQL | Leitura |
|---|---|---|
| **Vazão** (req/s) | `sum(rate(http_requests_total{job="fastapi"}[$__rate_interval]))` | Requisições atendidas por segundo (total e por rota) |
| **Taxa de erros 4xx** (%) | `100 * (sum(rate(http_requests_total{job="fastapi",status=~"4.."}[$__rate_interval])) or vector(0)) / sum(rate(http_requests_total{job="fastapi"}[$__rate_interval]))` | Erros causados pelo cliente (404, 422...) |
| **Taxa de erros 5xx** (%) | mesma consulta com `status=~"5.."` | Falhas do servidor |
| **Latência média** (s) | `sum(rate(http_request_duration_seconds_sum{job="fastapi"}[$__rate_interval])) / sum(rate(http_request_duration_seconds_count{job="fastapi"}[$__rate_interval]))` | Tempo médio de resposta. O painel também mostra o p95 com `histogram_quantile(0.95, ...)` |

`rate()` transforma o contador (que só cresce) em "quantos por segundo". A latência média é a soma dos tempos dividida pela quantidade de requisições no mesmo intervalo. Esses três painéis cobrem três dos "quatro sinais de ouro" do SRE do Google: **tráfego**, **erros** e **latência** (o quarto é saturação).

### 4.5 Etapa opcional: teste de carga e validação

Com a stack de pé, rode o teste de carga (só usa a biblioteca padrão do Python):

```bash
python scripts/teste_carga.py 120 10     # 120 segundos, 10 usuários simultâneos
```

O script mistura requisições de sucesso, 404, 422, erros 500 (`/diagnostico/erro`) e respostas lentas (`/diagnostico/lento`) e, no fim, imprime o total por status e a latência média. Para validar, compare esse resumo com o dashboard:

- a **vazão** no Grafana deve bater com o "~X req/s" do script;
- a **taxa de 5xx** deve ficar perto dos ~3% de `/diagnostico/erro`, e a de **4xx** perto dos ~13% (404 + 422);
- ao chamar `/diagnostico/lento?ms=2000` algumas vezes, a **latência** sobe visivelmente.

O teste vai direto na porta 8000 de propósito: se passar pelo Nginx (`http://localhost:8080`), o rate limit de 10 req/s devolve 429 **antes** de a requisição chegar à API, e esses 429 não aparecem nas métricas da API (ficam só no log do Nginx).

Consultas úteis para explorar no Prometheus (<http://localhost:9090/graph>):

```promql
sum by (status) (rate(http_requests_total[1m]))          # vazão separada por status
topk(5, sum by (path) (rate(http_requests_total[5m])))     # rotas mais acessadas
http_requests_in_progress                                  # requisições em andamento
increase(http_exceptions_total[15m])                       # exceções nos últimos 15 min
```

## 5. Referências

- NGINX Reverse Proxy Guide: <https://docs.nginx.com/nginx/admin-guide/web-server/reverse-proxy/>
- FastAPI: Behind a Proxy: <https://fastapi.tiangolo.com/advanced/behind-a-proxy/>
- FastAPI: Server Workers: <https://fastapi.tiangolo.com/deployment/server-workers/>
- NGINX Rate Limiting: <https://www.nginx.com/blog/rate-limiting-nginx/>
- Prometheus: Overview e boas práticas de nomes de métricas: <https://prometheus.io/docs/introduction/overview/> · <https://prometheus.io/docs/practices/naming/>
- prometheus-client (Python): <https://prometheus.github.io/client_python/>
- Loguru: <https://loguru.readthedocs.io/>
- Grafana: Provisioning: <https://grafana.com/docs/grafana/latest/administration/provisioning/>
- Google SRE Book, cap. 6 "Monitoring Distributed Systems" (os quatro sinais de ouro): <https://sre.google/sre-book/monitoring-distributed-systems/>
- TANENBAUM, A. S.; VAN STEEN, M. *Sistemas Distribuídos: Princípios e Paradigmas*. 2. ed. São Paulo: Pearson Prentice Hall, 2007. (Arquitetura de software, middleware e servidores proxy)
