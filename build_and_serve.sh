#!/usr/bin/env bash
set -euo pipefail

# Optional overrides
PORT="${PORT:-8000}"
SITE_DIR="${SITE_DIR:-_site}"
JEKYLL_ENV="${JEKYLL_ENV:-production}"

cleanup() {
  local exit_code=$?
  if [[ -d "${SITE_DIR}" || -d .jekyll-cache ]]; then
    log "Removing generated artifacts..."
    rm -rf "${SITE_DIR}" .jekyll-cache || true
  fi
  exit "${exit_code}"
}

log() {
  printf '[%s] %s\n' "$(date +'%H:%M:%S')" "$*"
}

trap cleanup EXIT

log "Building site with JEKYLL_ENV=${JEKYLL_ENV}..."
JEKYLL_ENV="${JEKYLL_ENV}" bundle exec jekyll build "$@"

log "Serving ${SITE_DIR} at http://0.0.0.0:${PORT}. Press Ctrl+C to stop."
python -m http.server "${PORT}" --directory "${SITE_DIR}"
