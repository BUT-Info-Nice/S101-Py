# Cahier des charges — Reprise E.Carrechan

> **Projet** : Reprise temporaire des opérations (compta, stocks, clients) après la panne de la base de données de la grande surface « E.Carrechan »
> **Stack cible** : Django + DRF (API) + React 18/Router v7 + Tailwind 3 + shadcn/ui (web) — Python CLI (traitement)
> **Équipe** : 1 étudiant · Johan Polsinelli · Session TD R101 · Autonomie 24 h
> **Version** : 2.0 · **Statut** : Document de cadrage — validé
> **Date** : 2026-12-12

---

## Sommaire

1. [Description de l'état actuel](#1-description-de-létat-actuel)
2. [Objectifs du projet et bénéfices](#2-objectifs-du-projet-et-bénéfices)
3. [Périmètre](#3-périmètre)
4. [Spécifications fonctionnelles](#4-spécifications-fonctionnelles)
5. [Spécifications techniques](#5-spécifications-techniques)
6. [Ressources](#6-ressources)
7. [Délais et gouvernance](#7-délais-et-gouvernance)
8. [Budget et coûts](#8-budget-et-coûts)
9. [Critères d'évaluation et validation](#9-critères-dévaluation-et-validation)
10. [Risques et mesures d'atténuation](#10-risques-et-mesures-dattenuation)
11. [Annexes](#11-annexes)

---

## 1. Description de l'état actuel

La grande surface **E.Carrechan** a été touchée, le **jour J** (panne), par la perte du
serveur de base de données central. Aucune donnée métier (comptes, stocks, clients,
personnels) n'est actuellement joignable ; il ne reste que des **fichiers journaliers de
tickets de caisse** (un fichier CSV par journée, au format `datums_xx-z.csv`).

Cette panne a pour conséquences immédiates :

- **Comptabilité** ne sait pas clôturer la journée : pas de bilan comptable journalier ni
  hebdomadaire ;
- **Gestion des stocks** ne connaît plus les quantités retirées : plus de sorties de
  stock journalier ni hebdomadaire ;
- **Service client** ne peut plus émettre de factures ;
- **Gestion des personnels / responsable logistique** ne dispose plus d'une vue consolidée
  des encaissements.

Aujourd'hui, les équipes travaillent à la main (calculs à la calculatrice, factures
manuscrites) et la panne s'étire : ce processus est **fragile**, **chronophage** et
**coûteux**. Il faut rétablir une image **fiable** des opérations métier à partir des
fichiers journaliers, **le plus vite possible**, tout en offrant à chaque service une
interface de consultation (et de contrôle) simple à utiliser.

Le système retenu pour la reprise est une **architecture à 3 couches** :

- un **CLI (Python) `carrechan`** qui lit les CSV de tickets, génère les factures/rapports
  et pousse vers le backend ;
- un **backend (Django ORM + Django REST Framework)** qui stocke et sert les factures,
  rapports, syncs et **les autres champs du métier** (clients, produits, caissières,
  stocks, journaux comptables) via une API REST ;
- une **interface web (React 18 + React Router v7 + Tailwind + shadcn/ui)** qui consomme
  l'API, pilote la synchronisation et présente le tableau de bord des différentes équipes
  (compta, stocks, client, sync).

C'est ce qu'on appelle la **feature « sync »** : les factures/rapports générés par le CLI
sont poussés (push) vers le backend, accumulés, structurés et exposés au web ; le web
permet également de **déclencher**, de **suivre et de vérifier** cette synchronisation.

---

## 2. Objectifs du projet et bénéfices

### 2.1. Objectif principal

Restaurer, **en 24 heures**, une capacité de lecture et de suivi des opérations
journaliers de la grande surface **à partir des seuls fichiers de tickets** et fournir à
toute l'organisation un tableau de bord réactif et ergonomique, sans risque de perte de
données.

### 2.2. Objectifs mesurables

| #      | Objectif                               | Indicateur de succès                                                                                                        | Cible                 |
| ------ | -------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- | --------------------- |
| OBJ-01 | Restaurer le bilan comptable           | Le CLI génère un bilan par jour et par semaine à partir d'un CSV en **< 2 s** sur 5 000 lignes                              | 100 % des CSV         |
| OBJ-02 | Restaurer les sorties de stock         | Sortie de stock journalier/hebdomadaire avec **quantités par référence** et **totaux HT/TTC**                               | 100 % des CSV         |
| OBJ-03 | Rétablir la facturation                | Chaque CSV produit des factures `txt` **et** `html`, idempotentes par checksum                                              | 100 % des CSV         |
| OBJ-04 | Synchroniser CLI → web                 | Les factures/rapports partagent un **checksum sha256** et un horodatage ; rechargement idempotent                           | 0 doublon             |
| OBJ-05 | Tableau de bord web (DA haut de gamme) | 4 pages rendant les KPI (conversion TTC, factures, rapports, sync) + filtrage/recherche/pagination dans l'URL               | Erreurs visibles = 0  |
| OBJ-06 | Expérience utilisateur                 | CLI ergonomique (argparse), UX web responsive + shadcn/ui (Stripe-like)                                                     | Validation humaine    |
| OBJ-07 | Code et documentation                  | Linters, tests (≥ 50) et vérificateurs automatiques — Prettier, ESLint, Ruff, mypy, unittest, pre-commit, CI GitHub Actions | 100 %                 |
| OBJ-08 | Générateur de données realiste         | Faker multi-niveaux (clean/ragged/messy) fr_FR déterministe, 4 séparateurs supportés                                        | Reproductible seed=42 |
| OBJ-09 | Parser bulletproof                     | RFC 4180 + auto-détection + mode tolérant/strict — ≥ 30 tests verts                                                         | 100 %                 |
| OBJ-10 | ORM partagé                            | Django ORM : Facture, Rapport, SyncRun + Client, Produit, FactureLigne, Caissier, Stock, MouvementStock, JournalComptable   | 100 % appliqué        |

### 2.3. Bénéfices espérés

- **Réduction du temps de travail manuel** pour 3 équipes (compta, stocks, service client) — les chiffres sont générés et synchronisés en quelques secondes ;
- **Traçabilité et fiabilité** : un checksum anti-falsification et un journal de synchronisation (`SyncRun`) sur chaque envoi ;
- **Renaissance de la confiance** : la panne devient un prétexte technique documenté et reproductible, et non un goulot d'étranglement ;
- **Base d'apprentissage** : un projet cadré qui met en pratique Python CLI, Django/DRF, React/Router v7, shadcn/ui, l'automatisation des vérifications et le sens de l'UX.

---

## 3. Périmètre

### 3.1. Périmètre inclus

| Domaine                | Livré                                                                                                                                                                                                                                                    |
| ---------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CLI Python `carrechan` | ✅ Générateur de données multi-niveaux (Faker fr_FR) · Parser CSV robuste (RFC 4180, auto-détection) · bilan compta jour/sem · sorties de stock jour/sem · factures (txt + html) · **sync HTTP vers le backend**                                         |
| Backend Django + DRF   | ✅ API REST (health, factures, rapports, sync) · SQLite (+ JSON) · endpoints sync/receive · trigger subprocess · **ORM étendu** (Client, Produit, FactureLigne, Caissier, Stock, MouvementStock, JournalComptable)                                       |
| Frontend React 18      | ✅ 4 pages (Accueil, Factures, Rapports, Sync) · shadcn/ui + Tailwind · filter/search/pagination dans l'URL (useSearchParams) · responsive                                                                                                               |
| Qualité/Outils         | ✅ Ruff, ESLint, Prettier, mypy, unittest (53+), pre-commit, GitHub Actions, Makefile, `pyproject.toml`                                                                                                                                                  |
| Documentation          | ✅ `README.md`, `ARCHITECTURE.md`, `STACK.md`, `DOC.md`, `CAHIER_DES_CHARGES.md/.html`, `COMPTE_RENDU.md/.html`, `docs/ARCHITECTURE.md`, `docs/BENCHMARKS.md`, `docs/DEPLOYMENT.md`, `docs/RUNBOOK.md`, `docs/uml/`, `frontend/DESIGN.md`, `auteurs.txt` |
| Environnement          | ✅ `tools/generate-env.sh` pour la génération de `.env` local (dev/prod)                                                                                                                                                                                 |

### 3.2. Périmètre exclu (hors périmètre)

- Le **rétablissement effectif** de la base de données centralisée (non dans notre périmètre) ;
- L'**authentification utilisateurs web** (la validation est simplifiée à une API sans contrôle d'accès, à renforcer en amélioration) ;
- Le **facturation en ligne** pleinement fonctionnel (on ne réalise qu'une édition de factures au format fichier) ;
- Toute connexion à un système de caisse externe ;
- Le **déploiement production** (nginx + Gunicorn) — documenter brièvement en (§5.12), pas appliquer.

### 3.3. Hypothèses et constats

- Les fichiers de tickets CSV (`data/*.csv`) existent et respectent le schéma cible (§5.5) ;
- Le serveur web est un **dev local** (SQLite, `manage.py runserver`) ; la production est volontairement hors périmètre ;
- **Équipe = 1 personne (Johan Polsinelli)** — tous les livrables sont à son nom ; aucun autre étudiant n'est nommé ;
- Les fichiers du professeur (`data/Gxy-z.csv`) sont **fournis**, pas générés (cf. §6.3).

### 3.4. Contraintes

- **24 h** d'autonomie ;
- **Aucun JavaScript public** dans le rapport HTML (le rapport HTML est généré par `tools/md2html.py`) ;
- **Taille du site ≤ 100 Mo** (cible ≤ 10 Mo) ;
- **Pas d'autres rendus** que le ZIP + l'HTML déposé sur le serveur (voir §11).

---

## 4. Spécifications fonctionnelles

Chaque SF-xx correspond à un livrable testable. Les commandes utilisent la forme `carrechan …` après `pip install -e ./cli`.

### 4.1. SF-01 — Génération de données d'exemple

**Commande** : `carrechan gen --file data/exemple.csv --days 5 --seed 42 [--level clean|ragged|messy] [--delimiter ,|;|\\t|\\|]`

- **Génération déterministe** (même seed → mêmes données bit-à-bit) ;
- **Locale fr_FR** (Faker `fr_FR`) — noms de pays/villes/entreprises cohérents pour un déploiement français ;
- **3 niveaux de "santé" des données** :
  - `clean` — jeu propre, ordonné, complet (production saine) ;
  - `ragged` — cellules vides, lignes vides, dates désordonnées (cas bord réel) ;
  - `messy` — erreurs de format volontairement dupliquées (dates fausses comme `2026-02-31`,
    heures invalides `25:99`, quantités négatives, TTC non numériques, doublons, espaces
    autour des champs) ;
- **Séparateur auto-détectable** (`,` `;` `\t` `|`) — le parseur auto-détecte si non précisé ;
- **4 séparateurs supportés** et 1 seul jeu de configuration (`--days`, `--seed`, `--start`, `--rows-per-day`).

**Sortie** : fichier CSV fictif UTF-8, déterministe, schéma §5.5.

**Garantie** : `carrechan gen` n'écrit jamais l'en-tête si le fichier existe — le comportement par défaut est de **re-générer** et écraser (idempotente).

### 4.2. SF-02 — Lecture et validation des tickets

- **Commande** : interne (`parser.py`) — importé par les autres SF.
- **Entrée** : path CSV — UTF-8, BOM tolerated, séparateur auto-détecté (`,` `;` `\t` `|`).
- **Sortie** : liste de `Ticket` (date, heure, caissier, client, référence, désignation, catégorie, quantité, prix HT, TVA, montant TTC) + liste de `ValidationIssue` (ligne, champ, message).
- **Validations détaillées** :
  - `date` strict `YYYY-MM-DD` + parsing réel via `datetime.date.fromisoformat` (rejette `2026-02-31`) ;
  - `heure` regex `([01]\d|2[0-3]):[0-5]\d` ;
  - `quantite` entier > 0 ;
  - `prix_unitaire` float ≥ 0 ;
  - `montant_ttc` float > 0 ;
  - **Cohérence TTC** : le CLI recalcule `quantite × prix × 1.2` et **signale** toute divergence > 0.05 € ;
  - **Lignes vides ignorées** silencieusement ;
  - **Lignes ragées** (cellules manquantes / extra en trop) signalées sans bloquer ;
  - **Mode tolérant** par défaut (continue + logs), **mode strict** si `--strict` → `CsvParseError` ;
  - **En-tête manquant** (colonnes requises) → `CsvParseError` immédiatement.

### 4.3. SF-03 — Bilan comptable journalier (compta-jour)

- **Commande** : `carrechan compta-jour FILE [--format txt|json|html] [--out PATH]`
- **Sortie** : total HT, total TTC, nombre de tickets, nombre de lignes, ventilation par catégorie (quantité, HT, TTC), top-5 références, horodatage.

### 4.4. SF-04 — Bilan comptable hebdomadaire (compta-sem)

- **Commande** : `carrechan compta-sem DIR [--format ...]`
- **Sortie** : agrégation par **semaine ISO** : nombre de jours, total TTC, ticket moyen par jour, top catégories.

### 4.5. SF-05 — Sorties de stock (stock-jour / stock-sem)

- **Commande** : `carrechan stock-jour FILE` · `carrechan stock-sem DIR`
- **Sortie** : liste par référence (désignation, catégorie) : **quantité vendue**, total HT/TTC ; vue hebdo par semaine.

### 4.6. SF-06 — Génération de factures (txt + html)

- **Commande** : `carrechan factures FILE [--format txt|html|both] --out output/factures/`
- **Sortie** : par **client et par jour** : numéro, date, lignes, sous-total HT, TVA, total TTC ; fichier `.txt` et `.html` + index JSON + **checksum sha256** anti-doublon pour la sync ;
- **Garantie** : re-génération de la même CSV → **idempotence** (checksums identiques).

### 4.7. SF-07 — Synchronisation web (feature phare)

**Commande** : `carrechan sync FILE [--backend http://127.0.0.1:8000] [--timeout 10]`

- **Pipeline** : lecture CSV → recalcul factures + rapports → `POST /api/sync/receive/` → enregistrement des `SyncRun` et des objets par checksum ;
- **Web** :
  - page **Sync** : état (nombre de Runs, dernier succès, dernier échec, total factures/rapports), bouton « Lancer la sync » (`POST /api/sync/trigger/`) ;
  - page **Factures** : liste filtrante, recherche, pagination — état dans l'URL (`?search=&day=&page=`) ;
  - page **Rapports** : chart CSS des totaux par période — filtre `type` en URL ;
  - page **Accueil** : KPI temps réel (TTC aujourd'hui, factures, sync status) ;
- **Sécurité** : endpoint idempotent (checksum) — jamais de doublon ; aucun secret exposé dans l'UI.

### 4.8. SF-08 — Logging et traçabilité

- Chemin par défaut `output/logs/` (fichier `run-YYYYMMDD-HHMMSS.log` + `sync-*.log`) ;
- Chaque commande écrit un log horodaté (stdout + fichier) ;
- L'endpoint web `/api/health/` renvoie le statut du service (uptime, version).

### 4.9. SF-09 — Qualité & vérifications

- **Tests** : `python -m unittest discover cli/tests` — parsing, agrégations, idempotence, checksum, **générateur multi-niveaux**, **parser RFC 4180** (≥ 50 tests au total) ;
- **Linters** : Ruff (Python) + ESLint + Prettier + mypy + ruff format ;
- **pre-commit** : ruff, prettier, end-of-file-fixer, trailing-whitespace, check-added-large-files ;
- **CI** : GitHub Actions (3 jobs : `lint`, `test`, `build`).

### 4.10. SF-10 — Design system shadcn/ui

- **Composants** : `Button`/`Card`/`Badge`/`Input`/`Skeleton`/`Separator`/`Table` + tokens HSL (OKLCH-like) — écriture JSX (shadcn convention, style conservé) ;
- **Theme** : neutre `#f8fafc` + accent indigo `#533afd` + spacing 4px + radius 6px + Inter/system-ui ;
- **Etats** : `loading` (Skeleton), `empty` (EmptyState), `error` (ErrorNotice), `status` (StatusBadge), `pages` (React Router v7) ;
- **Document** : `frontend/DESIGN.md` — tout token, tout composant, référence Stripe/Linear/Vercel.

### 4.11. SF-11 — Configuration .env

- **Commande** : `tools/generate-env.sh` (dev par défaut ; branche `production` si `DJANGO_ENV=production`) ;
- **Contenu** : `DJANGO_SECRET_KEY` (aléatoire, non commitée), `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_DB_NAME`, `CORS_ALLOW_ALL_ORIGINS`, `VITE_API_BASE_URL`, `LOG_LEVEL` ;
- **Sécurité** : file `chmod 600`, ajoutée à `.gitignore`, jamais commitée ;
- **Usage** : `tools/generate-env.sh` → `.env` lu par `backend/carrechan/settings.py` (fallbacks `CARRECHAN_*` env vars).

### 4.12. SF-12 — Router & state URL

- **Router** : React Router v7 (library mode) + **HashRouter** (SPA statique, pas de fallback serveur) ;
- **State URL** : `useSearchParams` (replace pour recherche, push pour navigation) —
  pas de `useSearchParams` plus nuqs (cf. §5.10 benchmark) ;
- **Pages** : `/` (Accueil), `/factures` (`?search=&day=&page=`), `/rapports` (`?type=`), `/sync`.

### 4.13. SF-13 — UML diagrams

- **Format** : sources `.puml` (PlantUML) dans `docs/uml/` ;
- **8 diagrammes** : architecture, séquence sync, ER/class, components, deployment, activity sync, classes CLI, séquence validation ;
- **Architecture SVG statique** dans `docs/uml/architecture.svg` ;
- **README** dans `docs/uml/README.md` indiquant comment re-rendre.

---

## 5. Spécifications techniques

### 5.1. Architecture cible

```text
┌─────────────────────────────┐      ┌──────────────────────────────────┐      ┌────────────────────────┐
│  data/*.csv (tickets)       │      │  Django + DRF (backend)          │      │  React 18 SPA          │
│  (Gxy-z.csv pro / gen dev)  │      │  (port 8000)                     │      │  (port 5173)           │
└──────────────┬──────────────┘      │  SQLite (ORM étendu)             │      │  Router v7            │
               │                      │  Facture · Rapport · SyncRun   │  pull  │  shadcn/ui            │
               ▼                      │  Client · Produit ·            │◀──────│  useSearchParams      │
┌─────────────────────────────┐  push  │  Caissier · Stock ·            │──────▶│  KPI + chart          │
│  CLI Python (carrechan)     │───────▶│  MouvementStock ·               │      │  4 pages              │
│  gen · parser · compta ·    │        │  JournalComptable               │      │                       │
│  stock · factures · sync    │        │  /api/health/ · /factures/    │      │                       │
└─────────────────────────────┘        │  /rapports/ · /sync/trigger/   │      └────────────┬───────────┘
                                      │  /sync/status/ · /sync/receive/│                  │
                                      └────────────┬───────────────────┘                  │
                                      logs: output/logs/                                  │
                                      CLI ↔ web : feature phare                           │
```

### 5.2. Stockage

- **Backend** : SQLite (défaut) — tables `fact_facture`, `rapport`, `sync_run`, `client`, `produit`, `facture_ligne`, `caissier`, `stock`, `mouvement_stock`, `journal_comptable` (voir §5.4). Migration Postgres/MySQL par simple modification de `DATABASES`.
- **CLI** : écrit dans `output/` (factures `.txt/.html`, bilans, logs).
- **Données d'entrée** : `data/*.csv` (fournies par le professeur — `Gxy-z.csv` — ou générées via SF-01).

### 5.3. Stack détaillée

| Composant | Technologie                                                                     | Version   | Raison                                                 |
| --------- | ------------------------------------------------------------------------------- | --------- | ------------------------------------------------------ |
| CLI       | Python 3.13 + argparse + stdlib (csv, hashlib, urllib) + Faker + supacsv (opt.) | 3.13      | Léger, offline-friendly, Faker pour données réalistes  |
| Backend   | Django + Django REST Framework                                                  | 5.x / 6.x | Production-grade, ORM étendu, CRUD REST idempotent     |
| Web       | React 18 + Vite 5 + Tailwind 3 + shadcn/ui-style                                | —         | Écosystème standard, responsive, DA professionane      |
| Router    | React Router v7 (library mode, HashRouter)                                      | 7.18      | Standard, zéro config serveur, hash mode pour statique |
| State URL | useSearchParams natif                                                           | —         | Zéro dépendance, convention replace/push               |
| Qualité   | Ruff, ESLint, Prettier, mypy, pre-commit                                        | —         | Automatisation, zéro erreur à la livraison             |
| CI        | GitHub Actions                                                                  | —         | lint + test + build à chaque push                      |

### 5.4. Schéma de données (backend, ORM étendu)

Tables existantes (conservées) :

| Table          | Colonnes                                                                                                                                                |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `fact_facture` | `id, numero, date, client, lignes (JSON), sous_total_ht, tva, total_ttc, source_file, checksum, created_at, synced_at` — `numero` et `checksum` uniques |
| `rapport`      | `id, type (compta_jour \| compta_sem \| stock_jour \| stock_sem), titre, periode, payload (JSON), source_file, checksum, created_at`                    |
| `sync_run`     | `id, started_at, finished_at, status (started\|success\|error), source, items_envoyes, message, details (JSON)`                                         |

Tables étendues (CDC §5.11) :

| Table               | Colonnes                                                                                                                     | Usage                                            |
| ------------------- | ---------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------ |
| `client`            | `id, code (UNIQUE), raison_sociale, email, telephone, adresse, code_postal, ville, pays, actif, created_at`                  | Référence clients, facturation, compta           |
| `produit`           | `id, reference (UNIQUE), designation, categorie, prix_ht, unit_id, actif, created_at`                                        | Catalogue produits, stocks                       |
| `facture_ligne`     | `id, facture (FK → Facture), produit (FK → Produit nullable), reference, designation, categorie, quantite, prix_unitaire_ht` | Lines de factures (réutilisable)                 |
| `caissier`          | `id, nom (UNIQUE), poste, actif, created_at`                                                                                 | Fiches personnels                                |
| `stock`             | `id, produit (FK), emplacement, quantite, seuil_alerte, updated_at`                                                          | Stock par produit/emplacement (UNIQUE par pairs) |
| `mouvement_stock`   | `id, produit (FK), type (entree\|sortie\|ajustement), quantite, date, motif, reference, created_at`                          | Journal mouvements de stock                      |
| `journal_comptable` | `id, date, type (vente\|achat\|ajustement\|avoir), libelle, categorie, debit, credit, reference, created_at`                 | Compte de résultat, réconciliation               |

Voir note : chaque table a un `checksum` ou FK unique (idempotence + référentialité).

### 5.5. Schéma d'entrée CSV (tickets)

Fichier `.csv` UTF-8, **en-tête obligatoire**, **délimiteur `,` `;` `\t` ou `|`** (auto-détecté) :

```csv
date,heure,caissier,client,reference,designation,categorie,quantite,prix_unitaire,montant_ttc
2026-12-01,08:12,A. Martin,Client-12,ART-001,Lait 1L,Alimentation,3,1.20,4.32
2026-12-01,08:14,A. Martin,Client-12,ART-002,Porridge,Alimentation,2,2.50,5.00
```

Validations (cf. SF-02) :

- `date` : `YYYY-MM-DD` (date réelle — `2026-02-31` est rejetée) ; `heure` : `HH:MM` réel ;
- `quantite` > 0 ; `prix_unitaire` ≥ 0 ; `montant_ttc` ≈ `quantité × prix × 1.2` (tolérance 0.05 €) ;
- `categorie`, `reference`, `designation`, `client`, `caissier` : non vides (champs manquants signalés sans bloquer — mode tolérant).

> Le schéma d'origine `Gxy-z.csv` est **toléralement interprété** : le CLI ne bloque pas la livraison même si quelques lignes sont mal formées, mais il consigne exactement les lignes rejetées dans le log.

### 5.5 bis. Norme appliquée : RFC 4180

Le parser suit la [**RFC 4180 — Common Format and MIME Type for CSV Files**](https://www.rfc-editor.org/rfc/rfc4180.html) + contraintes spécifiques E.Carrechan :

- Encodage UTF-8 avec BOM tolerated (`utf-8-sig`) ;
- Délimiteur détecté par comptage (`,` `;` `\t` `|`) ;
- Champs entre guillemets : `"..."` — guillemets doublés → `""` ;
- **Champs entre guillemets** avec virgule/saut de ligne/séparateur interne : valeurs brutes préservées ;
- **Lignes vides ignorées** silencieusement (caractère vide en toute colonne) ;
- **Injections en trop/insuffisance** (ragged) : signalées par `ValidationIssue("rangée ...")` ;
- Mode strict → `CsvParseError`.

Tests — cf. §5.7.

### 5.6. API REST — endpoints

| Méthode | Endpoint              | Rôle                                                                                   |
| ------- | --------------------- | -------------------------------------------------------------------------------------- |
| GET     | `/api/health/`        | Statut du service et du CLI (uptime, version)                                          |
| GET     | `/api/factures/`      | Liste paginée, filtre `?day=YYYY-MM-DD`, `?client=`, `?search=`, `?limit=`, `?offset=` |
| GET     | `/api/factures/{id}/` | Détail facture (lignes, totaux, checksum)                                              |
| GET     | `/api/rapports/`      | Liste des rapports (`?type=compta_jour`, `?limit=`)                                    |
| GET     | `/api/sync/status/`   | `{last_run, total_runs, total_factures, total_rapports, runs: []}`                     |
| POST    | `/api/sync/receive/`  | Payload `{"factures": [...], "rapports": [...]}` — upsert par checksum                 |
| POST    | `/api/sync/trigger/`  | Lance `carrechan sync data/<file>` asynchrone (subprocess)                             |

**Notes d'extension** : les endpoints `/api/clients/`, `/api/produits/`, `/api/caissieres/` n'existent pas (hors périmètre du web actuel) ; les modèles existent dans l'ORM pour réutilisation (§5.11).

### 5.7. Sécurité & robustesse

- **Aucun secret dans le dépôt** (aucune clé API, aucun token) — le `.env` local est **gitignored** ;
- **Idempotence** : les objets sont uniques par `checksum` → ré-envoi bénin ;
- **Validation stricte** des payloads côté API (DRF serializers) ;
- **Logging** côté web (console) + côté CLI (`output/logs/`) ;
- **Parser RFC 4180** — auto-détection + tolérant + strict ;
- **Health endpoint** pour le monitoring (uptime, version, time).

### 5.8. Non-fonctionnalités

- **Performance** : CLI < 2 s sur 5 000 lignes (testée sur 10 000 lignes dans `test_parser_official.py`) ;
- **Scalabilité** : le backend sert au moins 3 équipes sans dégradation apparente ;
- **Disponibilité** : la doc web accessible sans accès internet (bundle local).

### 5.9. .env — configuration locale (SF-11)

- **Commande** : `tools/generate-env.sh [output]` — génère `.env` à la racine du projet ;
- **Dev par défaut** (development) : `DJANGO_SECRET_KEY=<random-hex>`, `DJANGO_DEBUG=true`, `CORS_ALLOW_ALL_ORIGINS=true`, `VITE_API_BASE_URL=http://127.0.0.1:8000/api` ;
- **Production** : `DJANGO_ENV=production tools/generate-env.sh` → `DJANGO_DEBUG=false`, `CORS_ALLOW_ALL_ORIGINS=false`, `CORS_ALLOWED_ORIGINS=<prod-domain>` ;
- **Usage** : le backend lit `.env` au chargement (priorité : `os.environ` > `.env` > défaut dev) ; le frontend lit `VITE_API_BASE_URL` (en production, doit être un reverse-proxy du bon nom de domaine) ;
- **Sécurité** : `chmod 600`, `.gitignore`, aucun ancien secret dans git.

### 5.10. Router & URL-state (SF-12)

- **Router** : React Router v7, library mode (pas de file routing), **HashRouter** (static SPA, pas de fallback serveur) ;
- **URL comme source de vérité** : `useSearchParams` natif ; convention :
  - `search`, `type` → `replace: true` (état éphémère, ne pollue pas l'historique) ;
  - `page`, `day`, `type` → push (navigation réelle, cliquable) ;
  - **pagination reset** à 1 lors de filtration ;
  - **défauts omnis dans l'URL** (`?search=` sans valeur est supprimé) ;
- **Benchmarks** : cf. [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md) — choix React Router v7 (vs TanStack Router v1.168) et `useSearchParams` (vs nuqs, vs use-query-params).

### 5.11. ORM partagé — SQL/ORM pour les autres champs (SF-13)

Le CDC §5.4 liste les tables étendues. Leurs usages métier :

| Table                      | Usage                                                                                                    |
| -------------------------- | -------------------------------------------------------------------------------------------------------- |
| `Client`                   | Référence pour facturation, compta, stock — lié au JSON `client` du ticket via chargement                |
| `Produit`                  | Référence à la table des références (ART-001…) — stock par produit via `Stock`                           |
| `FactureLigne`             | Ligne de facture, lié à `Facture` + `Produit` — réutiliser à la place du JSON pour les analyses avancées |
| `Caissier`                 | Fiches personnels — lié à `tickets_by_caissier`                                                          |
| `Stock` + `MouvementStock` | Stock quantitatif par produit/emplacement + journal des entrées/sorties                                  |
| `JournalComptable`         | Compte de résultat, journal des écritures générées par vente/achat                                       |

**Pourquoi ORM et pas SQL brut ?** `Django ORM` offre :

- Validation structurelle des types (Decimal, DateField, FK) ;
- Migration `makemigrations`/`migrate` pour l'évolution du schéma ;
- ORM-extensions (annotated queries, `only`/`select_related`) — pas de SQL manuel fragile ;
- API DRF traversable — cohérence avec les endpoints publics existants.

Le CLI n'écrit pas dans ces tables directement (le ORM est côté backend) ; l'endpoint `/api/sync/receive/` upsert `Facture` et `Rapport`, tandis que les tables étendues existent pour réutilisation par le web futur (cf. §11.2).

### 5.12. Déploiement (hors périmètre, mentionné pour mémoire)

Voir `docs/uml/05-deployment.puml` — Nginx + Gunicorn + Django + SQLite (/var/www/...).
Le build du frontend (`npm run build`) produit `dist/` servi par Nginx.

### 5.13. UML — 8 diagrammes (SF-14)

Sources `.puml` (voir `docs/uml/`) :

| Fichier                               | Type                  |
| ------------------------------------- | --------------------- |
| `01-architecture.puml`                | C4 niveau contexte    |
| `02-sequence-sync.puml`               | Séquence (sync)       |
| `03-er.puml`                          | ERD                   |
| `04-components.puml`                  | Composants            |
| `05-deployment.puml`                  | Déploiement           |
| `06-activity-sync.puml`               | Activité              |
| `07-class.puml`                       | Classes (CLI domain)  |
| `08-sequence-facture-validation.puml` | Séquence (validation) |

Architecture SVG statique : `docs/uml/architecture.svg`.

### 5.14. Sécurité & durcissement

- `SECRET_KEY` = aléatoire, local seulement (`.env` gitignored, `chmod 600`) ;
- `debug=False` en production — cf. `DJANGO_ENV=production tools/generate-env.sh` ;
- `ALLOWED_HOSTS` configuré — `127.0.0.1,localhost,.e2b.app` par défaut ;
- `CORS` ouvert en dev uniquement ;
- SQLite local (dev) — passage à Postgres en prod (cf. §11.2) ;
- Aucun secret dans git — CI (GitHub Actions) ne reçoit que le code.

---

## 6. Ressources

### 6.1. Équipe (1 étudiant)

| Rôle                 | Responsabilité                                                                                          |
| -------------------- | ------------------------------------------------------------------------------------------------------- |
| **Johan Polsinelli** | Toute l'équipe — CLI + backend Django + frontend React + doc + sync + UML · Dev & test autonome en 24 h |

> **Note** : l'équipe initiale prévoyait 3 étudiants (CLI Lead, Backend Lead, Frontend Lead).
> En 2026-12-12, la réalité est un **projet solo à 1 personne** (Johan Polsinelli).
> Le périmètre n'est pas divisé en silos individuels — le total des livrables est à
> l'actif de l'équipe solo. Les justifications (commits, fichiers, messages de commit)
> apparaissent dans le rendu.

### 6.2. Outils & équipements

| Catégorie     | Élément                                                                                                                                                   |
| ------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Matériel      | PC / Mac / Linux (Linux par défaut), 8 Go RAM, sandbox Python 3.13, Node ≥ 20                                                                             |
| Outils        | Python 3.13 + stdlib + Faker + supacsv · Django 6 + DRF · React 18 + Vite 5 + Tailwind 3 + shadcn/ui · Ruff, ESLint, Prettier, mypy, unittest, pre-commit |
| Dépôt         | 1 ZIP local + serveur de l'IUT                                                                                                                            |
| Communication | Sessions TD R101, suivi quotidien                                                                                                                         |

### 6.3. Données fournies par le professeur

- `data/Gxy-z.csv` : fichier journalier de tickets **fourni par le professeur** (données réelles), déposé dans `data/` — ce fichier est **hors périmètre de génération** (fourni, pas généré) ;

- **En production**, ce fichier est utilisé tel quel (lecture seule) ;
- **En développement/tests**, l'équipe — **Johan Polsinelli**, seul membre (équipe solo) — génère ses propres données de test via Faker (SF-01) :
  - `clean` (données saines) pour les tests de non-régression ;
  - `ragged` (données irrégulières) pour les cas limites du parser ;
  - `messy` (données sales) pour la détection d'erreurs de formatage ;
- Le générateur est **déterministe** (même seed + paramètres → mêmes octets) — pas de défauts reproductibles.

> **Correction de 2026-12-12** : l'équipe solo est constituée de **Johan Polsinelli seul** — c'est lui qui génère les données de dev/tests (SF-01), pas le professeur.
> Le professeur ne fournit que son fichier produit (`Gxy-z.csv`), en prod et hors génération.
> SF-01 (`carrechan gen`) ne remplace **pas** le fichier du professeur en production : il produit
> des données réalistes pour tests et dev.

---

## 7. Délais et gouvernance

### 7.1. Planning (24 h)

| Phase              | Fenêtre   | Livrable                                                  |
| ------------------ | --------- | --------------------------------------------------------- |
| Cadrage & setup    | T0 – 2h   | CDC validé, structure de dossiers, branches Git           |
| Fondation CLI      | 2h – 6h   | Parser RFC 4180, générateur Faker multi-niveaux, tests    |
| Rapports CLI       | 6h – 12h  | compta-jour/sem, stock-jour/sem, factures txt+html        |
| Backend            | 12h – 16h | Django/DRF, schéma ORM étendu, endpoints, sync/receive    |
| Frontend           | 16h – 20h | React 18 + Router v7 + shadcn/ui, pages, KPI, sync button |
| Intégration & sync | 20h – 22h | CLI → API → web, end-to-end, idempotence                  |
| Qualité, docs, UML | 22h – 24h | Linters CI, README, CDC, compte rendu, UML, ZIP           |

### 7.2. Séances de suivi (TD R101)

| Séance | Date         | Thème               | Livrables                           |
| ------ | ------------ | ------------------- | ----------------------------------- |
| S-01   | avant projet | Cadrage et planning | CDC validé                          |
| S-02   | T+6h         | CLI                 | Tests verts, README init            |
| S-03   | T+14h        | Backend             | Endpoints testés via curl           |
| S-04   | T+22h        | Web + sync          | Tableau de bord fonctionnel         |
| S-05   | T+24h        | Rendu               | ZIP, HTML, compte rendu, validation |

### 7.3. Gouvernance et suivi

- **Point d'avancement quotidien** : un membre du groupe (Johan Polsinelli) présente les indicateurs clés (CLI %, backend %, web %) ;
- **Blocage** : documenté dans le commit log ;
- **Livraison** au plus tard 24 h après le début — avec le compte rendu HTML déposé sur le serveur de l'IUT.

---

## 8. Budget et coûts

| Poste                             | Coût prévisionnel                                                 | Justification                       |
| --------------------------------- | ----------------------------------------------------------------- | ----------------------------------- |
| Développement (1 étudiant × 24 h) | **0 €** (ressources étudiantes)                                   | Formation IUT, aucune rémunération  |
| Hébergement                       | **0 €** (localhost / serveur IUT)                                 | Aucune dépense hors IUT             |
| Licences                          | **0 €** — Libre (Django, React, Tailwind, Ruff, ESLint, Prettier) | Open source, pas de paywall         |
| Matériel                          | **0 €** — postes partagés IUT                                     | Déjà disponibles                    |
| Encadrement                       | Sessions TD R101                                                  | Frais déjà inclus dans la formation |

**Suivi budgétaire** : comptage des heures par commits.

> **Hors périmètre** : déploiement production, facturation facturée aux clients, et modernisation de l'installation.

---

## 9. Critères d'évaluation et validation

| Critère                                  | Pondération | Indicateur                                                  |
| ---------------------------------------- | ----------- | ----------------------------------------------------------- |
| Cahier des charges (cadrage & cohérence) | 10 %        | CDC signé, cohérent, sans contradiction                     |
| CLI (fonctionnels & qualité)             | 35 %        | Tests unitaires verts (≥ 50), linters OK, README            |
| Backend (API & schéma ORM)               | 20 %        | Endpoints testés, ORM étendu appliqué, SyncRun, idempotence |
| Frontend (UX & responsive + DA)          | 20 %        | ≥ 4 pages, shadcn/ui, mobile OK, pas d'erreur JS            |
| Documentation & livrables                | 10 %        | README + CDC + compte rendu + UML + ZIP                     |
| **Total**                                | **100 %**   | —                                                           |

### 9.1. Validation manuelle

- ✅ `python -m unittest discover cli/tests` — OK (≥ 50 tests)
- ✅ `ruff check cli/` — OK + `ruff format --check cli/` — OK
- ✅ `python3 backend/manage.py check` — OK + `migrate` — OK
- ✅ `npm run build` (frontend) — OK + `npm run lint` — OK + `npm run check` — OK
- ✅ `curl http://127.0.0.1:8000/api/health/` → `{"status":"ok"}`
- ✅ `carrechan sync data/exemple.csv --backend http://127.0.0.1:8000` → sync idempotent
- ✅ `curl /api/factures/?day=2026-12-01` → factures récupérées
- ✅ `python3 -m mypy cli/carrechan_cli` — OK

---

## 10. Risques et mesures d'atténuation

| Risque                                        | Impact | Mesure                                                                               |
| --------------------------------------------- | ------ | ------------------------------------------------------------------------------------ |
| Fichier de tickets non conforme au schéma     | Élevé  | CLI en mode tolérant + logs détaillés + mode strict optionnel                        |
| Dépassement des 24 h                          | Élevé  | Séances de suivi (S-01…S-05), l'effacement à un seuil de qualité                     |
| Backend indisponible                          | Moyen  | Front en mode « fallback » (affiche les données en démo) + timeout court sur la sync |
| Erreur front (JS)                             | Moyen  | Linters (ESLint) + CI + tests manuels end-to-end (hmr)                               |
| Perte de sync (réseau)                        | Moyen  | Logs JSONL + checksum + SyncRun pour audit                                           |
| Données manquantes (pas de données)           | Élevé  | Générateur SF-01 (multi-niveaux) + données du professeur en production               |
| Dérive des versions (Router, Tailwind, Faker) | Moyen  | Pin des versions au commit ; benchmark documenté dans `docs/BENCHMARKS.md`           |
| Faker ne retourne pas le même seed (locale)   | Bas    | Faker seedé par instance, vérifié dans `test_generator.py`                           |

---

## 11. Annexes

### 11.1. Définition du succès (définition de « fait »)

- ☐ Le CLI traite un CSV en < 2 s et émet factures/rapports
- ☐ Le backend sert 100 % des endpoints (health, factures, rapports, sync)
- ☐ Le web affiche 100 % des pages (Accueil, Factures, Rapports, Sync)
- ☐ L'idempotence de la sync est vérifiée (0 doublon après rechargement)
- ☐ Les tests (≥ 50), linters et la CI sont verts
- ☐ Le ZIP + l'HTML + `auteurs.txt` sont déposés sur le serveur de l'IUT
- ☐ Le `.env` généré est gitignored et jamais commité

### 11.2. Anciens critères (R101) → adaptations

| Critère R101 (texte source)          | Nouvelle stack                                     | Statut                                            |
| ------------------------------------ | -------------------------------------------------- | ------------------------------------------------- |
| Code en C (GCC + Doxygen)            | Python CLI + Django/React/Tailwind                 | ✅ adapté                                         |
| HTML/CSS pur + valid W3C + aucune JS | React + Tailwind (Vite)                            | ✅ adapté (no JS public, mais React est la cible) |
| Doxygen (html/)                      | README.md + CDC + compte rendu HTML                | ✅ adapté                                         |
| HTML report déposé sur serveur IUT   | Same — déposé dans `www/s101/` (ou équivalent)     | ✅ adapté                                         |
| auteurs.txt à la racine              | auteurs.txt racine + `frontend/public/auteurs.txt` | ✅ conservé                                       |
| Taille ZIP ≤ 100 Mo                  | ≤ 100 Mo (cible 10 Mo)                             | ✅ conservé                                       |
| Tests, linters, CI                   | ➕ ajouté (hors R101)                              | ✅                                                |

### 11.3. Glossaire

- **CSV** : valeurs séparées par virgule, format `data/Gxy-z.csv` (ou `[.csv]` generated) ;
- **checksum** : hachage SHA-256 d'un objet logique (facture/rapport), identique si le contenu est identique ;
- **upsert** : algorithme d'insertion ou mise à jour par checksum ;
- **push** : le CLI pousse les objets au backend (sémantique définie en SF-07) ;
- **RFC 4180** : [Common Format and MIME Type for CSV Files](https://www.rfc-editor.org/rfc/rfc4180.html) ;
- **shadcn/ui** : bibliothèque de composants React stylée par Radix/Tailwind (style shadcn, composants écrits à la main pour cette DA) ;
- **HashRouter** : routage basé sur le fragment (`#`) — SPA statique sans fallback serveur ;
- **ORM** : Object-Relational Mapping (Django ORM) ;
- **Faker** : bibliothèque de données synthétiques Python (`fr_FR` locale — noms fictifs français).

---

_Document rédigé le 2026-12-12 · version 2.0 · auteur : Johan Polsinelli · projet solo TD R101_
