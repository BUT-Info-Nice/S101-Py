"""Générateur de données réalistes — SF-01 (renforcé).

Génère des fichiers CSV de tickets **réalistes** avec Faker (locale fr_FR) et
différents niveaux de "santé" des données :

- clean  : jeu propre, ordonné, complet (production saine)
- ragged : rangées irrégulières (cellules vides, lignes vides, dates désordonnées)
- messy  : erreurs de format (dates fausses, heures fausses, quantités négatives,
           montants TTC incohérents, doublons, espaces/unicode)

Usage :
    python3 -m carrechan_cli gen --file data/exemple.csv --days 7 --level ragged --delimiter ";"
"""

from __future__ import annotations

import csv
import datetime
from dataclasses import dataclass
from pathlib import Path

try:  # Faker est une dépendance optionnelle (cf. docs/DEPLOYMENT.md)
    from faker import Faker  # type: ignore[import-untyped]

    _HAS_FAKER = True
except ImportError:  # pragma: no cover - garde-fou si faker est absent
    Faker = None  # type: ignore[misc, assignment]
    _HAS_FAKER = False

SCHEMA = [
    "date",
    "heure",
    "caissier",
    "client",
    "reference",
    "designation",
    "categorie",
    "quantite",
    "prix_unitaire",
    "montant_ttc",
]

# Catalogue réaliste (réf, désignation, catégorie, prix HT) — élargi pour couvrir
# l'ensemble des champs du besoin métier.
CATALOGUE = [
    ("ART-001", "Lait 1L", "Alimentation", 1.20),
    ("ART-002", "Porridge 500g", "Alimentation", 2.50),
    ("ART-003", "Jus d'orange 1.5L", "Alimentation", 3.10),
    ("ART-004", "Pain de mie", "Alimentation", 1.95),
    ("ART-005", "Riz 1kg", "Alimentation", 4.50),
    ("ART-006", "Pâtes 500g", "Alimentation", 2.20),
    ("ART-007", "Spaghetti 500g", "Alimentation", 2.10),
    ("ART-008", "Beurre 250g", "Alimentation", 3.80),
    ("ART-009", "Huile d'olive 1L", "Alimentation", 8.90),
    ("ART-010", "Café moulu 1kg", "Alimentation", 12.50),
    ("ART-011", "Dentifrice 75ml", "Hygiène", 3.50),
    ("ART-012", "Shampooing 400ml", "Hygiène", 5.40),
    ("ART-013", "Gel douche 500ml", "Hygiène", 4.20),
    ("ART-014", "Savon 3x250g", "Hygiène", 2.80),
    ("ART-015", "Papier toilette 3rl", "Hygiène", 4.60),
    ("ART-016", "Lessive 2kg", "Entretien", 8.20),
    ("ART-017", "Eau de javel 1L", "Entretien", 1.80),
    ("ART-018", "Vinaigre blanc 1L", "Entretien", 2.30),
    ("ART-019", "Sac poubelle 30L", "Entretien", 3.40),
    ("ART-020", "Essuie-tout 3rl", "Entretien", 4.90),
    ("ART-021", "Pilules lave-vaisselle", "Entretien", 6.80),
    ("ART-022", "Vis 4x40 (boîte)", "Bricolage", 2.40),
    ("ART-023", "Clou 40mm (boîte)", "Bricolage", 3.20),
    ("ART-024", "Scie circulaire", "Bricolage", 89.00),
    ("ART-025", "Perceuse sans fil", "Bricolage", 95.00),
    ("ART-026", "Niveau à bulles 60cm", "Bricolage", 14.50),
    ("ART-027", "Chargeur USB-C", "Assortiment", 15.00),
    ("ART-028", "Lampe liseuse", "Assortiment", 22.50),
    ("ART-029", "Set de clés 12", "Assortiment", 18.90),
    ("ART-030", "Montre numérique", "Assortiment", 32.00),
    ("ART-031", "Multiprise 6 prises", "Assortiment", 19.90),
    ("ART-032", "Batterie 10Ah", "Bricolage", 64.00),
    ("ART-033", "Sac poussière", "Entretien", 7.10),
    ("ART-034", "Eponge magique", "Entretien", 3.20),
    ("ART-035", "Crème solaire SPF50", "Hygiène", 8.40),
    ("ART-036", "Huile essentielle", "Hygiène", 12.90),
    ("ART-037", "Miel 500g", "Alimentation", 6.80),
    ("ART-038", "Purée de noisette", "Alimentation", 7.50),
    ("ART-039", "Détergent 5L", "Entretien", 15.40),
    ("ART-040", "Câble HDMI 2m", "Assortiment", 9.90),
]

