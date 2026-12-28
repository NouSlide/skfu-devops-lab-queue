#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export COMPOSE_FILE="${ROOT_DIR}/compose.yaml:${ROOT_DIR}/compose.tcg.yaml"
exec bash "${ROOT_DIR}/scripts/deploy.sh"
