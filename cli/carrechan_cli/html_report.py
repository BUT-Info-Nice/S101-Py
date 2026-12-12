"""Rendu HTML générique pour les rapports du CLI (SF-03 à SF-05)."""

from __future__ import annotations

import html
from typing import Any

_STYLE = """
body { margin:0; background:linear-gradient(180deg,#0b1220,#111c2e 240px,#f7f9fc 240px); font-family:Georgia,'Times New Roman',serif; color:#0f1b2d; padding:28px; }
.card { max-width:920px; margin:0 auto; background:#fff; border-radius:16px; box-shadow:0 2px 16px rgba(15,27,45,.10); overflow:hidden; border:1px solid #e3e8f0; }
header { background:linear-gradient(135deg,#0e1b2d,#16233b); color:#eaf0fb; padding:26px 32px; }
header h1 { margin:0; font-size:26px; letter-spacing:-0.01em; }
header p { margin:6px 0 0; color:#c7d3e7; font-size:11px; letter-spacing:0.16em; text-transform:uppercase; }
.meta { display:flex; gap:18px; flex-wrap:wrap; padding:16px 32px; border-bottom:1px solid #e3e8f0; background:#fafbfe; font-size:13px; color:#5b6b85; }
.meta div strong { display:block; color:#0f1b2d; font-size:15px; margin-top:2px; }
table { width:100%; border-collapse:collapse; font-size:14px; }
tbody tr:nth-child(even) { background:#f7f9fc; }
th, td { padding:9px 14px; border-bottom:1px solid #eef1f6; text-align:left; }
thead th { position:sticky; top:0; background:#eef1f7; font-size:11px; letter-spacing:0.12em; text-transform:uppercase; color:#5b6b85; }
footer { padding:14px 32px; color:#8a97ad; font-size:11px; letter-spacing:0.08em; background:#fafbfe; }
.section { padding:18px 32px 6px; }
.section h3 { margin:0 0 8px; font-size:16px; color:#16233b; letter-spacing:0.04em; text-transform:uppercase; }
"""


def _table(rows: list[dict]) -> str:
    if not rows:
        return "<p><em>Aucune ligne.</em></p>"
    cols = list(rows[0].keys())
    head = "".join(f"<th>{html.escape(str(c))}</th>" for c in cols)
    body: list[str] = []
    for r in rows:
        cells = []
        for c in cols:
            v = r.get(c, "")
            if isinstance(v, float):
                v = f"{v:.2f} €"
            cells.append(f"<td>{html.escape(str(v))}</td>")
        body.append("<tr>" + "".join(cells) + "</tr>")
    return f"<table><thead><tr>{head}</tr></thead><tbody>{''.join(body)}</tbody></table>"


def render_report_html(title: str, rapports: Any, source_file: str = "") -> str:  # noqa: C901
    """Construit une page autonome à partir d'un dict rapport ou d'une liste."""
    if isinstance(rapports, dict):
        rapports = [rapports]
    parts = []
    for r in rapports:
        if isinstance(r, dict) and "type" in r:
            rtype = r.get("type", "rapport")
            periode = r.get("periode", "")
            source = r.get("source", source_file)
            title_r = f"{rtype.replace('_', ' ').title()} — {periode}"
            meta = []
            if "tickets" in r:
                meta.append(("Tickets", r["tickets"]))
            if "total_ht" in r:
                meta.append(("Total HT", f"{r.get('total_ht', 0):.2f} €"))
            if "total_ttc" in r:
                meta.append(("Total TTC", f"{r.get('total_ttc', 0):.2f} €"))
            if "jours" in r:
                meta.append(("Jours", r["jours"]))
            if "tva" in r:
                meta.append(("TVA", f"{r.get('tva', 0):.2f} €"))
            meta_html = "".join(
                f"<div>{k}<strong>{html.escape(str(v))}</strong></div>" for k, v in meta
            )
            sections = []
            if isinstance(r.get("par_categorie"), list) and r["par_categorie"]:
                sections.append(
                    '<div class="section"><h3>Ventes par catégorie</h3>'
                    + _table(r["par_categorie"])
                    + "</div>"
                )
            if isinstance(r.get("top_references"), list) and r["top_references"]:
                sections.append(
                    '<div class="section"><h3>Top références</h3>'
                    + _table(r["top_references"])
                    + "</div>"
                )
            if isinstance(r.get("lignes"), list) and r["lignes"]:
                sections.append(
                    '<div class="section"><h3>Lignes (stock)</h3>' + _table(r["lignes"]) + "</div>"
                )
            if isinstance(r.get("niveaux"), dict) and r["niveaux"]:
                niv = [{"reference": k, "quantite": v} for k, v in r["niveaux"].items()]
                sections.append(
                    '<div class="section"><h3>Niveaux de stock</h3>' + _table(niv) + "</div>"
                )
            # Fallback : si aucun tableau de détail n'a été fourni (ex. rapports
            # de type compta_sem sans catégories), afficher un résumé tabulaire
            # des clés scalaires arrondies pour ne pas produire une carte vide.
            if not sections:
                rows = []
                for k, v in r.items():
                    if k in (
                        "type",
                        "periode",
                        "source",
                        "meta",
                    ) or isinstance(v, (list, dict)):
                        continue
                    if isinstance(v, float):
                        v = f"{v:.2f} €"
                    if v not in ("", None):
                        rows.append({"clé": k, "valeur": v})
                if rows:
                    sections.append(
                        '<div class="section"><h3>Détails</h3>' + _table(rows) + "</div>"
                    )
            source_html = f"<small>Source : {html.escape(source)}</small>" if source else ""
            parts.append(f"""
  <article class="card">
    <header><h1>{html.escape(title_r)}</h1><p>Rapport E.Carrechan · {html.escape(source_file)}</p></header>
    <div class="meta">{meta_html}</div>
    {source_html}
    {"".join(sections)}
  </article>""")
    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<style>{_STYLE}</style>
</head>
<body>
{"".join(parts)}
</body>
</html>"""
