# Benchmarks — Router et state de l'URL

Ce document justifie les deux choix front retenus dans le projet E.Carrechan :

1. **React Router v7** (mode « library/data ») pour la navigation et la gestion de l'état des pages.
2. **useSearchParams** (URL comme source de vérité) pour les filtres/pagination de la facture page.

Les chiffres ci-dessous sont issus des sources citées (recherche web, décembre 2026).
Les chiffres exacts des versions évoluent — ils sont donnés à titre d'indication,
pas comme promesse.

---

## 1. Router — React Router v7 vs TanStack Router

### Contexte du projet

- SPA classique sans rendu côté serveur (Vite 5, React 18).
- Une équipe d'**1 personne** (Johan Polsinelli) — pas d'équipe front/back ni pipelines TS lourds.
- Routes : `/`, `/factures`, `/rapports`, `/sync` — peu de routes, sans file-routing ni SSR.
- Filtres et pagination à persister dans l'URL (page → `?search=&day=&page=`).

### Candidats

#### A. React Router v7 (mode « library » / data)

|               |                                                                       |
| ------------- | --------------------------------------------------------------------- |
| Écosystème    | ~53,8 M téléchargements/sem — leader du marché                        |
| Taille        | ~12 KB gzipped                                                        |
| Version       | 7.14.2 (2026) — v7.8.x productionnel, v7.18 disponible                |
| Modes         | Library (HashRouter/BrowserRouter) ou **Data** (loads/actions/loader) |
| Compat. React | React 18+ (React 19 ok)                                               |
| File routing  | Non (par conception)                                                  |
| SSR           | v7 data mode supporte SSR ; **non requis ici**                        |

**Avantages :** universel, doc abondante, communauté, pas de nouveau runtime à typer,
garde `useSearchParams` / `useNavigate` / `NavLink` / `Link`.
**Inconvénients :** pas de type-inference automatique pour search params (on le fait
manuellement via un schéma de validation).

#### B. TanStack Router

|               |                                                           |
| ------------- | --------------------------------------------------------- |
| Écosystème    | ~8,5 M téléchargements/sem (2026)                         |
| Taille        | ~14 KB gzipped                                            |
| Version       | 1.168.23 (2026)                                           |
| Modes         | File-based `<FileRoutes>` + `createFileRoute` (type-safe) |
| Compat. React | React 18+                                                 |
| File routing  | Oui (convention `app/routes/`)                            |
| SSR           | Complet (compatible TanStack Start)                       |

**Avantages :** inférence de types complète (loader, search params, params),
API type-safe.
**Inconvénients :** convention file-routing impliquant des fichiers spéciaux,
type-generation obligatoire (ou non), runtime spécifique, risque
d'apprentissage pour une 1-person équipe — et surtout **notre SPA n'a pas besoin de SSR ni de file-routing**.

#### C. V8 / React Router v8

RFC ESM-only + Node 22 + Vite 7 (juin 2026) — trop récent/critique pour notre
environnement React 18 + Vite 5. Rejeté pour ce projet.

### Verdict

**React Router v7 (library mode) + HashRouter** — c'est le choix par défaut
recommandé pour un SPA React sans SSR (~12 KB, 53,8 M téléchargements/sem, écosystème stable,
compatible React 18 + Vite 5).

Spécifié avec **HashRouter** (et non BrowserRouter) car :

- l'application se sert statiquement sur un serveur IUT sans configuration de fallback
  (un `.htaccess`/`nginx`/`serve.json` supplémentaire serait à maintenir) ;
- l'état est encodé dans l'URL — les `?search=&day=&page=` fonctionnent
  à la fois en `hash` (`/#?search=...`) et en query-string, sans configuration côté serveur.

---

## 2. State de l'URL — `useSearchParams` vs nuqs vs use-query-params

### Contexte

- Filtres en URL (Factures : `search`, `day`, `page` ; Rapports : `type`).
- Pagination détachée, deep-linkable.
- L'historique ne doit pas être pollué (saisie de recherche → pas de push).

### Candidats

#### A. `useSearchParams` (React Router v7)

|              |                                                                  |
| ------------ | ---------------------------------------------------------------- |
| API          | `useSearchParams()` → `[params, setParams]`                      |
| Validation   | Faible (string-only) — schéma manuel                             |
| Deep-linking | Oui (natif)                                                      |
| Historique   | `setParams(..., { replace: true })` pour échapper le back-button |
| Taille       | ~0 KB (déjà inclus)                                              |
| Type-safe    | Non par défaut                                                   |
| Plugins      | Aucun — stack minimale                                           |

**Inconvénients :** validation artisanal (on valide nous-mêmes, avec un schéma léger).

#### B. nuqs

|              |                                                        |
| ------------ | ------------------------------------------------------ |
| API          | `useQueryState('search', { parser })`                  |
| Validation   | Oui (parser typed : `parseAsString`, `parseAsInteger`) |
| Deep-linking | Oui                                                    |
| Historique   | `{ history: 'push'                                     | 'replace' }` |
| Taille       | ~3-5 KB gzipped                                        |
| Type-safe    | Oui (parsers typed)                                    |

**Avantages :** validation typée, API ergonomique.
**Inconvénients :** dépendance supplémentaire ; surcoût d'apprentissage non nécessaire
pour 2 pages.

#### C. use-query-params

Fork nuqs — same trade-off. Plus complexe que nécessaire.

#### D. setState local + sync manuel → Rejeté

Aucune partage URL, pas de deep-linking, pas de rafraîchissement-sauvable.

### Verdict

**`useSearchParams` natif** — l'écosystème de React Router, zéro dépendance,
couverture de 100 % des cas d'usage (`search`, `day`, `page`, `type`), avec
la convention suivante appliquée systématiquement :

- **remplacement** pour les états éphémères (`search`) — `setParams(next, { replace: true })`
  — pour éviter d'encombrer l'historique ;
- **push** pour les états de navigation (`page`, `day`, `type`) — navigation
  approfondie cliquable ;
- **page = 1** relancée à chaque changement de filtre (pagination reset) ;
- **valeurs par défaut omises** de l'URL (`?search=` sans valeur est supprimé).

En cas d'évolution future (teneur typée des search params, validation stricte,
parsing riche), le passage à **nuqs** est documenté comme option (cf. arborescence).

---

## 3. Récapitulatif des choix

| Besoin                     | Choix                                 | Justification                               |
| -------------------------- | ------------------------------------- | ------------------------------------------- |
| Router (SPA, sans SSR)     | **React Router v7** (library mode)    | ~12 KB, 53,8 M dl/sem, écosystème, React 18 |
| Mode de routage            | **HashRouter**                        | Servir statiquement sans config serveur     |
| URL comme source de vérité | **useSearchParams**                   | Zéro dep, suffit, convention replace/push   |
| Vérification de type       | Schéma manuel (`?search=&day=&page=`) | À remplacer par nuqs si la teneur augmente  |

---

## 4. Sources

- React Router v7 vs TanStack Router — <https://devtoolbox.blog/...>, <https://pkgpulse.com/...> (2026)
- TanStack Router documentation — <https://tanstackrouter.com/docs>
- useSearchParams / URL-state best practices — React Router docs + anhtnh (2026)
- nuqs / use-query-params — <https://nuqs.47ng.com/>
