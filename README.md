# E.Carrechan — Reprise après la panne de base de données

> **Groupe G1C · Johan Polsinelli · TD R101 · 24 h d'autonomie**
> Reconstruire, à partir des seuls **fichiers journaliers de tickets** (CSV), les bilans
> comptables, les sorties de stock, les factures et la vue consolidée des équipes.

**Stack** : Python 3.13 (CLI) · Django 6 + Django REST Framework (backend) · React 18 +
React Router v7 + Tailwind 3 + shadcn/ui (web) · Faker + supacsv · Ruff / ESLint /
Prettier / mypy / pre-commit / GitHub Actions.

![CI](https://img.shields.io/badge/CI-ruff%20·%20mypy%20·%20unittest%20·%20ESLint%20·%20Prettier-0e8f5a?style=flat-square)

---

## Table des matières

- [Vue d'ensemble](#vue-densemble)
- [Architecture](#architecture)
- [Démarrage rapide](#démarrage-rapide)
- [Configuration .env](#configuration-env)
- [Commandes CLI](#commandes-cli)
- [API REST](#api-rest)
- [Web — pages & UX](#web--pages--ux)
- [Design System](#design-system)
- [Feature sync : workflow](#feature-sync--workflow)
- [Tests & vérifications](#tests--vérifications)
- [Organisation du dépôt](#organisation-du-dépôt)
- [Livrables (conformité consignes)](#livrables-conformité-consignes)

---

## Vue d'ensemble

La grande surface E.Carrechan a été touchée par la panne de la base de données. Il ne
reste que des fichiers journaliers de tickets (`data/*.csv`). Le projet **carrechan**
permet à chaque service de retrouver ses données de reprise en quelques secondes et
offre un tableau de bord web pour suivre les factures, les rapports et la synchronisation.

| Équipe         | Usage                                                          |
| -------------- | -------------------------------------------------------------- |
| Compta         | `compta-jour` / `compta-sem` — bilan hebdomadaire & journalier |
| Stocks         | `stock-jour` / `stock-sem` — sorties de stock par référence    |
| Service client | `factures` — factures txt/html par client                      |
| Direction      | Dashboard web (Accueil, Sync), KPI & statut en temps réel      |

---

## Architecture

```text
┌──────────┐    push     ┌────────────────────┐   pull   ┌────────────────┐
│  CLI     │ ─────────▶  │  Django + DRF      │ ◀─────── │  React + Tailwind │
│ Python   │             │  (SQLite, /api)    │          │  4 pages         │
└──────────┘             └────────────────────┘          └───────┬────────┘
       ▲                        ▲                                │
       │    data/*.csv          │    POST /api/sync/receive      │ Clic "Sync"
       └────────────────────────┴────────────────────────────────┘
```

**Documents racine** : [`ARCHITECTURE.md`](ARCHITECTURE.md) (vue en 1 page) · [`STACK.md`](STACK.md) (versions réelles) · [`DOC.md`](DOC.md) (index doc).
Détails : [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) · UML : [`docs/uml/`](docs/uml/) ·
Benchmarks : [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md) · Design System : [`frontend/DESIGN.md`](frontend/DESIGN.md) ·
Exploitation : [`docs/RUNBOOK.md`](docs/RUNBOOK.md) · Déploiement : [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).

---

## Démarrage rapide

Prérequis : **Python 3.13+**, **Node 20+**, `make` (recommandé).

```bash
# 1. Cloner / se placer à la racine (ce dossier)
cd carrechan

# 2. Données d'exemple (CSV déterministe, seed 42 — niveau clean par défaut)
make data

# 3. Tester le CLI (53+ tests unitaires)
make test

# 4. Générer le fichier .env local (gitignored)
bash tools/generate-env.sh

# 5. Lancer le backend (port 8000)
make backend

# 6. Dans un autre terminal — lancer le frontend (port 5173, proxy /api → :8000)
make frontend

# 7. Ouvrir http://localhost:5173 — les données se synchronisent via la page Sync
```

### Installation propre (recommandée au premier lancement)

```bash
make install
```

L'installation editable du CLI (`pip install -e ./cli`) installe la commande `carrechan`.

---

## Configuration .env

Le dépôt génère un fichier `.env` local (jamais commité — gitignored) :

```bash
# Dev (recommandé pour le développement local)
bash tools/generate-env.sh

# Production (debug off, cors off)
DJANGO_ENV=production bash tools/generate-env.sh
```

Ce fichier est lu par `backend/carrechan/settings.py` (priorité : `os.environ` > `.env` > défaut dev).
Voir [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) pour les variables détaillées.

---

## Commandes CLI

Le CLI est livré via `python3 -m carrechan_cli` (ou `carrechan` si `pip install -e ./cli`).

| Commande                                                                                                     | Description                                     |
| ------------------------------------------------------------------------------------------------------------ | ----------------------------------------------- |
| `carrechan gen --file FILE --days N --seed 42 [--level clean\|ragged\|messy] [--delimiter ,\|;\|\\\t\|\\\|]` | Génère un CSV de tickets réaliste (Faker fr_FR) |
| `carrechan compta-jour FILE [--format txt\|json\|html] [--out PATH]`                                         | Bilan comptable journalier                      |
| `carrechan compta-sem DIR [--format ...] [--out PATH]`                                                       | Bilan hebdomadaire (tous les `*.csv`)           |
| `carrechan stock-jour FILE ...`                                                                              | Sorties de stock du jour                        |
| `carrechan stock-sem DIR ...`                                                                                | Sorties de stock hebdomadaires                  |
| `carrechan factures FILE [--format txt\|html\|both] [--out DIR]`                                             | Factures txt/html + `index.json`                |
| `carrechan sync FILE [--backend URL] [--timeout 10]`                                                         | Recalcule + pousse vers le backend              |

**Niveau clean** : jeu propre ordonné, 100 % des lignes valides · **ragged** : cellules vides, dates désordonnées · **messy** : erreurs de format volontaires (dates fausses, heures invalides, quantités négatives…). Voir §6.3 du CDC pour la distinction production (fichier du professeur) vs dev (généré).

**Options utiles** : `--strict` (refuse les lignes invalides) · `--verbose` · `--help`.

---

## API REST

| Méthode | Endpoint                                        | Rôle                                                                                      |
| ------- | ----------------------------------------------- | ----------------------------------------------------------------------------------------- |
| GET     | `/api/health/`                                  | Santé du service + version                                                                |
| GET     | `/api/factures/?day=...&client=&search=&limit=` | Liste des factures (filtrable)                                                            |
| GET     | `/api/factures/{id}/`                           | Détail facture                                                                            |
| GET     | `/api/rapports/?type=compta_jour&limit=50`      | Liste des rapports                                                                        |
| GET     | `/api/sync/status/`                             | État de la sync (`{last_run, total_runs, total_factures, total_rapports, runs: [...]}`)   |
| POST    | `/api/sync/receive/`                            | Idempotent par checksum — payload `{"factures": [...], "rapports": [...], "meta": {...}}` |
| POST    | `/api/sync/trigger/`                            | Lance le CLI en tâche de fond                                                             |

---

## Web — pages & UX

| Page         | Rôle                                                                                                 |
| ------------ | ---------------------------------------------------------------------------------------------------- |
| **Accueil**  | KPI (TTC du jour, factures, rapports, dernière sync), raccourcis, liste courte, liens rapides        |
| **Factures** | Liste filtrante (recherche/jour), pagination **dans l'URL** (`?search=&day=&page=`), détails facture |
| **Rapports** | Bilan compta/stocks jour/sem + chart CSS (filtre `type` en URL)                                      |
| **Sync**     | Pilotage, historique et état de la synchronisation (bouton "Lancer la sync" + détail run)            |

La navigation est **responsive** (sidebar desktop / menu hamburger mobile). La page `/sync`
reflète l'état en temps réel (rafraîchissement automatique toutes les 5 s).

---

## Design System

Implémentation **Tailwind 3 + composants shadcn/ui** (style shadcn, écriture JSX),
inspirée de Stripe (neutre + indigo + Inter + tabulaires). Document complet :
[`frontend/DESIGN.md`](frontend/DESIGN.md).

- **Tokens HSL** (CSS variables) : `primary`, `background`, `muted`, `border`, `ring`…
- **Composants** : `Button` (6 variants × 4 sizes), `Card` (6 sub), `Badge` (7 variants), `Input`, `Skeleton`, `Separator`, `Table` (8 parts)
- **États** : `loading` (Skeleton) · `empty` (EmptyState) · `error` (ErrorNotice) · `status` (StatusBadge)
- **États d'URL** : `useSearchParams` (replace pour recherche, push pour navigation)

---

## Feature sync : workflow

C'est la **fonction phare** — synchronisation CLI → web avec idempotence par checksum.

```text
CLI  ── build ────────────▶  payload (factures + rapports + meta)
     ── POST /receive ────▶  backend upsert par checksum sha256
                           ── SyncRun créé (audit trail)
Frontend — onglet Sync ── GET /status ──▶ affiche :
   - derniers runs, total factures/rapports, derniers détails
   - bouton "Lancer la synchronisation" → POST /trigger → spawn le CLI asynchronement
```

| Aspect         | Décision                                             |
| -------------- | ---------------------------------------------------- |
| Idempotence    | Upsert par `checksum` sha256 — 0 doublon             |
| File d'attente | Aucun (subprocess rapide) — amélioration : Celery/RQ |
| Web → CLI      | Uniquement via `POST /api/sync/trigger/`             |

---

## Tests & vérifications

| Outil                | Commande                                          | Cible           |
| -------------------- | ------------------------------------------------- | --------------- |
| Ruff (lint + format) | `cd cli && ruff check . && ruff format --check .` | zéro erreur     |
| ESLint               | `cd frontend && npm run lint`                     | zéro erreur     |
| Prettier             | `cd frontend && npm run format:check`             | 100 % conforme  |
| mypy                 | `cd cli && python3 -m mypy carrechan_cli`         | 0 erreur        |
| Tests CLI            | `cd cli && python3 -m unittest discover tests`    | ≥ 50/50         |
| Django               | `cd backend && python3 manage.py check`           | 0 erreur        |
| Build                | `cd frontend && npm run build`                    | `dist/` produit |

**CI** (`.github/workflows/ci.yml`) : 3 jobs — CLI (ruff/mypy/unittest), Backend (migrate/check), Frontend (eslint/prettier/build).

---

## Organisation du dépôt

```text
carrechan/                      # racine du projet
├── CAHIER_DES_CHARGES.md       # complété + validé (source unique de vérité)
├── CAHIER_DES_CHARGES.html     # version HTML autonome (générée par tools/md2html.py)
├── STACK.md                    # stack technique réelle (versions + raisons)
├── ARCHITECTURE.md             # vue d'ensemble (1 page) — couches, flux, modules
├── DOC.md                      # index documentation (par rôle)
├── README.md                   # ce fichier
├── auteurs.txt                 # 1 étudiant (G1C / Johan Polsinelli)
├── Makefile                    # make install / data / test / backend / frontend / sync …
├── .env / .env.*               # gitignored (généré par tools/generate-env.sh)
├── docs/
│   ├── ARCHITECTURE.md         # schéma de données + workflow de sync
│   ├── BENCHMARKS.md           # Router v7 + useSearchParams (justification)
│   ├── DEPLOYMENT.md           # variables .env (doc)
│   ├── RUNBOOK.md              # opérations, diagnostic, escalade
│   └── uml/                    # 8 .puml + architecture.svg + README
├── frontend/
│   ├── DESIGN.md               # Design System (tokens HSL + composants)
│   ├── src/lib/utils.js        # cn / money / formatTime
│   ├── src/components/ui/      # Button Card Badge Input Skeleton Table…
│   └── src/pages/              # Accueil / Factures / Rapports / SyncPage
├── tools/
│   ├── md2html.py              # générateur HTML du CDC (stdlib)
│   └── generate-env.sh         # générateur de .env local (bash)
├── cli/
│   ├── carrechan_cli/          # package Python
│   │   ├── cli.py              # argparse + sous-commandes + `gen` enrichi
│   │   ├── parser.py           # lecture CSV robuste (RFC 4180 + auto-détection)
│   │   ├── sample_data.py      # générateur multi-niveaux (Faker fr_FR)
│   │   └── ...                 # reports, factures, sync, html_report
│   └── tests/                  # 50+ tests (unittest) — parser, generator, reports…
├── backend/
│   ├── carrechan/settings.py   # .env chargé + fallbacks
│   └── carrechan_api/models.py # Facture/Rapport/SyncRun + Client/Produit/Caissier/
│                               # FactureLigne/Stock/MouvementStock/JournalComptable
├── frontend/                   # React 18 + Vite + Tailwind (+ shadcn/ui)
├── data/
│   └── exemple.csv             # données d'exemple (généré — level clean par défaut)
├── output/                     # artefacts — générés, non commités
└── .github/workflows/ci.yml
```

---

## Livrables (conformité consignes)

| Consignes                                                           | État        | Commentaire                               |
| ------------------------------------------------------------------- | ----------- | ----------------------------------------- |
| ZIP contenant le projet git-tracked (code, docs, HTML, .env exclut) | ✅          | `make zip` (~0,2 Mo, cible ≤ 10 Mo)       |
| README à la racine                                                  | ✅          | Ce fichier                                |
| HTML du CDC déposé sur le serveur IUT                               | ✅ (source) | `CAHIER_DES_CHARGES.html`                 |
| `auteurs.txt` à la racine                                           | ✅          | Johan Polsinelli (G1C)                    |
| Site web avec index + ≥ 3 autres pages                              | ✅          | Accueil, Factures, Rapports, Sync         |
| Responsive PC + smartphone                                          | ✅          | Tailwind responsive                       |
| No JS dans les HTML statiques                                       | ✅          | CDC HTML généré par stdlib (aucun JS)     |
| Taille ZIP ≤ 100 Mo                                                 | ✅          | ~0,2 Mo (cible ≤ 10 Mo)                   |
| Pre-commit + CI                                                     | ✅          | ruff / ESLint / Prettier / GitHub Actions |

---

## Hypothèses d'utilisation

- **Lecture seule** pour les équipes : la base est en reprise, pas de réécriture des tickets d'origine.
- **API ouverte** (AllowAny) — uniquement pour la dev/l'exercice. Authentification à renforcer en production (voir CDC §5.14).
- **Données d'exemple** uniquement — `exemple.csv` est généré et reproductible, aucune donnée réelle n'est utilisée. Le fichier `Gxy-z.csv` du professeur reste en production (lecture seule).
- **CI locale non exécutée** (pas de serveur CI) : les 3 jobs ci-dessus s'exécutent sur push, pas en sandbox.
