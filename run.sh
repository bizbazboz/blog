#!/usr/bin/env bash
set -euo pipefail

# Optional overrides
PORT="${PORT:-8000}"
SITE_DIR="${SITE_DIR:-_site-${PORT}}"
JEKYLL_ENV="${JEKYLL_ENV:-production}"
BASEURL="${BASEURL:-/proxy/${PORT}}"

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

port_is_busy() {
  python -c 'import socket, sys; sock = socket.socket(); sock.settimeout(0.25); result = sock.connect_ex(("127.0.0.1", int(sys.argv[1]))); sock.close(); raise SystemExit(0 if result == 0 else 1)' "${PORT}"
}

# Check before registering cleanup so a duplicate launch cannot delete an active build.
if port_is_busy; then
  log "Port ${PORT} is already in use. Reuse the existing preview or stop it before running this script again."
  exit 1
fi

trap cleanup EXIT

log "Building site with JEKYLL_ENV=${JEKYLL_ENV} and baseurl=${BASEURL}..."
JEKYLL_ENV="${JEKYLL_ENV}" bundle exec jekyll build --baseurl "${BASEURL}" --destination "${SITE_DIR}" "$@"

log "Serving ${SITE_DIR} at http://0.0.0.0:${PORT}. Press Ctrl+C to stop."
python -m http.server "${PORT}" --directory "${SITE_DIR}"
