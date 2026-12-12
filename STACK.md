# Stack — E.Carrechan

> **But** : documenter la stack technique du projet, ses versions **réelles** (vérifiées
> par `pip show` / `npm ls` sur la machine de build, décembre 2026), les raisons des choix et
> leurs garde-fous. Le CDC (§5) est la référence des exigences ; ce document en est la
> **déclinaison technique**.

---

## 1. Vue d'ensemble

Trois couches, un pipeline linéaire :

```text
  ┌────────────┐      ┌─────────────┐      ┌───────────────┐
  │ CLI        │ ───▶ │ Django REST │ ───▶ │ React + Vite  │
  │ (Python)   │ push │ API (8000)  │ pull │ (SPA 5173)    │
  └────────────┘      └─────────────┘      └───────────────┘
        │                     │                     │
   data/*.csv          backend/ORM (SQLite)   useSearchParams
   parse · compta        Facture/Rapport        URL comme source de vérité
   → factures/rapports   SyncRun (idempotent)   4 pages
```

Règle : **le frontend ne lit jamais les CSV** — il consomme l'API ; **le CLI n'écrit jamais
la donnée source** — il produit des synch/artefacts ; **le backend est la seule source de vérité**.

---

## 2. Stack backend — Python 3.13

| Technologie           | Version      | Rôle                                               | Raison                                                                                            |
| --------------------- | ------------ | -------------------------------------------------- | ------------------------------------------------------------------------------------------------- |
| Python                | 3.13.18      | Runtime                                            | Standard courant du projet ; ≥ 3.11 exigé (PEP 604 `                                              | `, dataclasses SLOTS) |
| Django                | 6.1.4        | ORM, modèles, migrations                           | ORM étendu réutilisable (§5.11 du CDC) ; SQLite dev / Postgres prod par changement de `DATABASES` |
| Django REST Framework | 3.18.3       | API REST (ViewSets, serializers)                   | Découplage front/back ; sérialisation JSON des Facture/Rapport/SyncRun                            |
| SQLite                | (via Django) | Persistence de dev                                 | Zéro dépendance, file unique, gitignore ; tout ce qui est réellement prod passe par Postgres      |
| stdlib (cli)          | —            | `csv`, `hashlib`, `argparse`, `urllib`, `datetime` | Zéro dépendance obligatoire pour le CLI ; offline-friendly                                        |
| Faker                 | 40.69.0      | Données de dev (fr_FR)                             | Générateur déterministe (seed → même octets), 3 niveaux : clean / ragged / messy                  |

**Note sur `supacsv`** (0.1.2, installé) : c'est la référence high-performance (≈ 20–40× stdlib)
à garder comme **chemin d'upgrade** si nous débordons 10 000 lignes (cf. test_parser_official.py) ; le parser actuel est
stdlib `csv` (RFC 4180 + `utf-8-sig` + auto-détection) et c'est **ce qui est testé**. Ne le
brancher que si un vrai besoin de perf apparaît — sinon il reste déclaratif.

---

## 3. Stack frontend — React 18 + Vite 5

| Technologie              | Version       | Rôle                                          | Raison                                                                                                              |
| ------------------------ | ------------- | --------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| React                    | 18.3.1        | UI                                            | Stable, sans SSR requis (SPA statique)                                                                              |
| React DOM                | 18.3.1        | Render                                        | —                                                                                                                   |
| React Router DOM         | 7.18.7        | Routes `/`, `/factures`, `/rapports`, `/sync` | Mode **library + HashRouter** — SPA servable en statique sans fallback serveur (justifié dans `docs/BENCHMARKS.md`) |
| Vite                     | 5.4.21        | Build/dev-server                              | Dev HMR, `outDir: dist`, proxy `/api → :8000`, `allowedHosts: [".e2b.app", "localhost", "127.0.0.1"]`               |
| tailwindcss              | 3.4.19        | Utility CSS                                   | Tokens HSL CSS-variables + 6 variantes Button, shadcn-style                                                         |
| autoprefixer             | 10.4.20       | PostCSS                                       | —                                                                                                                   |
| PostCSS                  | 8.4+          | —                                             | Plugin `tailwindcss` + `autoprefixer`                                                                               |
| ESLint                   | 8.57.1        | Lint                                          | `react-hooks`, `react-refresh`, `react` — 0 warning                                                                 |
| Prettier                 | 3.10.2        | Format                                        | 1 ligne par élément, `"printWidth": 100`                                                                            |
| class-variance-authority | 0.7.1         | CVA (Button, Badge)                           | Variantes par props, sans logique JS                                                                                |
| clsx / tailwind-merge    | 2.1.1 / 3.7.3 | `cn()`                                        | Utilitaires composables                                                                                             |

Node.js ≥ 18 (engines), Node 20.20.2 dans la CI (`setup-node@v4`).

### Pourquoi HashRouter (et pas BrowserRouter)

Le dépôt est servi statiquement sur un serveur IUT (ou en `dist/` local) sans `.htaccess` ni
`nginx` fallback rewrites — HashRouter encodc les routes dans le fragment (`/#/sync`) et évite
n'importe quel réglage côté serveur (voir `docs/BENCHMARKS.md` § Router).

