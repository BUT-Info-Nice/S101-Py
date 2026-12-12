# Runbook — E.Carrechan

Opérations de routine, diagnostic et réponses aux incidents. Réservé aux développeurs
et aux administrateurs qui exploitent le projet (Johan Polsinelli, équipe solo).

---

## 1. Vue d'ensemble des services

| Service  | Technologie             | Port | Commande de démarrage                       |
| -------- | ----------------------- | ---- | ------------------------------------------- |
| Backend  | Django 6 + DRF          | 8000 | `make backend`                              |
| Frontend | Vite + React 18 (SPA)   | 5173 | `make frontend`                             |
| CLI      | Python (stdlib + Faker) | —    | `PYTHONPATH=cli python3 -m carrechan_cli …` |

Le backend est le **point d'entrée unique** de la donnée ; le frontend ne lit jamais les CSV.

> ⚠️ Tant que tu n'as pas exécuté `make env`, le backend tourne en mode défaut (dev) avec une
> clé Django éphémère — **ne jamais déployer ce mode en production**.

---

## 2. Démarrage (dev)

```bash
make install        # dépendances backend/frontend + pip install -e ./cli
make env            # génère .env local (gitignored, chmod 600)
make data           # régénère data/exemple.csv (seed 42, niveau clean)
make migrate        # applique les migrations (idempotent)
make backend        # terminal 1 : Django runserver
make frontend       # terminal 2 : Vite dev
```

Vérification rapide :

```bash
curl http://127.0.0.1:8000/api/health/      # {"status":"ok", ...}
# puis ouvrir http://127.0.0.1:5173
```

---

## 3. Opérations quotidiennes

### 3.1. Synchronisation CLI → API

```bash
make sync                       # push data/exemple.csv → /api/sync/receive/
# ou manuellement :
PYTHONPATH=cli python3 -m carrechan_cli sync data/exemple.csv --backend http://127.0.0.1:8000
```

- Le payload est **idempotent** (checksum sha256) — ré-exécuter ne produit pas de doublons ;
- Chaque run est journalisé : `output/logs/run-YYYYMMDD-HHMMSS.log` ;
- Le web (onglet « Sync ») : bouton « Lancer la synchronisation » (trigger) et historique des `SyncRun`.

### 3.2. Génération des données dev

```bash
make data           # clean — data/exemple.csv (défaut : seed 42, 7 jours)
make data-ragged    # data/ragged.csv — données irrégulières (; = séparateur, niveau ragged)
make data-messy     # data/messy.csv — données sales (test parseur robuste)
```

Le générateur est **déterministe** (même seed + paramètres → mêmes octets).

### 3.3. Mise à jour des rapports / HTML

```bash
make docs           # régénère CAHIER_DES_CHARGES.html + COMPTE_RENDU.html (stdlib, sans JS)
```

---

## 4. Diagnostics

| Symptôme                    | Cause probable                             | Réponse                                                                                                     |
| --------------------------- | ------------------------------------------ | ----------------------------------------------------------------------------------------------------------- |
| `404 /api/*`                | Backend non lancé / port différent         | `make backend` puis `curl http://127.0.0.1:8000/api/health/`                                                |
| Frontend blanc, erreur CORS | `.env` non généré / origin non autorisé    | `make env` ; vérifier `CORS_ALLOW_ALL_ORIGINS` (dev : `true`)                                               |
| `ParserError` dans le log   | `Gxy-z.csv` mal formé                      | Le CLI reste **tolérant par défaut** — lire le log `output/logs/*.log` ; rerun avec `--strict` pour bloquer |
| 0 ligne dans `exemple.csv`  | Faker absent ou seed corrompu              | `make install` puis `make data` ; vérifier `PYTHONPATH=cli`                                                 |
| `No such command`           | Branchement en `pip install -e ./cli` raté | `pip3 install -e ./cli` puis `which carrechan`                                                              |

### 4.1. Logs utiles

- Backend : sortie Django (`manage.py runserver`) + `--settings` de référence ;
- CLI : `output/logs/run-*.log` (stdout du dernier run, remplace l'ancien le même jour) ;
- Frontend : console navigateur (erreurs réseau → Network + `/api/*`).

---

## 5. Mise en production (hors périmètre de ce sandbox)

- `DJANGO_ENV=production make env` → `.env` production (`DJANGO_DEBUG=false`, `CORS_ALLOW_ALL_ORIGINS=false`, `CORS_ALLOWED_ORIGINS` explicite) ;
- Migrations : `cd backend && python3 manage.py migrate` (Postgres en prod) ;
- Reverse proxy : nginx (voir `docs/DEPLOYMENT.md`) ;
- Frontend : `make build` → `frontend/dist/` (SPA statique) ;
- **Jamais** de `.env` commité — gitignored + chmod 600.

---

## 6. Sauvegarde / restauration

- Données dev : régénérer à tout moment (`make data`) — aucune base à sauvegarder ;
- Base dev SQLite : `backend/carrechan/db.sqlite3` (gitignored) — supprimable puis `make migrate` ;
- Produit du professeur `data/Gxy-z.csv` : **ne jamais modifier** — lecture seule, prod uniquement.

---

## 7. Contacts & escalade

- Équipe : Johan Polsinelli (solo) · Université Toulon — IUT · Groupe G1C · 2026-12-12 ;
- CDC de référence : `CAHIER_DES_CHARGES.md` (v2.0) — sections 5 (technique), 6 (ressources), 11 (définition du succès) ;
- UML de référence : `docs/uml/` (architecture · ERD · séquence · déploiement).

---

_Runbook rédigé le 2026-12-12 · Johan Polsinelli_
