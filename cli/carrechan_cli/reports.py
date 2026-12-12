"""Agrégations métier : bilan comptable et sorties de stock (SF-03 à SF-05).

Chaque fonction retourne un dict sérialisable en JSON.
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from .parser import Ticket


def _round(x: float) -> float:
    return round(x, 2)


def compta_jour(tickets: list[Ticket], source_file: str = "") -> dict:
    """Bilan comptable du jour (tous tickets du fichier)."""
    if not tickets:
        return {
            "type": "compta_jour",
            "periode": "",
            "source": source_file,
            "tickets": 0,
            "total_ht": 0.0,
            "tva": 0.0,
            "total_ttc": 0.0,
            "par_categorie": [],
            "top_references": [],
        }
    dates = sorted({t.date for t in tickets})
    total_ht = sum(t.ht for t in tickets)
    total_ttc = sum(t.total_ttc for t in tickets)
    by_cat: dict[str, dict[str, float]] = defaultdict(
        lambda: {"quantite": 0, "ht": 0.0, "ttc": 0.0}
    )
    for t in tickets:
        by_cat[t.categorie]["quantite"] += t.quantite
        by_cat[t.categorie]["ht"] += t.ht
        by_cat[t.categorie]["ttc"] += t.total_ttc
    par_categorie = [
        {
            "categorie": k,
            **{kk: (v if not isinstance(v, float) else round(v, 2)) for kk, v in vv.items()},
        }
        for k, vv in sorted(by_cat.items())
    ]
    by_ref: dict[str, dict] = defaultdict(
        lambda: {"reference": "", "designation": "", "categorie": "", "quantite": 0, "ht": 0.0}
    )
    for t in tickets:
        r = by_ref[t.reference]
        r["reference"] = t.reference
        r["designation"] = t.designation
        r["categorie"] = t.categorie
        r["quantite"] = int(r["quantite"]) + t.quantite
        r["ht"] = float(r["ht"]) + t.ht
    top = sorted(by_ref.values(), key=lambda r: float(r["ht"]), reverse=True)[:5]
    for r in top:
        r["ht"] = round(float(r["ht"]), 2)
    return {
        "type": "compta_jour",
        "periode": dates[0] if len(dates) == 1 else f"{dates[0]} → {dates[-1]}",
        "source": source_file,
        "tickets": len(tickets),
        "total_ht": _round(total_ht),
        "tva": _round(total_ttc - total_ht),
        "total_ttc": _round(total_ttc),
        "par_categorie": par_categorie,
        "top_references": top,
    }


def compta_sem(tickets: list[Ticket], source_file: str = "") -> list[dict]:
    """Bilan hebdomadaire : une entrée par semaine ISO."""
    by_week: dict[str, list[Ticket]] = defaultdict(list)
    for t in tickets:
        by_week[t.iso_week()].append(t)
    rapports = []
    for week in sorted(by_week):
        ts = by_week[week]
        total_ht = sum(t.ht for t in ts)
        total_ttc = sum(t.total_ttc for t in ts)
        jours = sorted({t.date for t in ts})
        rapports.append(
            {
                "type": "compta_sem",
                "periode": week,
                "source": source_file,
                "jours": len(jours),
                "tickets": len(ts),
                "total_ht": _round(total_ht),
                "tva": _round(total_ttc - total_ht),
                "total_ttc": _round(total_ttc),
                "tickets_moyen_par_jour": round(len(ts) / len(jours), 2) if jours else 0.0,
            }
        )
    return rapports


def stock_jour(tickets: list[Ticket], source_file: str = "") -> dict:
    """Sorties de stock pour le jour (tous tickets du fichier)."""
    by_ref: dict[str, dict] = defaultdict(
        lambda: {"reference": "", "designation": "", "categorie": "", "quantite": 0, "ht": 0.0}
    )
    for t in tickets:
        r = by_ref[t.reference]
        r["reference"] = t.reference
        r["designation"] = t.designation
        r["categorie"] = t.categorie
        r["quantite"] += t.quantite
        r["ht"] = r["ht"] + t.ht
    lignes = sorted(by_ref.values(), key=lambda r: r["quantite"], reverse=True)
    for r in lignes:
        r["ht"] = _round(r["ht"])
    return {
        "type": "stock_jour",
        "periode": (
            (lambda dates: dates[0] if len(dates) == 1 else f"{dates[0]} → {dates[-1]}")(
                sorted({t.date for t in tickets})
            )
            if tickets
            else ""
        ),
        "source": source_file,
        "lignes": lignes,
        "total_quantite": sum(t.quantite for t in tickets),
        "total_ht": _round(sum(t.ht for t in tickets)),
        "total_ttc": _round(sum(t.total_ttc for t in tickets)),
    }


def stock_sem(tickets: list[Ticket], source_file: str = "") -> list[dict]:
    """Stock hebdomadaire : une entrée par semaine ISO."""
    by_week: dict[str, list[Ticket]] = defaultdict(list)
    for t in tickets:
        by_week[t.iso_week()].append(t)
    out = []
    for week in sorted(by_week):
        ts = by_week[week]
        by_ref: dict[str, int] = defaultdict(int)
        for t in ts:
            by_ref[t.reference] += t.quantite
        out.append(
            {
                "type": "stock_sem",
                "periode": week,
                "source": source_file,
                "total_quantite": sum(t.quantite for t in ts),
                "total_ht": _round(sum(t.ht for t in ts)),
                "niveaux": {k: v for k, v in sorted(by_ref.items())},
            }
        )
    return out


def rapports_agregats(files: list[Path]) -> list[dict]:
    """Construit tous les rapports (compta + stock) pour une liste de CSV."""
    from .parser import parse_tickets

    all_tickets: list[Ticket] = []
    rapport_entries: list[dict] = []
    for f in files:
        tickets, issues = parse_tickets(f)
        all_tickets.extend(tickets)
        for r in [compta_jour(tickets, str(f)), stock_jour(tickets, str(f))]:
            r["source_file"] = str(f)
            rapport_entries.append(r)
    for r in compta_sem(all_tickets, ";".join(str(f) for f in files)):
        rapport_entries.append(r)
    for r in stock_sem(all_tickets, ";".join(str(f) for f in files)):
        rapport_entries.append(r)
    return rapport_entries
