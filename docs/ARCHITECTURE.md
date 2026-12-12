# Architecture — E.Carrechan

Vue d'ensemble du pipeline et des choix techniques. Voir également :

- [`docs/BENCHMARKS.md`](BENCHMARKS.md) — Router v7 + useSearchParams (justification) ;
- [`docs/uml/`](uml/) — UML (PlantUML) : architecture, séquence, ERD, composants, déploiement, classe ;
- [`frontend/DESIGN.md`](../frontend/DESIGN.md) — Design system (tokens OKLCH + composants shadcn) ;
- [`docs/DEPLOYMENT.md`](DEPLOYMENT.md) — variables .env, déploiement.

```text
┌────────────────────────────┐        ┌──────────────────────────────┐        ┌──────────────────────────┐
│  data/*.csv (tickets)      │        │  Backend Django + DRF        │        │  Frontend React 18       │
│  (Gxy-z.csv pro / gen dev) │        │  (port 8000)                 │        │  + Router v7 + Tailwind  │
└──────────────┬─────────────┘        │  ┌────────────────────────┐  │        │  (port 5173)             │
               │                      │  │ Facture / Rapport      │  │  pull  │  Accueil / Factures      │
               ▼                      │  │ SyncRun (SQLite ORM)   │  │◀───────│  Rapports / Sync         │
┌────────────────────────────┐  push  │  │ + Client/Produit/      │  │───────▶│  useSearchParams        │
│  CLI Python  (carrechan)   │──────▶│  │   Caissier/Stock/       │  │        │  KPI + chart            │
│  gen · parser · compta ·   │        │  │   MouvementStock/       │  │        │                         │
│  stock · factures · sync    │        │  │   JournalComptable      │  │        │  bouton "Sync" ─────────▶│
└────────────────────────────┘        │  └────────────────────────┘  │        │                         │
                                      │  /api/health/ · /factures/  │        └──────────────┬───────────┘
                                      │  /api/rapports/ · /sync/*   │                       │
                                      └──────────────┬───────────────┘                       │
                                      logs: output/logs/                                     │
                                      CLI ↔ web : feature phare                              │
```

## Flux détaillé

1. **Source** — `data/*.csv` (schéma §5.5 du CDC). Le CLI n'écrit aucune donnée source.
   **Pro** = fichier du professeur fourni (`data/Gxy-z.csv`). **Dev/tests** = données générées par `carrechan gen` (Faker fr_FR, multi-niveaux).
2. **Parcours CLI** — `argparse` → commande → `carrechan_cli.parser.parse_tickets()`
   → liste de `Ticket` valides + liste des problèmes (log).
3. **Calcul** — `carrechan_cli.reports` : compta (jour/sem) + stock (jour/sem).
   `carrechan_cli.factures` : groupes par (date, client) → factures avec checksum sha256.
4. **Sortie CLI** — txt / json / html via stdout ou `--out`.
5. **Push** — `carrechan_cli.sync.push()` → `POST /api/sync/receive/` (idempotent par checksum).
6. **Web** — React 18 + Router v7 (library mode) consomme l'API via proxy Vite.
   Accueil = KPI ; Factures = liste/recherche/pagination (URL-state) ; Rapports = bilans + chart CSS (filtré par `?type=`) ; Sync = pilotage + historique.
7. **Trigger** — le bouton "Lancer la synchronisation" appelle `POST /api/sync/trigger/`,
   qui **spawn** `python -m carrechan_cli sync data/exemple.csv` en tâche de fond.

## Schéma de données (backend, ORM étendu)

Tables existantes (conservées) :

| Table          | Clé unique | Champs importants                                                  |
| -------------- | ---------- | ------------------------------------------------------------------ |
| `fact_facture` | `checksum` | `numero`, `date`, `client`, `lignes` JSON, `total_ttc`, `checksum` |
| `rapport`      | `checksum` | `type`, `periode`, `payload` JSON                                  |
| `sync_run`     | `id`       | `started_at`, `status`, `items_envoyes`, `details` JSON            |

Tables étendues (CDC §5.11) — réutilisées pour les autres champs métier :

| Table               | Clé unique                 | Champs importants                                       |
| ------------------- | -------------------------- | ------------------------------------------------------- |
| `client`            | `code`                     | `raison_sociale`, `email`, `ville`, `pays`              |
| `produit`           | `reference`                | `designation`, `categorie`, `prix_ht`                   |
| `facture_ligne`     | `id`                       | FK → `facture`, FK → `produit`, `reference`, `quantite` |
| `caissier`          | `nom`                      | `poste`, `actif`                                        |
| `stock`             | (`produit`, `emplacement`) | `quantite`, `seuil_alerte`                              |
| `mouvement_stock`   | `id`                       | FK → `produit`, `type`, `quantite`, `date`              |
| `journal_comptable` | `id`                       | `type`, `debit`, `credit`, `date`                       |

Voir [`docs/uml/03-er.puml`](uml/03-er.puml) pour le diagramme complet.

## Conventions clés

### Idempotence

- Le CLI calcule un **checksum sha256** par objet (facture/rapport) — sérialisation canonique (triée, sans espaces) ;
- Le backend upsert par checksum : ré-envoi = `skipped`, jamais de doublon ;
- Le seul état muté côté web est la lecture de `SyncRun`.

### Router & state URL (React Router v7)

- **Router** : React Router v7, library mode, **HashRouter** (SPA statique, pas de fallback serveur) ;
- **State URL** : `useSearchParams` natif (replace pour recherche, push pour navigation) ;
- **Convention** : `page`, `day`, `type` → navigation ; `search` → replace ; re-reset page à filtration ; défauts omnis.

Détails et justifications : [`docs/BENCHMARKS.md`](BENCHMARKS.md).

### Design system

- **Tailwind 3 + tokens HSL** (CSS variables) + **composants shadcn/ui** (écriture JSX, 6 variantes Button, 6 sub-components Card, etc.) ;
- **Stripe-like palette** (indigo `#533afd`, blanc/neutres, Inter, tabulaires, 6px radius) ;
- **Document** : [`frontend/DESIGN.md`](../frontend/DESIGN.md).

### .env — configuration

- **Commande** : `tools/generate-env.sh` (dev par défaut ; `DJANGO_ENV=production` pour prod) ;
- **Lecture** : `backend/carrechan/settings.py` lit `.env` (priorité os.environ > .env > défaut) ;
- **Sécurité** : gitignore + chmod 600 ;
- Voir [`docs/DEPLOYMENT.md`](DEPLOYMENT.md).

## Idempotence et anti-doublon (résumé)

- 1. Le CLI crée factures et rapports ; chaque objet a un `checksum` sha256 ;
- 2. Le CLI envoie le payload `POST /api/sync/receive/` ;
- 3. Le backend upsert par checksum — `skipped` si existant, `created` sinon ;
- 4. Le sync `SyncRun` enregistre l'exécution (status, items_envoyes, message, details).

## Sécurité (résumé)

- Aucun secret dans le repo — `.env` local, gitignored, chmod 600 ;
- `DJANGO_DEBUG=false` en prod ; `CORS_ALLOW_ALL_ORIGINS=false` en prod ;
- `CORS_ALLOWED_ORIGINS` configuré ; `ALLOWED_HOSTS` configuré ;
- SQLite dev / Postgres prod ;
- Idempotence par checksum — ré-envoi bénin.
