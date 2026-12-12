"""Génération de factures (SF-06).

Une facture = un agrégat par (date, client) — grouper toutes les lignes du jour
du client. Chaque facture est sérialisable (JSON trié) et possède un checksum
sha256 déterministe pour lr'idempotence de la sync.
"""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from dataclasses import dataclass

from .parser import Ticket


@dataclass(slots=True)
class Ligne:
    reference: str
    designation: str
    quantite: int
    prix_unitaire: float  # HT

    @property
    def ht(self) -> float:
        return round(self.quantite * self.prix_unitaire, 2)


@dataclass(slots=True)
class Facture:
    numero: str
    date: str  # YYYY-MM-DD
    client: str
    lignes: list[Ligne]
    source_file: str
    tva_rate: float = 0.20

    @property
    def sous_total_ht(self) -> float:
        return round(sum(lr.ht for lr in self.lignes), 2)

    @property
    def tva(self) -> float:
        return round(self.sous_total_ht * self.tva_rate, 2)

    @property
    def total_ttc(self) -> float:
        return round(self.sous_total_ht * (1 + self.tva_rate), 2)

    def canonical(self) -> dict:
        return {
            "numero": self.numero,
            "date": self.date,
            "client": self.client,
            "lignes": [
                {
                    "reference": lr.reference,
                    "designation": lr.designation,
                    "quantite": lr.quantite,
                    "prix_unitaire": round(lr.prix_unitaire, 2),
                }
                for lr in self.lignes
            ],
            "sous_total_ht": self.sous_total_ht,
            "tva": self.tva,
            "total_ttc": self.total_ttc,
            "source_file": self.source_file,
        }

    def checksum(self) -> str:
        payload = json.dumps(self.canonical(), sort_keys=True, ensure_ascii=False, indent=2)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def to_dict(self) -> dict:
        d = self.canonical()
        d["checksum"] = self.checksum()
        d["created_by"] = "carrechan-cli"
        return d


def build_factures(tickets: list[Ticket], source_file: str = "") -> list[Facture]:
    """Agrège les tickets en factures (un par client et par jour)."""
    # Clé = (date, client). On trie pour garantir lr'ordre déterministe.
    par_cle: dict[tuple[str, str], list[Ticket]] = defaultdict(list)
    for t in tickets:
        par_cle[(t.date, t.client)].append(t)

    clefs = sorted(par_cle.keys())
    factures: list[Facture] = []
    for n, (jour, client) in enumerate(clefs, start=1):
        lignes = []
        # Fusionner les lignes identiques en référence
        lignes_par_ref: dict[str, Ligne] = {}
        for t in par_cle[(jour, client)]:
            if t.reference in lignes_par_ref:
                lignes_par_ref[t.reference].quantite += t.quantite
            else:
                lignes_par_ref[t.reference] = Ligne(
                    reference=t.reference,
                    designation=t.designation,
                    quantite=t.quantite,
                    prix_unitaire=t.prix_unitaire,
                )
        for ligne in lignes_par_ref.values():
            lignes.append(ligne)
        lignes.sort(key=lambda lr: lr.reference)
        jour_clean = jour.replace("-", "")
        numero = f"FAC-{jour_clean}-{n:03d}"
        factures.append(
            Facture(numero=numero, date=jour, client=client, lignes=lignes, source_file=source_file)
        )
    return factures


def render_txt(f: Facture) -> str:
    """Facture au format texte (lisible)."""
    lignes = [
        "=" * 58,
        "  E.CARRECHAN — FACTURE",
        "=" * 58,
        f"  N°     : {f.numero}",
        f"  Date   : {f.date}",
        f"  Client : {f.client}",
        "-" * 58,
        "  Réf.          Designation                Qté    Prix HT    Total HT",
        "-" * 58,
    ]
    for lr in f.lignes:
        lignes.append(
            f"  {lr.reference:<13} {lr.designation[:28]:<28} {lr.quantite:>3}  "
            f"{lr.prix_unitaire:>7.2f}€  {lr.ht:>7.2f}€"
        )
    lignes.extend(
        [
            "-" * 58,
            f"  Sous-total HT      : {f.sous_total_ht:>10.2f} €",
            f"  TVA (20 %)          : {f.tva:>10.2f} €",
            f"  Total TTC           : {f.total_ttc:>10.2f} €",
            "=" * 58,
            f"  Source : {f.source_file}",
            f"  Checksum : {f.checksum()[:16]}…",
            "  Reçu — E.Carrechan",
            "=" * 58,
        ]
    )
    return "\n".join(lignes)