### Pourquoi `useSearchParams` (source de vérité de l'URL)

- Les filtres/pagination de la page Factures (`?day=&client=&search=&page=`) sont **dans l'URL** ;
- `replace` pour les filtres de recherche (pas d'historique par frappe), `push` pour la navigation ;
- Re-reset de `page` à chaque changement de filtre ;
- Bonus : la barre d'URL est partageable et re-chargeable (back/forward fonctionne).

---

## 4. Stack CLI — Python 3.13

| Technologie               | Version | Rôle        | Raison                                                                                           |
| ------------------------- | ------- | ----------- | ------------------------------------------------------------------------------------------------ |
| Python                    | 3.13.18 | Runtime     | stdlib-only, Faker optionnel                                                                     |
| carrechan-cli (ce projet) | 1.0.0   | Package CLI | `pyproject.toml` + `[project.scripts] carrechan`                                                 |
| stdlib csv                | —       | Parser CSV  | RFC 4180 + `utf-8-sig` + auto-détection séparateur (`,` `;` `\t` `\|`)                           |
| stdlib argparse           | —       | CLI UX      | Sous-commandes `gen`, `compta-jour`, `compta-sem`, `stock-jour`, `stock-sem`, `factures`, `sync` |
| stdlib hashlib            | —       | Idempotence | SHA-256 checksum sha256 par facture/rapport, upsert backend                                      |
| Faker (optionnel)         | 40.69.0 | Données     | Locale `fr_FR`, seed déterministe, 3 niveaux de sortie                                           |

Le CLI est **stdlib-only par conception** — `pip install -e ./cli` sans dépendance ; Faker est optionnel.

---

## 5. Qualité & outillage transverses

| Outil          | Version | Rôle                 | Intégration                                                                                                             |
| -------------- | ------- | -------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| Ruff           | 0.17.7  | Lint + format Python | CLI + backend + root `pyproject.toml`                                                                                   |
| mypy           | 2.4.1   | Type check CLI       | `cli/pyproject.toml` (`warn_return_any`)                                                                                |
| ESLint         | 8.57.1  | Lint JS/JSX          | `frontend/.eslintrc.cjs`                                                                                                |
| Prettier       | 3.10.2  | Format               | 1 000 lignes max, Markdown + HTML + JSON + CSS                                                                          |
| pre-commit     | 4.7.0   | Hooks locaux         | `trailing-whitespace` + `end-of-file-fixer` + `check-added-large-files` + `ruff --fix` + `ruff-format` + `prettier`     |
| Git            | 2.47.3  | Versionner           | `main`, `pre-commit` hooks + `git archive`                                                                              |
| GitHub Actions | —       | CI                   | 3 jobs : CLI / Backend / Frontend — sur push main + PR                                                                  |
| Makefile       | —       | Orchestration        | `install / data / env / test / lint / format / mypy / migrate / backend / frontend / sync / zip / docs / clean / build` |

---

## 6. Décisions de stack (justifiées)

1. **Django + React + Vite + Tailwind + shadcn/ui** — stack web retenue (CDC §1.1) ; pas Next.js ni d'autre framework (SPA statique, sans SSR).
2. **HashRouter + useSearchParams** — SPA servable en statique sans rewrites ; URL comme source de vérité (cf. `docs/BENCHMARKS.md`).
3. **Django ORM étendu (Client, Produit, FactureLigne, Caissier, Stock, MouvementStock, JournalComptable)** — partagé entre factures/compta/clients/stock, réutilisable (CDC §5.11).
4. **stdlib `csv` (pas `pandas`/`supacsv` par défaut)** — CLI léger, offline-friendly, zéro dépendance obligatoire ; supacsv gardé comme upgrade path (cf. note §2).
5. **Pre-commit + GitHub Actions** — quality gate automatisé (CI relance les 3 jobs à chaque push / PR).
6. **HTML statique (pas de JS) pour CDC/compte rendu** — généré par `tools/md2html.py` (stdlib, aucun JS), lisible sur un navigateur IUT.

---

## 7. Compatibilité & versions épinglées

| Entier | Valeur                        | Dégradation si non atteint                     |
| ------ | ----------------------------- | ---------------------------------------------- |
| Python | ≥ 3.11 (3.13 déclaré)         | Le CLI refuse de charger en `< 3.11` (PEP 604) |
| Node   | ≥ 18 (engines)                | `npm run build` échoue                         |
| NPM    | ≥ 9                           | `npm ci` échoue                                |
| Git    | ≥ 2.40                        | CI + `git archive` échouent                    |
| Django | ≥ 5.0, < 7 (installé : 6.1.4) | ORM migré via `migrate`                        |
| Vite   | ^5.4.10                       | `vite build` échoue                            |
| React  | ^18.3.1                       | Router 7.18 n'est pas testé avec React 19      |

---

_Document rédigé le 2026-12-12 · versions vérifiées sur machine de build · Johan Polsinelli_
