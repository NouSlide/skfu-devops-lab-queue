#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [[ ! -f .env ]]; then
    echo "Не найден .env. Скопируйте .env.example в .env и задайте POSTGRES_PASSWORD." >&2
    exit 1
fi
if ! command -v docker >/dev/null 2>&1; then
    echo "Не найден docker CLI." >&2
    exit 1
fi
if [[ -n "$(git status --porcelain)" ]]; then
    echo "Рабочее дерево Git изменено. Закоммитьте проверенную версию перед деплоем." >&2
    exit 1
fi

export APP_VERSION="$(git rev-parse --short HEAD)"
echo "Deploying lab-queue version ${APP_VERSION}"
docker compose up -d --build

ready_timeout="${DEPLOY_READY_TIMEOUT_SECONDS:-600}"
ready_poll="${DEPLOY_READY_POLL_SECONDS:-5}"
ready=0
deadline=$((SECONDS + ready_timeout))
while (( SECONDS < deadline )); do
    if curl --silent --show-error --fail --max-time 10 http://127.0.0.1:8000/ready >/dev/null; then
        ready=1
        break
    fi
    sleep "$ready_poll"
done
if [[ "$ready" -ne 1 ]]; then
    echo "API не стала готова за ${ready_timeout} секунд. Последние логи:" >&2
    docker compose logs --tail=80 api db >&2 || true
    exit 1
fi

docker compose exec -T api python - <<'PY'
import json
import os
import sys
import time
import urllib.request

base = "http://127.0.0.1:8000"
expected = os.environ["APP_VERSION"]
interval = int(os.environ.get("POLL_SECONDS", "5"))
max_age = max(10, 2 * interval + 5)

with urllib.request.urlopen(f"{base}/health", timeout=3) as response:
    version = json.load(response)["version"]
if version != expected:
    sys.exit(f"Ожидалась версия {expected}, запущена {version}")

deadline = time.monotonic() + max(180, interval + 60)
while time.monotonic() < deadline:
    with urllib.request.urlopen(f"{base}/api/state", timeout=3) as response:
        state = json.load(response)
    age = state.get("worker_age", -1)
    if isinstance(age, int) and 0 <= age <= max_age:
        print(f"Deploy OK: version={version}, ready=200, worker_age_seconds={age}")
        break
    time.sleep(2)
else:
    sys.exit("API готова, но успешный цикл worker не обнаружен за 60 секунд")
PY

docker compose ps
