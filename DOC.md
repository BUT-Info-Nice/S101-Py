# Documentation — Index E.Carrechan

> **But** : indexer tous les documents du projet, leur rôle, leur lecteur et **le moment
> exact** où les ouvrir. C'est la carte de navigation — pas un contenu redondant.
>
> **Règles d'or** (CDC §11.1) :
>
> 1. Chaque changement technique doit être reflété dans le document **source** (le CDC en priorité) ;
> 2. Les HTML (CDC, compte rendu) sont **régénérés**, jamais édités à la main ;
> 3. Les garde-fous : `pre-commit` (prettier + end-of-file + trailing whitespace) + CI.

---

## 1. Documents racine (dépôt public)

| Document                                             | Type                                                    | Lecteur                  | Quand ?                                      |
| ---------------------------------------------------- | ------------------------------------------------------- | ------------------------ | -------------------------------------------- |
| [`README.md`](README.md)                             | Vue projet + quickstart                                 | Tous                     | Première visite ; prise en main en 5 min     |
| [`CAHIER_DES_CHARGES.md`](CAHIER_DES_CHARGES.md)     | **Source de vérité** — exigences, SF, risques, planning | Prof / jury / dev        | Comprendre le **quoi/pourquoi**              |
| [`CAHIER_DES_CHARGES.html`](CAHIER_DES_CHARGES.html) | Rendu autonome CDC                                      | Navigateur IUT (sans JS) | Rendu / dépôt / consultation                 |
| [`COMPTE_RENDU.md`](COMPTE_RENDU.md)                 | Compte rendu de livraison                               | Jury / prof              | Quelle est la **réalité** par rapport au CDC |
| [`COMPTE_RENDU.html`](COMPTE_RENDU.html)             | Rendu autonome compte rendu                             | Navigateur               | Idem                                         |
| [`ARCHITECTURE.md`](ARCHITECTURE.md)                 | Vue d'ensemble (1 page) — couches, flux, modules        | Devs / prof              | Vue globale du **comment**                   |
| [`STACK.md`](STACK.md)                               | Stack technique réelle — versions, raisons, garde-fous  | Devs / prof              | Qui fait quoi, versions épinglées            |
| [`DOC.md`](DOC.md)                                   | **Cet index** — carte de navigation                     | Tous                     | Où chercher quoi                             |
| [`auteurs.txt`](auteurs.txt)                         | Identité                                                | Jury                     | Identification — dépôt IUT                   |

## 2. Documents `docs/` (détail technique)

| Document                                       | Type                   | Contenu                                                                                                                   | Quand ?                            |
| ---------------------------------------------- | ---------------------- | ------------------------------------------------------------------------------------------------------------------------- | ---------------------------------- |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | Détail architecture    | Schéma de données (10 tables), flux CLI→API→Web, idempotence, .env, sécurité                                              | Implémentation / review            |
| [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md)     | Justification de choix | React Router v7 + useSearchParams vs alternatives (TanStack Router, nuqs…)                                                | Valider / défendre les choix front |
| [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md)     | Exploitation           | Variables `.env` (dev/prod), nginx + Gunicorn + SQLite/Postgres, commandes                                                | Déploiement (hors sandbox)         |
| [`docs/RUNBOOK.md`](docs/RUNBOOK.md)           | Opérations             | Démarrage, sync, diagnostics, escalade                                                                                    | Incident / exploitation            |
| [`docs/uml/README.md`](docs/uml/README.md)     | Inventaire UML         | 8 `.puml` (architecture, séquence, ERD, composants, déploiement, activité, classe, séquence-facture) + `architecture.svg` | Review architecture                |

## 3. Documents `frontend/`

| Document                                   | Type          | Contenu                                                                                                          | Quand ?                      |
| ------------------------------------------ | ------------- | ---------------------------------------------------------------------------------------------------------------- | ---------------------------- |
| [`frontend/DESIGN.md`](frontend/DESIGN.md) | Design System | Tokens OKLCH/HSL, typographie, composants shadcn/ui (Button, Card, Badge, Table, Skeleton…), tokens dark sidebar | Créer/mettre à jour une page |

