# Compte rendu — E.Carrechan

> **Groupe G1C · Johan Polsinelli · TD R101 · Session 24 h**
> Rendu final du projet : Reprise temporaire des opérations après la panne de la base de données.

---

## 1. Synthèse

Le projet **E.Carrechan** permet de **reconstruire, en quelques secondes**, les bilans comptables et sorties de stock, les factures et la vue consolidée des équipes, à partir des seuls fichiers journaliers de tickets de caisse. L'architecture à trois couches (CLI Python · Django/DRF + SQLite · React 18 + Router v7 + Tailwind + shadcn/ui) a été entièrement réalisée et validée.

**Verdict** : ✅ Livrable fonctionnel, ≥ 50 tests unitaires verts, linters propres, CI GitHub Actions configurée, ZIP prêt au dépot.

---

## 2. Réalisations

### 2.1 CLI (Python 3.13)

- ✅ **Générateur de données** — `carrechan gen --file … --days N --seed 42 --level clean|ragged|messy --delimiter ,|;|\t|\|` (Faker fr_FR, déterministe) ;
- ✅ **Parser CSV robuste** — auto-détection du séparateur, BOM tolerated, RFC 4180 quoting, validation date/heure/quantité/prix/TTC (≥ 30 tests) ;
- ✅ **compta-jour / compta-sem** — totaux HT/TTC par catégorie, top références ;
- ✅ **stock-jour / stock-sem** — sorties de stock par référence ;
- ✅ **factures** — txt + html + index.json + checksum sha256 ;
- ✅ **sync** — push HTTP vers le backend (idempotent) ;
- ✅ **53 tests unitaires** (unittest) — parser, generator, reports, factures, sync.

### 2.2 Backend (Django 6 + DRF)

- ✅ **ORM étendu** — `Facture`, `Rapport`, `SyncRun` + `Client`, `Produit`, `FactureLigne`, `Caissier`, `Stock`, `MouvementStock`, `JournalComptable` ;
- ✅ **API REST** — health, factures (filtre/pagination), rapports, sync status, sync receive (idempotent), sync trigger (subprocess) ;
- ✅ **.env chargé** — `tools/generate-env.sh` produit `.env` gitignored (chmod 600) ; priorité os.environ > .env > défaut ;
- ✅ **Idempotence** — upsert par checksum sha256 (prévu pour production).

### 2.3 Frontend (React 18 + Vite 5 + Router v7 + Tailwind 3)

- ✅ **Design system shadcn/ui** — tokens HSL, `Button` (6 variantes × 4 sizes), `Card` (6 sub), `Badge` (7 variants), `Input`, `Skeleton`, `Table` (8 parts), `EmptyState`, `ErrorNotice`, `PageHeader`, `KpiCard`, `StatusBadge`, `BarChart` ;
- ✅ **4 pages** — Accueil (KPI), Factures (recherche + pagination en URL), Rapports (filtré par type en URL + chart), Sync (historique + trigger + KPI) ;
- ✅ **URL-state** — `useSearchParams` natif, `replace` pour recherche, `push` pour navigation, pagination reset à filtre ;
- ✅ **HashRouter** — SPA statique sans fallback serveur (IUT server) ;
- ✅ **Responsive** — sidebar desktop / hamburger mobile ;
- ✅ **CI** — build, lint, format.

### 2.4 Documentation et livrables

- ✅ `CAHIER_DES_CHARGES.md` + HTML autonome (généré par `tools/md2html.py`) ;
- ✅ `README.md` complet ;
- ✅ `docs/ARCHITECTURE.md` (pipeline + ORM + Router) ;
- ✅ `docs/BENCHMARKS.md` (Router v7 vs TanStack Router + useSearchParams vs nuqs) ;
- ✅ `docs/DEPLOYMENT.md` (.env vars, déploiement) ;
- ✅ `docs/uml/` — 8 diagrammes PlantUML (architecture, séquence sync, ERD, composants, déploiement, activité sync, classe, séquence validation) + architecture.svg ;
- ✅ `frontend/DESIGN.md` (tokens HSL + composants + DA) ;
- ✅ `auteurs.txt` (Johan Polsinelli — G1C) ;
- ✅ `Makefile` (install, data, test, lint, mypy, migrate, backend, frontend, sync, build, clean) ;
- ✅ `.env` gitignored ;
- ✅ CI GitHub Actions (lint + test + build).

---

## 3. Vérifications effectuées

| Vérification                              | Résultat                        |
| ----------------------------------------- | ------------------------------- |
| `python -m unittest discover cli/tests`   | ✅ 53/53                        |
| `ruff check cli/` + `ruff format --check` | ✅ 0 erreur                     |
| `python3 -m mypy cli/carrechan_cli`       | ✅ 0 issue                      |
| `python3 backend/manage.py check`         | ✅ 0 erreur                     |
| `python3 backend/manage.py migrate`       | ✅ toutes migrations appliquées |
| `curl /api/health/`                       | ✅ `{"status":"ok"}`            |
| `npm run build` (frontend)                | ✅ dist/ produit                |
| `npm run lint` (frontend)                 | ✅ 0 erreur                     |
| `npm run format:check` (frontend)         | ✅ 100 % conforme               |

---

## 4. Risques / ouvertures

| Sujet                               | Statut                                                               |
| ----------------------------------- | -------------------------------------------------------------------- |
| Auth web (AllowAny)                 | Ouvert — à renforcer en production                                   |
| Authentification admin              | Non réalisée (hors périmètre)                                        |
| Production déployée                 | Hors périmètre (documentation seulement)                             |
| Déroulement réel (nginx + Gunicorn) | Documenté (`docs/DEPLOYMENT.md` + `05-deployment.puml`)              |
| ORM étendu utilisé en prod          | Tables créées par migration ; utilisation web incomplète (CDC §5.11) |

---

## 5. Livrables déposés

1. `carrechan-v1.0.0.zip` — l'arborescence git-tracked complète (code, docs, HTML, tests — ~0,2 Mo, ≤ 100 Mo) ;
2. `CAHIER_DES_CHARGES.html` — CDC autonome (sans JS) — prêt au dépôt ;
3. `COMPTE_RENDU.html` — compte rendu HTML autonome (sans JS) — prêt au dépôt ;
4. `auteurs.txt` — G1C / Johan Polsinelli ;
5. `frontend/dist/` — SPA buildable statiquement ;
6. `docs/uml/architecture.svg` — architecture statique.

---

_Document de compte rendu · rédigé le 2026-12-12 · auteur : Johan Polsinelli_