# Catalogue « entreprises alimentaires » — pur alimentaire, réaliste et complet.
# (réf, désignation, catégorie, prix HT) — TVA 20 % (TTC = HT × 1.2, cf. parser).
ALIMENTAIRE_CATALOGUE = [
    # — Fruits & Légumes —
    ("ALI-001", "Pommes Golden 1kg", "Fruits & Légumes", 2.30),
    ("ALI-002", "Bananes 1kg", "Fruits & Légumes", 1.80),
    ("ALI-003", "Oranges 1kg", "Fruits & Légumes", 2.10),
    ("ALI-004", "Pommes de terre 5kg", "Fruits & Légumes", 3.90),
    ("ALI-005", "Tomates 1kg", "Fruits & Légumes", 2.95),
    ("ALI-006", "Salade Iceberg", "Fruits & Légumes", 1.20),
    ("ALI-007", "Carottes 1kg", "Fruits & Légumes", 1.45),
    ("ALI-008", "Courgettes 1kg", "Fruits & Légumes", 2.20),
    ("ALI-009", "Pommes Pink Lady 1kg", "Fruits & Légumes", 3.10),
    ("ALI-010", "Fraises 250g", "Fruits & Légumes", 3.40),
    ("ALI-011", "Avocats (x2)", "Fruits & Légumes", 2.60),
    ("ALI-012", "Citrons 1kg", "Fruits & Légumes", 2.40),
    # — Boucherie & Charcuterie —
    ("ALI-013", "Steak haché 500g", "Boucherie", 5.40),
    ("ALI-014", "Filet de poulet 1kg", "Boucherie", 7.90),
    ("ALI-015", "Saucisses de Toulouse 500g", "Boucherie", 4.30),
    ("ALI-016", "Jambon blanc 250g", "Charcuterie", 2.95),
    ("ALI-017", "Saucisson sec 300g", "Charcuterie", 4.80),
    ("ALI-018", "Rosette 200g", "Charcuterie", 3.60),
    ("ALI-019", "Lardons fumés 250g", "Charcuterie", 2.70),
    ("ALI-020", "Foie gras 200g", "Charcuterie", 9.90),
    # — Crèmerie & Fromages —
    ("ALI-021", "Lait entier 1L", "Crèmerie", 0.95),
    ("ALI-022", "Yaourts nature x8", "Crèmerie", 2.10),
    ("ALI-023", "Crème fraîche 30% 200g", "Crèmerie", 1.30),
    ("ALI-024", "Beurre doux 250g", "Crèmerie", 2.40),
    ("ALI-025", "Fromage blanc 500g", "Crèmerie", 1.80),
    ("ALI-026", "Camembert 250g", "Fromages", 2.20),
    ("ALI-027", "Comté 18 mois 200g", "Fromages", 3.90),
    ("ALI-028", "Emmental râpé 200g", "Fromages", 2.50),
    ("ALI-029", "Chèvre frais 150g", "Fromages", 2.80),
    ("ALI-030", "Roquefort 200g", "Fromages", 3.50),
    # — Boulangerie & Pâtisserie —
    ("ALI-031", "Pain de campagne 400g", "Boulangerie", 1.30),
    ("ALI-032", "Baguette tradition", "Boulangerie", 1.10),
    ("ALI-033", "Croissants x4", "Pâtisserie", 2.60),
    ("ALI-034", "Pain au chocolat x2", "Pâtisserie", 1.90),
    ("ALI-035", "Tarte aux pommes", "Pâtisserie", 4.50),
    # — Épicerie salée —
    ("ALI-036", "Pâtes 500g", "Épicerie salée", 1.05),
    ("ALI-037", "Riz basmati 1kg", "Épicerie salée", 2.90),
    ("ALI-038", "Huile d'olive 1L", "Épicerie salée", 8.90),
    ("ALI-039", "Sel de Guérande 500g", "Épicerie salée", 2.30),
    ("ALI-040", "Conserve tomates 400g", "Conserves", 1.10),
    ("ALI-041", "Sardines à l'huile x4", "Conserves", 2.40),
    ("ALI-042", "Cornichons 500g", "Conserves", 2.20),
    ("ALI-043", "Couscous 1kg", "Épicerie salée", 3.10),
    ("ALI-044", "Lasagnes fraîches 500g", "Épicerie salée", 4.20),
    # — Épicerie sucrée & Petit-déjeuner —
    ("ALI-045", "Confiture de fraise 370g", "Épicerie sucrée", 2.60),
    ("ALI-046", "Miel toutes fleurs 500g", "Épicerie sucrée", 6.80),
    ("ALI-047", "Nutella 400g", "Épicerie sucrée", 3.90),
    ("ALI-048", "Céréales chocos 375g", "Petit-déjeuner", 3.20),
    ("ALI-049", "Biscuits sablés x6", "Épicerie sucrée", 2.10),
    ("ALI-050", "Chocolat noir 70% 100g", "Épicerie sucrée", 1.95),
    ("ALI-051", "Café moulu 1kg", "Boissons", 12.50),
    ("ALI-052", "Thé vert 100g", "Boissons", 3.40),
    # — Boissons —
    ("ALI-053", "Eau minérale 1.5L", "Boissons", 0.65),
    ("ALI-054", "Jus d'orange 1.5L", "Boissons", 2.40),
    ("ALI-055", "Soda cola 2L", "Boissons", 1.80),
    ("ALI-056", "Bière blonde 6x33cl", "Boissons", 5.90),
    ("ALI-057", "Vin rouge pays 75cl", "Boissons", 6.50),
    ("ALI-058", "Lait d'amande 1L", "Boissons", 2.95),
    # — Surgelés —
    ("ALI-059", "Glace vanille 1L", "Surgelés", 4.10),
    ("ALI-060", "Petits pois surgelés 500g", "Surgelés", 1.90),
    ("ALI-061", "Pizza 4 fromages 300g", "Surgelés", 3.80),
    ("ALI-062", "Frites surgelées 1kg", "Surgelés", 2.70),
    # — Snacks & Apéritif —
    ("ALI-063", "Chips nature 150g", "Snacks", 2.20),
    ("ALI-064", "Olives vertes 200g", "Snacks", 2.40),
    ("ALI-065", "Noix de cajou grillées 200g", "Snacks", 4.30),
    ("ALI-066", "Tartinade houmous 200g", "Snacks", 2.30),
]