def render_html(f: Facture) -> str:
    """Facture au format HTML autonome (style inline)."""
    rows = "\n".join(
        f"<tr><td>{lr.reference}</td><td>{lr.designation}</td><td style='text-align:right'>{lr.quantite}</td>"
        f"<td style='text-align:right'>{lr.prix_unitaire:.2f} €</td><td style='text-align:right'>{lr.ht:.2f} €</td></tr>"
        for lr in f.lignes
    )
    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{f.numero}</title>
<style>
  :root {{ color-scheme: light; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; background: linear-gradient(180deg,#0b1220,#111c2e 200px,#f7f9fc 200px);
         font-family: Georgia, 'Iowan Old Style', serif; color: #0f1b2d; padding: 28px; }}
  .doc {{ max-width: 860px; margin: 0 auto; background:#fff; border-radius:18px; overflow:hidden;
        box-shadow: 0 2px 18px rgba(15,27,45,.12); border:1px solid #e3e8f0; }}
  header {{ background: linear-gradient(135deg,#0e1b2d,#16233b); color:#eaf0fb; padding:26px 34px; }}
  header h1 {{ margin:0; font-size:26px; letter-spacing:-0.01em; }}
  header p {{ margin:6px 0 0; color:#c7d3e7; font-size:13px; text-transform:uppercase; letter-spacing:0.12em; }}
  .meta {{ display:flex; gap:14px; flex-wrap:wrap; padding:18px 34px; border-bottom:1px solid #e3e8f0; background:#fafbfe; }}
  .meta div {{ display:flex; flex-direction:column; font-size:12px; color:#5b6b85; letter-spacing:0.08em; text-transform:uppercase; }}
  .meta strong {{ font-size:17px; color:#0f1b2d; margin-top:2px; }}
  table {{ width:100%; border-collapse:collapse; }}
  th {{ text-align:left; background:#f4f7fb; padding:10px 14px; font-size:11px; letter-spacing:0.14em; text-transform:uppercase; color:#5b6b85; border-bottom:1px solid #e3e8f0; }}
  td {{ padding:11px 14px; border-bottom:1px solid #eef1f6; font-size:14.5px; }}
  tr:nth-child(even) td {{ background:#fafbfe; }}
  tfoot td {{ border:none; }}
  .totals {{ display:grid; grid-template-columns:1fr auto; gap:4px 18px; background:#0e1b2d; color:#dfe7f5; padding:20px 34px; }}
  .totals div {{ display:flex; justify-content:space-between; }}
  .totals .grand {{ grid-column: 1 / -1; margin-top:8px; padding-top:12px; border-top:1px dashed #4a5876; font-size:20px; font-weight:700; color:#ffffff; }}
  footer {{ padding:14px 34px; font-size:11px; color:#8a97ad; letter-spacing:0.06em; }}
</style>
</head>
<body>
  <article class="doc">
    <header>
      <h1>E.Carrechan — Facture</h1>
      <p>Document de facturation · E.Carrechan</p>
    </header>
    <div class="meta">
      <div>Numéro<strong>{f.numero}</strong></div>
      <div>Date<strong>{f.date}</strong></div>
      <div>Client<strong>{f.client}</strong></div>
      <div>Source<strong>{f.source_file}</strong></div>
    </div>
    <table>
      <thead>
        <tr><th>Réf.</th><th>Designation</th><th style="text-align:right">Qté</th><th style="text-align:right">Prix HT</th><th style="text-align:right">Total HT</th></tr>
      </thead>
      <tbody>
        {rows}
      </tbody>
    </table>
    <div class="totals">
      <div><span>Sous-total HT</span><span>{f.sous_total_ht:.2f} €</span></div>
      <div><span>TVA (20 %)</span><span>{f.tva:.2f} €</span></div>
      <div class="grand"><span>Total TTC</span><span>{f.total_ttc:.2f} €</span></div>
    </div>
    <footer>Reçu — E.Carrechan · Checksum {f.checksum()[:16]}…</footer>
  </article>
</body>
</html>"""
