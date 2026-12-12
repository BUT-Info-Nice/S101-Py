# Architecture — E.Carrechan

> **But** : la **vue d'ensemble en une page** de l'architecture — ce qui compose le système,
> comment ça bouge, et où chaque chose vit. La vue détaillée (schéma de données, flux, conventions)
> est dans [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) ; la stack technique dans
> [`STACK.md`](STACK.md) ; la documentation indexée dans [`DOC.md`](DOC.md).

---

## 1. Vue globale

```text
┌──────────────────────┐     ┌──────────────────────────────────────┐     ┌──────────────────────────┐
│  data/*.csv          │     │  Backend — Django 6 + DRF            │     │  Frontend — React 18      │
│  (Gxy-z.csv pro /    │     │  carrechan_api  (port 8000)          │     │  + Router v7 + Tailwind  │
│   gen dev)           │     │  ┌──────────────────────────────┐    │     │  (port 5173)             │
└──────────┬───────────┘     │  │ ORM 10 tables                 │    │     │  Accueil / Factures      │
           │                 │  │ Facture / Rapport / SyncRun  │    │     │  Rapports / Sync         │
┌──────────▼───────────┐     │  │ Client / Produit /           │    │     │  useSearchParams         │
│  CLI  (carrechan)    │────▶│  │ FactureLigne / Caissier /    │◀───│     │  KPI + chart             │
│  gen · parser ·      │ push  │ │ Stock / MouvementStock /     │ pull│     │                         │
│  compta · stock ·    │  POST │ │ JournalComptable            │────▶│     │  bouton "Sync" ─────────▶│
│  factures · sync     │/receive      └──────────────────────────────┘    │      │                     │
└──────────────────────┘     │  /api/health/ · /factures/ · /sync/*            │      │                     │
                             │  (SQLite dev)                            │      └──────────────┬───────────┘
                             └──────────────────────┬───────────────────┘                     │
                                                     ▼                                       │
                                            output/logs/                                     │
                                            (artefacts, gitignored)                           │
```

**Principe de séparation** : le frontend ne lit jamais les CSV ; le CLI ne touche pas la source ;
le backend est la seule source de vérité (ORM/SQLite) ; l'URL est la source de vérité de l'état (frontend).

---

## 2. Les 3 couches

### 2.1. CLI — `cli/carrechan_cli/` (Python 3.13, stdlib-only)

| Module           | Rôle                                                                      |
| ---------------- | ------------------------------------------------------------------------- |
| `cli.py`         | argparse + sous-commandes + `gen` (multi-niveaux Faker)                   |
| `parser.py`      | CSV RFC 4180 (auto-détection séparateur, BOM UTF-8, mode strict/tolérant) |
| `sample_data.py` | Générateur déterministe fr_FR : `clean` / `ragged` / `messy`              |
| `reports.py`     | Compta (jour/sem) + stock (jour/sem)                                      |
| `factures.py`    | Groupement (date × client) → factures txt + html + checksum sha256        |
| `sync.py`        | Push idempotent `/api/sync/receive/` (upsert par checksum)                |
| `html_report.py` | Rapports HTML autonomes (aucune JS)                                       |

Point d'entrée : `carrechan_cli.cli:main` (`[project.scripts]`). Dépendances : stdlib, `faker` (optionnel). Tests : `cli/tests/` (53 tests).

### 2.2. Backend — `backend/` (Django 6 + DRF)

| Module                         | Rôle                                                                                                                              |
| ------------------------------ | --------------------------------------------------------------------------------------------------------------------------------- |
| `carrechan_api/models.py`      | ORM étendu : Facture + Rapport + SyncRun + Client/Produit/FactureLigne/Caissier/Stock/MouvementStock/JournalComptable (10 tables) |
| `carrechan_api/serializers.py` | DRF serializers Facture/Rapport/SyncRun                                                                                           |
| `carrechan_api/views.py`       | `/api/health/` · `/factures/` (+ `/{id}/`) · `/rapports/` · `/sync/status/` · `/sync/receive/` · `/sync/trigger/`                 |
| `carrechan_api/urls.py`        | Routeur DRF                                                                                                                       |
| `carrechan/settings.py`        | Lecture `.env` (os.environ > .env > dev default), CORS, ALLOWED_HOSTS                                                             |

Point d'entrée : `python manage.py runserver 0.0.0.0:8000` (`make backend`). Migrations : `make migrate` (idempotente).

### 2.3. Frontend — `frontend/` (React 18 + Vite 5 + Tailwind 3)