# Clients « entreprises alimentaires » réalistes (grossistes, distributeurs,
# restaurateurs, primeurs, boucheries…) — utilisés quand Faker est absent.
ALIMENTAIRE_CLIENTS = [
    "DistriBio SARL",
    "Primeur du Sud SAS",
    "Boucherie Centrale Lyon SAS",
    "Maison du Fromage SÀRL",
    "Grossiste Alimentaire Méditerranée SA",
    "Restauration Rapide Gourmande SAS",
    "Les Halles Fraîcheur SARL",
    "Got&Go Traiteur S.A.S.",
    "Fromagerie des Alpes SARL",
    "Épicerie Fine Provençale SAS",
    "Cave à Vin & Spiritueux SARL",
    "Boulangerie Artisanale Le Fournil SAS",
    "Agro-Distribution Sud SA",
    "Marché Approvisionnement Restauration S.A.S.",
    "Fruits & Légumes Express SARL",
    "Charcuterie Traditionnelle Brun SAS",
    "Laiterie du Berry S.A.R.L.",
    "Poissonnerie Fraîche Mer & Terre SARL",
    "Cantines Scolaires Réunies SAS",
    "Hôtel Restaurant Le Rivage S.A.S.",
    "Traiteur Événementiel Saveurs SARL",
    "Bio Marché Solidaire S.A.R.L.",
    "Mini-Marché du Quartier SAS",
    "Supermarché Proximité Plus S.A.S.",
    "Coopérative Agricole Val de Loire SA",
    "Crèmerie Moderne SARL",
    "Snacking Express France SAS",
    "Import Alimentaire Ibérique S.A.R.L.",
    "Cuisine Centrale Régionale SAS",
    "Comptoir des Épices SARL",
    "Volaille Fermière du Béarn S.A.S.",
    "Pizzeria La Napolitaine SARL",
    "Sandwicherie Libre & Bon SAS",
    "Brasserie Le Central S.A.R.L.",
    "Discount Alimentaire Maxi Prix SAS",
    "Cafétéria Entreprise Cerise S.A.S.",
    "Plateforme Logistique Food Est SA",
    "Conserves & Bocaux Maison SARL",
    "Surgelés Grand Nord S.A.S.",
    "Épicerie Asiatique Dragon SARL",
    "Boucherie Halal Liberté S.A.R.L.",
    "Fromagerie Affinage & Cie SAS",
    "Primeur Market Fraîch' Bio SARL",
    "Restauration Collective Sud-Ouest SAS",
    "Vins & Spiritueux du Patrimoine S.A.R.L.",
    "Pâtisserie Traiteur Les Délices SAS",
    "Food Truck Saveurs du Monde SARL",
    "Magasin Vrac Zéro Déchet S.A.S.",
]

