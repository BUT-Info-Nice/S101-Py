"""Paramètres du projet E.Carrechan (backend Django).

Sources de configuration (par ordre de priorité) :
1. Variables d'environnement système (`os.environ`)
2. Le fichier .env généré par `tools/generate-env.sh` (racine du projet)
3. Valeurs de développement par défaut

Variables reconnues (cf. tools/generate-env.sh et docs/DEPLOYMENT.md) :
- DJANGO_SECRET_KEY / CARRECHAN_SECRET : clé secrète (dev par défaut sinon)
- DJANGO_DEBUG / CARRECHAN_DEBUG       : true/false (dev par défaut)
- DJANGO_ALLOWED_HOSTS / CARRECHAN_ALLOWED_HOSTS : liste CSV
- DJANGO_DB_NAME / CARRECHAN_DB_PATH   : chemin du fichier SQLite
- DJANGO_TIME_ZONE                    : fuseau horaire
- DJANGO_USE_TZ                        : true/false
- DJANGO_ENV                           : développement|production
- CARRECHAN_SYNC_FILE / CARRECHAN_CLI_DIR / CARRECHAN_BACKEND_URL : chemins sync
"""

from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent  # backend/


def _load_env_file(path: Path) -> dict[str, str]:
    """Charge un fichier .env local sans dépendance externe (skip des commentaires)."""
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            values[key] = value
    return values


_ENV = _load_env_file(BASE_DIR.parent / ".env")


def _env(*names: str, default: str = "") -> str:
    """Premier réglage trouvé parmi plusieurs noms (env → .env → défaut)."""
    for name in names:
        v = os.environ.get(name) or _ENV.get(name)
        if v is not None and v != "":
            return v
    return default


# --- Sécurité -----------------------------------------------------------
SECRET_KEY = _env(
    "DJANGO_SECRET_KEY",
    "CARRECHAN_SECRET",
    default="dev-only-secret-key-change-me-in-production",
)
DEBUG = _env("DJANGO_DEBUG", "CARRECHAN_DEBUG", default="true").lower() in (
    "1",
    "true",
    "yes",
)
ALLOWED_HOSTS = (_env("DJANGO_ALLOWED_HOSTS", "CARRECHAN_ALLOWED_HOSTS", default="*") or "*").split(
    ","
)
ALLOWED_HOSTS = [h.strip() for h in ALLOWED_HOSTS if h.strip()]

ENVIRONMENT = _env("DJANGO_ENV", default="development").lower()

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "carrechan_api",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "carrechan.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "carrechan.wsgi.application"

# --- Base de données ---------------------------------------------------
DB_PATH = _env(
    "DJANGO_DB_NAME",
    "CARRECHAN_DB_PATH",
    default=str(BASE_DIR / "carrechan.db"),
)
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": DB_PATH,
    }
}

# --- i18n / dates -------------------------------------------------------
LANGUAGE_CODE = "fr-fr"
TIME_ZONE = _env("DJANGO_TIME_ZONE", default="Europe/Paris")
USE_I18N = True
USE_TZ = _env("DJANGO_USE_TZ", default="true").lower() not in ("0", "false", "no", "")

# --- REST framework -----------------------------------------------------
REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
        "rest_framework.renderers.BrowsableAPIRenderer",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        # Dev local : API ouverte. À renforcer avant production (voir CDC §5.7).
        "rest_framework.permissions.AllowAny",
    ],
}

# --- Autres --------------------------------------------------------------
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
STATIC_URL = "static/"

# --- Sync CLI (SF-07) ----------------------------------------------------
# Chemins utiles pour l'endpoint /api/sync/trigger/
CARRECHAN_ROOT = BASE_DIR.parent  # racine du projet
CARRECHAN_CLI_DIR = Path(_env("CARRECHAN_CLI_DIR", default=str(CARRECHAN_ROOT / "cli")))
CARRECHAN_DATA_FILE = _env(
    "CARRECHAN_SYNC_FILE",
    default=str(CARRECHAN_ROOT / "data" / "exemple.csv"),
)
CARRECHAN_BACKEND_URL = _env("CARRECHAN_BACKEND_URL", default="http://127.0.0.1:8000")