| Module                 | Rôle                                                                                                                                |
| ---------------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| `src/App.jsx`          | `HashRouter` + 4 routes `/` `/factures` `/rapports` `/sync`                                                                         |
| `src/api/client.js`    | `fetch` wrapper + `qs()` propre (skip les params vides)                                                                             |
| `src/pages/*.jsx`      | Accueil (KPI) · Factures (liste/recherche/pagination via URL) · Rapports (bilans + chart CSS) · Sync (trigger + historique SyncRun) |
| `src/components/ui/`   | shadcn/ui-style : Button / Card / Badge / Input / Separator / Skeleton / Table                                                      |
| `src/styles/index.css` | Tokens HSL CSS-variables + dark sidebar                                                                                             |

Point d'entrée : `npm run dev` (`make frontend`, port 5173, proxy `/api → :8000`).

---

## 3. Flux de données (sync)

```text
┌─────────┐  gen   ┌─────────┐  parse   ┌─────────┐  calc   ┌─────────┐
│ data/*  │───────▶│  Tickets │────────▶│ compta  │────────▶│ factures│
│ .csv    │        │ validés │          │/stock   │         │/rapports│
└─────────┘        └─────────┘          └─────────┘         └────┬────┘
                                                                  │
                                                                  ▼
                                       POST /api/sync/receive/  (checksum = sha256)
                                                                  │
                              ┌───────────────────────────────────┘
                              ▼
                    Backend → Factures/Rapports/SyncRun (upsert par checksum — idempotent)
                              │
                              ▼
                    Frontend (pull /api/factures/ · /rapports/ · /sync/status/)
                    bouton "Lancer la synchronisation" → POST /api/sync/trigger/
                    → le backend spawn `carrechan_cli sync data/<file>` en tâche de fond
```

**Idempotence** : checksum sha256 par objet (sérialisation canonique, triée) → upsert SQLite → ré-envoi = `skipped`, jamais de doublon. C'est la **feature phare** du projet.

---

## 4. Où ça vit

```text
carrechan/
├── cli/                # CLI (package carrechan_cli) — parser/generator/reports/factures/sync
├── backend/            # Django 6 + DRF — carrechan_api (models/serializers/views) + carrechan/settings
├── frontend/           # React 18 + Vite 5 + Tailwind 3 — src/ + tailwind.config + vite.config
├── data/               # exemple.csv (généré) — Gxy-z.csv (professeur, pro seulement)
├── docs/               # ARCHITECTURE/BENCHMARKS/DEPLOYMENT/RUNBOOK + uml/ (8 .puml + SVG + README)
├── tools/              # md2html.py (HTML standalone) + generate-env.sh (.env local)
├── .github/workflows/  # CI : CLI + Backend + Frontend
├── Makefile            # orchestration (build/test/lint/zip/…)
├── CAHIER_DES_CHARGES.md/.html    # CDC — source de vérité des exigences
├── COMPTE_RENDU.md/.html          # compte rendu de livraison
├── README.md           # point d'entrée
├── STACK.md            # stack technique (versions réelles)
├── ARCHITECTURE.md     # cette page
├── DOC.md              # index documentation
└── auteurs.txt         # G1C / Johan Polsinelli
```

---

## 5. Décisions d'architecture

| Décision                                 | Pourquoi                                   | Voir                                          |
| ---------------------------------------- | ------------------------------------------ | --------------------------------------------- |
| HashRouter (et pas BrowserRouter)        | SPA servable en statique sans rewrites     | [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md) §1 |
| useSearchParams (URL = source de vérité) | Filtres/pagination partages + rechargeable | [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md) §2 |
| stdlib `csv` (parser)                    | CLI léger, offline-friendly, zero dép.     | [`STACK.md`](STACK.md) §2                     |
| Django ORM étendu                        | Réutilisable sur tous les champs métier    | CDC §5.11                                     |
| HTML statique pour CDC/compte-rendu      | Lisible en navigateur IUT sans JS          | `tools/md2html.py`                            |
| `.env` gitignored + chmod 600            | Sécurité — aucun secret dans le dépôt      | CDC §5.7                                      |
| GitHub Actions (3 jobs)                  | Qualité automatisée (lint + test + build)  | `.github/workflows/ci.yml`                    |

---

## 6. En production

Voir [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) : `.env` prod (`DJANGO_DEBUG=false`, CORS off), nginx + Gunicorn, SQLite→Postgres par changement de `DATABASES`, SPA statique servie depuis `frontend/dist/`. La production est **hors périmètre de ce sandbox** — documentation seulement.

---

## 7. Outils de validation

- `PYTHONPATH=cli python3 -m carrechan_cli …` → CLI local ;
- `python -m unittest discover cli/tests` → 53 tests (parser RFC 4180, générateur, rapports, factures, sync) ;
- `ruff check . && mypy` → qualité Python ;
- `npm run lint && npm run format:check && npm run build` → qualité frontend ;
- `python manage.py check` → santé backend ;
- `pre-commit run --all-files` → gate local.

---

_Architecture rédigée le 2026-12-12 · Johan Polsinelli_
