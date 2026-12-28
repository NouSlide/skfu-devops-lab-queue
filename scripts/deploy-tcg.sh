#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export COMPOSE_FILE="${ROOT_DIR}/compose.yaml:${ROOT_DIR}/compose.tcg.yaml"
export POLL_SECONDS="${TCG_POLL_SECONDS:-30}"
exec bash "${ROOT_DIR}/scripts/deploy.sh"
