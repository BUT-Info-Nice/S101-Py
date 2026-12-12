# Déploiement — E.Carrechan

Document d'opérationnel : variables d'environnement, procédures de démarrage et
de déploiement en production.

## 1. Configuration par `.env` (SF-11)

Le dépôt génère un fichier `.env` local via `tools/generate-env.sh`. Ce fichier est **gitignored** et **chmod 600** — ne le committez jamais.

```bash
# Dev (défaut)
bash tools/generate-env.sh

# Production
DJANGO_ENV=production bash tools/generate-env.sh
```

Le backend (`backend/carrechan/settings.py`) lit :

1. `os.environ` (priorité la plus haute),
2. `.env` à la racine du projet,
3. Valeurs par défaut (dev).

### Variables reconnues

| Variable                 | Dev                            | Prod                                            | Description                             |
| ------------------------ | ------------------------------ | ----------------------------------------------- | --------------------------------------- |
| `DJANGO_ENV`             | `development`                  | `production`                                    | État de l'application                   |
| `DJANGO_SECRET_KEY`      | random hex 64                  | random hex 64                                   | Clef secrète Django (ne jamais exposer) |
| `DJANGO_DEBUG`           | `true`                         | `false`                                         | Mode debug                              |
| `DJANGO_ALLOWED_HOSTS`   | `127.0.0.1,localhost,.e2b.app` | vos noms DNS                                    | Liste CSV                               |
| `DJANGO_DB_NAME`         | `backend/carrechan/db.sqlite3` | `/var/www/data/carrechan.sqlite3` (ou Postgres) | Fichier SQLite ou URL DB                |
| `DJANGO_TIME_ZONE`       | `Europe/Paris`                 | idem                                            | Fuseau horaire                          |
| `DJANGO_USE_TZ`          | `true`                         | idem                                            | Mode fuseau                             |
| `CORS_ALLOW_ALL_ORIGINS` | `true`                         | `false`                                         | CORS libéral en dev                     |
| `CORS_ALLOWED_ORIGINS`   | `http://localhost:5173,...`    | vos noms DNS                                    | Liste CORS                              |
| `VITE_API_BASE_URL`      | `http://127.0.0.1:8000/api`    | `https://api.votre-domine/api`                  | Base de l'API côté frontend             |
| `LOG_LEVEL`              | `INFO`                         | `INFO`                                          | Niveau de logging                       |
| `CARRECHAN_CLI_DIR`      | `<root>/cli`                   | `/srv/carrechan/cli`                            | Chemin du CLI (utilisé pour trigger)    |
| `CARRECHAN_DATA_FILE`    | `<root>/data/exemple.csv`      | `/srv/carrechan/data/Gxy-z.csv`                 | CSV utilisé par sync/trigger            |
| `CARRECHAN_BACKEND_URL`  | `http://127.0.0.1:8000`        | `https://api.votre-domine`                      | URL publique du backend                 |

### En production

- `DJANGO_DEBUG=false` — Django n'affiche plus de stack trace ;
- `CORS_ALLOW_ALL_ORIGINS=false` + `CORS_ALLOWED_ORIGINS` points à vos noms de domaine ;
- `DJANGO_ALLOWED_HOSTS` configuré (pas `*`) ;
- `SECRET_KEY` doit être un secret aléatoire (openssl/python) — jamais committé ;
- `DB_ENGINE` (optionnel) → `django.db.backends.postgresql` + `DJANGO_DB_NAME=postgresql://...` via Django env.

## 2. Démarrage local (dev)

```bash
make install            # pip editable (CLI) + npm ci (frontend)
make data               # Génère data/exemple.csv (niveau clean, seed 42)
bash tools/generate-env.sh  # Crée le .env
make backend            # Port 8000
make frontend           # Port 5173
```

## 3. Déploiement production (IUT serveur)

Voir `docs/uml/05-deployment.puml` — Nginx + Gunicorn/uWSGI + Django + SQLite (or Postgres).

```bash
# Exemple : nginx avec reverse-proxy vers Gunicorn
upstream carrechan_backend {
    server 127.0.0.1:8001;
}
location /api/ {
    proxy_pass http://carrechan_backend;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-Proto $scheme;
}
location / {
    root /var/www/carrechan/dist;
    try_files $uri $uri/ /index.html;
}
```

Services recommandés : `gunicorn` ou `uwsgi` (pas `manage.py runserver` en prod).

## 4. Rollback / notes

- Le CLI est idempotent : re-run sûr (`skipped` par checksum) ;
- Le backend est idempotent : upsert par checksum sha256 ;
- La DB SQLite n'a pas de migrations dangereuses en rollback (les tables étendues sont ajoutées par `migrate`).