# Caissières de secours (utilisées si Faker est indisponible).
_CAISSIERES_FALLBACK = [
    "A. MARTIN",
    "R. BERNARD",
    "S. DUBOIS",
    "F. ROBERT",
    "É. DUFOUR",
    "M. LEFEBVRE",
    "C. MOREAU",
    "N. PETIT",
    "L. SIMON",
    "V. GARNIER",
]

_CLIENT_COUNT = 40


@dataclass
class _Ctx:
    clients: list[str]
    caissieres: list[str]


def _build_context(seed: int, catalogue: str = "mixte") -> _Ctx:
    if _HAS_FAKER:
        fake = Faker("fr_FR")
        fake.seed_instance(seed)
        clients = sorted({fake.company().strip() for _ in range(_CLIENT_COUNT)})
        base = [fake.first_name().upper() + " " + fake.last_name().upper() for _ in range(12)]
        caissieres = sorted({b for b in base if len(b) > 3}) or ["A. MARTIN"]
        return _Ctx(clients=clients, caissieres=caissieres)
    # fallback sans faker — catalogue alimentaire dédié (données réalistes)
    if catalogue == "alimentaire":
        return _Ctx(clients=ALIMENTAIRE_CLIENTS, caissieres=_CAISSIERES_FALLBACK)
    return _Ctx(
        clients=[f"Client-{i:03d}" for i in range(1, _CLIENT_COUNT + 1)],
        caissieres=_CAISSIERES_FALLBACK,
    )


def _heure_aleatoire(rng) -> str:
    h = rng.randint(8, 19)
    m = rng.randint(0, 59)
    return f"{h:02d}:{m:02d}"


def _ligne_propre(ctx: _Ctx, rng, date: str, catalogue) -> dict:
    ref, designation, categorie, prix = rng.choice(catalogue)
    qte = rng.randint(1, 4)
    return {
        "date": date,
        "heure": _heure_aleatoire(rng),
        "caissier": rng.choice(ctx.caissieres),
        "client": rng.choice(ctx.clients),
        "reference": ref,
        "designation": designation,
        "categorie": categorie,
        "quantite": str(qte),
        "prix_unitaire": f"{prix:.2f}",
        "montant_ttc": f"{round(qte * prix * 1.2, 2):.2f}",
    }


def _ligne_ragged(ctx: _Ctx, rng, date: str, catalogue) -> dict:
    ref, designation, categorie, prix = rng.choice(catalogue)
    qte = rng.randint(1, 4)
    r = rng.random
    return {
        "date": date,
        "heure": _heure_aleatoire(rng),
        "caissier": rng.choice(ctx.caissieres),
        "client": rng.choice(ctx.clients) if r() > 0.18 else "",
        "reference": ref,
        "designation": designation if r() > 0.1 else "",
        "categorie": categorie,
        "quantite": str(qte) if r() > 0.12 else "",
        "prix_unitaire": f"{prix:.2f}" if r() > 0.1 else "",
        "montant_ttc": f"{round(qte * prix * 1.2, 2):.2f}" if r() > 0.05 else "",
    }


