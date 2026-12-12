#!/usr/bin/env bash
#
# generate-env.sh — génère un fichier .env local pour les tests (SF-03).
#
# Usage :
#   tools/generate-env.sh [output.env]
#
# Entrées (variables d'environnement facultatives — remplacent les valeurs par défaut) :
#   DJANGO_ENV=development|production   (défaut : development)
#   DJANGO_SECRET_KEY                    (défaut : généré aléatoirement)
#   DJANGO_DEBUG                         (défaut : true si development)
#   DJANGO_ALLOWED_HOSTS                 (défaut : 127.0.0.1,localhost,.e2b.app)
#   DJANGO_DB_ENGINE                     (défaut : django.db.backends.sqlite3)
#   DJANGO_DB_NAME                       (défaut : backend/carrechan/db.sqlite3)
#   DJANGO_TIME_ZONE                     (défaut : Europe/Paris)
#   DJANGO_USE_TZ                        (défaut : true)
#   CORS_ALLOW_ALL_ORIGINS               (défaut : true si development)
#   CORS_ALLOWED_ORIGINS                 (défaut : http://localhost:5173,http://127.0.0.1:5173)
#   VITE_API_BASE_URL                    (défaut : http://127.0.0.1:8000/api)
#   LOG_LEVEL                            (défaut : INFO)
#
# Sécurité : ce script ne fait AUCUN accès réseau ; il écrit uniquement un fichier
# local. La clé générée est LOCALE — ne l'embarquez jamais en production.
#
set -euo pipefail

# ---------------------------------------------------------------------------
# Traçabilité
# ---------------------------------------------------------------------------
SCRIPT_PATH="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" &>/dev/null && pwd)/$(basename -- "${BASH_SOURCE[0]}")"
SCRIPT_DIR="$(cd -- "$(dirname -- "${SCRIPT_PATH}")" &>/dev/null && pwd)"
PROJECT_ROOT="$(cd -- "${SCRIPT_DIR}/.." &>/dev/null && pwd)"
OUT="${1:-${PROJECT_ROOT}/.env}"

DEFAULT_ENV="${DJANGO_ENV:-development}"

# Génération d'une clé privée (aléatoire, non prédite)
gen_secret_key() {
    if command -v openssl >/dev/null 2>&1; then
        openssl rand -hex 32 2>/dev/null || python3 - "$SCRIPT_DIR" <<'PY'
import secrets
print(secrets.token_hex(32))
PY
    elif command -v python3 >/dev/null 2>&1; then
        python3 -c "import secrets; print(secrets.token_hex(32))"
    else
        echo "insecure-dev-key-replace-me-$(date +%s)"
    fi
}

DJANGO_SECRET_KEY="${DJANGO_SECRET_KEY:-$(gen_secret_key)}"
DEFAULT_DEBUG="true"
DEFAULT_ALLOW_ALL="true"
DEFAULT_HOSTS="127.0.0.1,localhost,.e2b.app"
DEFAULT_CORS_ORIGINS="http://localhost:5173,http://127.0.0.1:5173"
DEFAULT_VITE_API_URL="http://127.0.0.1:8000/api"
DEFAULT_TIME_ZONE="Europe/Paris"
DEFAULT_DB_NAME="${PROJECT_ROOT}/backend/carrechan/db.sqlite3"
DEFAULT_LOG_LEVEL="INFO"

if [[ "${DEFAULT_ENV}" == "production" ]]; then
    DEFAULT_DEBUG="false"
    DEFAULT_ALLOW_ALL="false"
    DEFAULT_CORS_ORIGINS="https://carrechan.example.com"
    DEFAULT_VITE_API_URL="https://api.carrechan.example.com/api"
fi

DJANGO_DEBUG="${DJANGO_DEBUG:-${DEFAULT_DEBUG}}"
DJANGO_ALLOWED_HOSTS="${DJANGO_ALLOWED_HOSTS:-${DEFAULT_HOSTS}}"
DJANGO_DB_ENGINE="${DJANGO_DB_ENGINE:-django.db.backends.sqlite3}"
DJANGO_DB_NAME="${DJANGO_DB_NAME:-${DEFAULT_DB_NAME}}"
DJANGO_TIME_ZONE="${DJANGO_TIME_ZONE:-${DEFAULT_TIME_ZONE}}"
DJANGO_USE_TZ="${DJANGO_USE_TZ:-true}"
CORS_ALLOW_ALL_ORIGINS="${CORS_ALLOW_ALL_ORIGINS:-${DEFAULT_ALLOW_ALL}}"
CORS_ALLOWED_ORIGINS="${CORS_ALLOWED_ORIGINS:-${DEFAULT_CORS_ORIGINS}}"
VITE_API_BASE_URL="${VITE_API_BASE_URL:-${DEFAULT_VITE_API_URL}}"
LOG_LEVEL="${LOG_LEVEL:-${DEFAULT_LOG_LEVEL}}"

{
    echo "# ================================================================="
    echo "# E.Carrechan — fichier .env généré par tools/generate-env.sh"
    echo "# EN AUCUN CAS NE COMMITTEZ ce fichier dans le repo (cf. .gitignore)"
    echo "# Généré le : $(date -u +%Y-%m-%dT%H:%M:%S%z)"
    echo "# Environnement : ${DEFAULT_ENV}"
    echo "# ================================================================="
    echo ""
    echo "DJANGO_ENV=${DEFAULT_ENV}"
    echo "DJANGO_SECRET_KEY=${DJANGO_SECRET_KEY}"
    echo "DJANGO_DEBUG=${DJANGO_DEBUG}"
    echo "DJANGO_ALLOWED_HOSTS=${DJANGO_ALLOWED_HOSTS}"
    echo ""
    echo "DJANGO_DB_ENGINE=${DJANGO_DB_ENGINE}"
    echo "DJANGO_DB_NAME=${DJANGO_DB_NAME}"
    echo "DJANGO_TIME_ZONE=${DJANGO_TIME_ZONE}"
    echo "DJANGO_USE_TZ=${DJANGO_USE_TZ}"
    echo ""
    echo "CORS_ALLOW_ALL_ORIGINS=${CORS_ALLOW_ALL_ORIGINS}"
    echo "CORS_ALLOWED_ORIGINS=${CORS_ALLOWED_ORIGINS}"
    echo ""
    echo "VITE_API_BASE_URL=${VITE_API_BASE_URL}"
    echo "LOG_LEVEL=${LOG_LEVEL}"
} > "${OUT}"

chmod 600 "${OUT}" 2>/dev/null || true

echo "✓ .env écrit : ${OUT}"
echo "  - DJANGO_ENV     = ${DEFAULT_ENV}"
echo "  - DJANGO_DEBUG   = ${DJANGO_DEBUG}"
echo "  - DB_NAME        = ${DJANGO_DB_NAME}"
echo "  - CORS_ALL_ORIGINS = ${CORS_ALLOW_ALL_ORIGINS}"
echo "  - VITE_API_BASE_URL = ${VITE_API_BASE_URL}"
echo ""
echo "Note : clé générée en local — ne pas commit. Voir docs/DEPLOYMENT.md."
