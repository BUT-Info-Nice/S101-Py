# DESIGN.md — Design System E.Carrechan

Design system épuré et professionnel, inspiré des grandes marques de facturation/paiement
(Stripe — <https://stripe.com/>, Linear, Vercel — palettes neutres, accent indigo, typographie Inter).
Implémentation : **Tailwind 3 (tokens OKLCH/HSL) + composants style shadcn/ui** (style shadcn conservé, écriture JSX, aucun runtime heavy).

---

## 1. Principes

1. **Neutre & respirant** — blanc dominant, surfaces `#f8fafc`, beaucoup d'espace blanc,
   aucune couleur de marque outrancière.
2. **Un seul accent** — indigo `#533afd` réservé aux CTA et éléments interactifs (boutons primaires, liens, focus).
3. **1px dividers** — aucun shadow-heavy ; séparateurs `1px hairline` pour grouper.
4. **Pixel-perfect pairing numbers** — tabulaire pour les montants, 12-char tracking pour les labels.
5. **Densité maîtrisée** — 14px body, `px-4 py-2` dans les composants, `px-5 py-3` dans les tableaux.
6. **Pas de pill buttons** — boutons `rounded-md` (6px) dans les contextes data-dense.

---

## 2. Couleurs (tokens HSL)

| Token              | Valeur                     | Usage                                        |
| ------------------ | -------------------------- | -------------------------------------------- |
| `background`       | `0 0% 100%`                | Fond de page                                 |
| `foreground`       | `222 47% 11%`              | Texte principal (navy/slate-950)             |
| `card`             | `0 0% 100%`                | Surfaces de contenu                          |
| `primary`          | `246 100% 66%` (`#533afd`) | CTA, focus ring                              |
| `primary-hover`    | `246 85% 58%`              | Hover CTA                                    |
| `secondary`        | `210 40% 96%`              | Cartes secondaires, boutons secondaires      |
| `muted`            | `210 40% 96%`              | Backgrounds de formulaires, états désactivés |
| `muted-foreground` | `215 16% 47%`              | Sous-titres, labels                          |
| `accent`           | `210 40% 96%`              | Surlignage sobre (hover, focus)              |
| `destructive`      | `0 72% 51%`                | Erreurs, destructifs                         |
| `success`          | `161 75% 31%`              | Succès, statuts actifs                       |
| `warning`          | `38 92% 45%`               | Avertissements                               |
| `border`           | `214 32% 91%`              | Séparateurs, bords                           |
| `ring`             | `246 100% 66%`             | Focus ring                                   |

Dark sidebar : `navy-950` (`#0f172a`) — nav + brand mark blanc.

---

## 3. Typographie

| Rôle            | Police                          | Taille                              | Poids |
| --------------- | ------------------------------- | ----------------------------------- | ----- |
| H1              | Inter / system-sans             | 30px (`text-3xl`)                   | 700   |
| H2              | Inter / system-sans             | 24px (`text-2xl`)                   | 700   |
| H3              | Inter / system-sans             | 16px (`text-base`)                  | 600   |
| Body            | Inter / system-sans             | 14px                                | 400   |
| Caption         | Inter / system-sans             | 12px                                | 500   |
| Label (eyebrow) | Inter                           | 11px uppercase, `tracking-[0.22em]` | 600   |
| Mono            | `ui-monospace`, Menlo, Consolas | 12-13px                             | 500   |

**Tout est tabulaire** (`font-variant-numeric: tabular-nums`) pour les montants,
les dates et les chiffres alignés.

---

## 4. Géométrie

- **Radius** : 6px (`var(--radius)` = `0.375rem`) — cartes, champs, boutons.
- **Spacing** : 4px-based (`px-2 / px-4 / px-6 / px-8`).
- **Cards** : `rounded-lg border border-border bg-card shadow-card p-6`.
- **Table** : bordure hairline, `px-4 py-3` cellules, `text-xs uppercase tracking-wider` header.

---

## 5. Composants (`frontend/src/components/ui/`)

style shadcn/ui — composants JSX + Tailwind + CVA, aucun runtime heavy.

| Composant                                                                              | Props principales                                                                                      |
| -------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| `Button`                                                                               | `variant ∈ {default, secondary, outline, ghost, destructive, link}` + `size ∈ {sm, default, lg, icon}` |
| `Card` / `CardHeader` / `CardTitle` / `CardDescription` / `CardContent` / `CardFooter` | `className` prop                                                                                       |
| `Badge`                                                                                | `variant ∈ {default, secondary, outline, success, warning, destructive, muted}`                        |
| `Input`                                                                                | `type`, `placeholder`, `aria-label`                                                                    |
| `Skeleton`                                                                             | `className`                                                                                            |
| `Separator`                                                                            | `orientation`                                                                                          |
| `Table` / `TableHeader` / `TableBody` / `TableRow` / `TableHead` / `TableCell`         | `caption`                                                                                              |

Patterns d'utilisation :

- **pas d'`space-x`/`space-y`** — utiliser `flex gap-*` ;
- **pas de `dark:` classes** dans le code — les tokens s'adaptent ;
- tout composant expose `className` pour les customizations.

---

## 6. États ergonomiques

| État     | Composant                                             |
| -------- | ----------------------------------------------------- |
| Loading  | `Skeleton` / `animate-pulse`                          |
| Error    | `ErrorNotice` (bandeau `role=alert`)                  |
| Empty    | `EmptyState` (dashed border, action)                  |
| Status   | `StatusBadge` (success / started / error / idle)      |
| Feedback | `Button` disabled + `aria-busy` pendant le chargement |

---

## 7. Densité & pattern de données

- **KPI** : cartes `p-5`, valeur 26-30px `font-display`, hint 12px, aucun gradient excessif.
- **Table** : pas d'alternance de ligne (pas _zebra_) — une seule bordure hairline ;
  cellules `px-3 py-2`, hauteur de ligne min. 44px.
- **Sidebar** : 64px header + nav scrollable, active `bg-primary/15`, 45px items.

---

## 8. Accessibilité

- `aria-label` sur les boutons icône-only.
- `role=alert` sur les erreurs.
- `focus-visible:ring-2 ring-ring` natif.
- Texte contrasté (foreground / bg ≥ 4.5:1).
- Le contenu navigable se charge à partir de l'URL (search params) — favorisable.
