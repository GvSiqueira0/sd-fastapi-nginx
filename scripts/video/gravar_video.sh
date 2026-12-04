#!/usr/bin/env bash
# Grava o vídeo de demonstração da A3 (pensado para rodar no GitHub Codespaces).
# Uso:  bash scripts/video/gravar_video.sh
set -euo pipefail
cd "$(dirname "$0")/../.."

echo ">> Subindo a stack (API, Nginx, Prometheus e Grafana)"
docker compose up -d --build

echo ">> Instalando o Playwright e o ffmpeg"
python3 -m pip install -q playwright
python3 -m playwright install --with-deps chromium >/dev/null
command -v ffmpeg >/dev/null || (sudo apt-get update -qq && sudo apt-get install -y -qq ffmpeg >/dev/null)

echo ">> Esperando a API responder pelo Nginx"
for i in $(seq 1 60); do
  if curl -fs http://localhost:8080/health >/dev/null; then break; fi
  sleep 2
done
echo ">> Esperando o Grafana"
for i in $(seq 1 60); do
  if curl -fs http://localhost:3000/api/health >/dev/null; then break; fi
  sleep 2
done

echo ">> Gravando o vídeo (cerca de 4 minutos)"
python3 scripts/video/gravar_video.py