## 4. Outillage documentaire

| Fichier                    | Rôle                                                                                                                                 |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| `tools/md2html.py`         | Convertit un `.md` en HTML standalone (stdlib, sans JS) — utilisé pour CDC + compte rendu                                            |
| `tools/generate-env.sh`    | Générateur `.env` local (dev par défaut, prod via `DJANGO_ENV=production`)                                                           |
| `Makefile` cible `docs`    | `python3 tools/md2html.py …` — régénère les **2 HTML**                                                                               |
| `.github/workflows/ci.yml` | CI : ruff + format + tests + mypy (CLI) ; Django check + makemigrations --check (backend) ; eslint + format:check + build (frontend) |

---

## 5. Cycle de vie du document

```text
  Modifier le code / la config
        │
        ▼
  1. Mettre à jour le document source (.md) — CDC en priorité (source de vérité)
        │
        ▼
  2. make docs            → régénère CAHIER_DES_CHARGES.html + COMPTE_RENDU.html
        │
        ▼
  3. pre-commit run --all-files   → prettier + whitespace + end-of-file
        │
        ▼
  4. Commit (message de commit descriptif) + git archive (make zip)
```

> **Ne jamais éditer** `CAHIER_DES_CHARGES.html` ou `COMPTE_RENDU.html` à la main — toujours
> régénérer depuis le `.md` source via `make docs`. Ils sont commités (rendus au dépôt IUT).

---

## 6. Ordre de lecture (par rôle)

### Nouveau membre (1 personne — Johan)

1. [`README.md`](README.md) — vue + quickstart (5 min) ;
2. [`ARCHITECTURE.md`](ARCHITECTURE.md) — vue globale (10 min) ;
3. [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — schéma de données + flux (20 min) ;
4. [`STACK.md`](STACK.md) — stack réelle (10 min) ;
5. [`CAHIER_DES_CHARGES.md`](CAHIER_DES_CHARGES.md) — exigences + risques (30 min) ;
6. [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) — si tu déploies (hors sandbox) ;
7. [`docs/RUNBOOK.md`](docs/RUNBOOK.md) — si tu exploites / débogues.

### Prof / jury

1. [`README.md`](README.md) → [`ARCHITECTURE.md`](ARCHITECTURE.md) → [`CAHIER_DES_CHARGES.html`](CAHIER_DES_CHARGES.html) → [`COMPTE_RENDU.html`](COMPTE_RENDU.html) → [`STACK.md`](STACK.md).

### Review / audit

1. [`CAHIER_DES_CHARGES.md`](CAHIER_DES_CHARGES.md) (exigences) ;
2. [`COMPTE_RENDU.md`](COMPTE_RENDU.md) (réalité vs exigences) ;
3. [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) (schéma ORM étendu) ;
4. [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md) (justifications de choix) ;
5. [`docs/uml/README.md`](docs/uml/README.md) (diagrams) ;
6. [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) (prod dehors).

---

## 7. Ce qui n'est **pas** ici (et pourquoi)

| Sujet                                     | Document de référence                            |
| ----------------------------------------- | ------------------------------------------------ |
| Exigences / échéances / risques           | [`CAHIER_DES_CHARGES.md`](CAHIER_DES_CHARGES.md) |
| Compte rendu réel de ce qui a été réalisé | [`COMPTE_RENDU.md`](COMPTE_RENDU.md)             |
| Justification Router / state URL          | [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md)       |
| Déploiement prod                          | [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md)       |
| Symptôme → diagnostic                     | [`docs/RUNBOOK.md`](docs/RUNBOOK.md)             |
| Token / composants de design              | [`frontend/DESIGN.md`](frontend/DESIGN.md)       |

---

_Document indexé le 2026-12-12 · Johan Polsinelli · avec mise à jour dans le même commit que toute modification de doc_