def _ligne_messy(ctx: _Ctx, rng, date: str, catalogue) -> dict:
    ref, designation, categorie, prix = rng.choice(catalogue)
    qte = rng.randint(1, 4)
    r = rng.random
    ligne = {
        "date": rng.choice([date, "01/12/2026", "2026-02-31", ""]),
        "heure": rng.choice([_heure_aleatoire(rng), "25:99", "8:05", ""]),
        "caissier": rng.choice(ctx.caissieres),
        "client": rng.choice(ctx.clients) if r() > 0.25 else "",
        "reference": ref,
        "designation": designation if r() > 0.1 else "",
        "categorie": categorie if r() > 0.05 else "",
        "quantite": str(qte) if r() > 0.2 else str(-rng.randint(1, 3)),
        "prix_unitaire": f"{prix:.2f}" if r() > 0.1 else "",
        "montant_ttc": f"{round(qte * prix * 1.2, 2):.2f}" if r() > 0.2 else "non-numeric",
    }
    if r() > 0.8:
        ligne["client"] = f"  🧪 {ligne['client']}  " if ligne["client"] else "  🧪 "
    return ligne


def _build_rows(
    ctx: _Ctx,
    seed: int,
    days: int,
    start_date: str,
    rows_per_day: int,
    level: str,
    catalogue,
):
    import random

    rng = random.Random(seed + 7919)  # noqa: S311 — données fictives, pas crypto
    start = datetime.date.fromisoformat(start_date)
    rows: list[dict] = []
    for d in range(days):
        dte = start + datetime.timedelta(days=d)
        if level in ("ragged", "messy") and rng.random() > 0.2:
            # Déplacement aléatoire du jour (désordre intentionnel)
            dte = start + datetime.timedelta(days=max(0, d + rng.randint(-1, 1)))
        date_str = dte.isoformat()
        n = rng.randint(rows_per_day - 8, rows_per_day + 12)
        for _ in range(n):
            if level == "clean":
                rows.append(_ligne_propre(ctx, rng, date_str, catalogue))
            elif level == "ragged":
                rows.append(_ligne_ragged(ctx, rng, date_str, catalogue))
            else:
                rows.append(_ligne_messy(ctx, rng, date_str, catalogue))
    return rows


def generate(
    file_path: str | Path,
    days: int = 5,
    seed: int = 42,
    start_date: str = "2026-12-01",
    *,
    level: str = "clean",
    delimiter: str = ",",
    rows_per_day: int = 32,
    catalogue: str = "mixte",
) -> int:
    """Écrit un fichier CSV déterministe et retourne le nombre de lignes écrites."""
    if delimiter not in (",", ";", "\t", "|"):
        raise ValueError(f"séparateur non supporté: {delimiter!r}")
    if level not in ("clean", "ragged", "messy"):
        raise ValueError(f"niveau non supporté: {level}")
    if catalogue not in ("mixte", "alimentaire"):
        raise ValueError(f"catalogue non supporté: {catalogue}")

    cat = ALIMENTAIRE_CATALOGUE if catalogue == "alimentaire" else CATALOGUE

    file_path = Path(file_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    ctx = _build_context(seed, catalogue=catalogue)
    rows = _build_rows(ctx, seed, days, start_date, rows_per_day, level, cat)

    if level == "messy" and rows:
        rows.insert(len(rows) // 2, dict(rows[0]))  # doublon intentionnel
        rows.append({k: "" for k in SCHEMA})  # ligne vide
    if level == "ragged":
        rows.insert(len(rows) // 3, {k: "" for k in SCHEMA})  # ligne vide

    if level == "clean":
        rows.sort(key=lambda r: (r["date"], r["heure"]))

    with file_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=SCHEMA, delimiter=delimiter)
        writer.writeheader()
        for row in rows:
            # Lignes vides réelles (idéal pour tester le parseur)
            if level in ("ragged", "messy") and not any(row.values()):
                fh.write("\n")
                continue
            writer.writerow(row)
    return len(rows)
