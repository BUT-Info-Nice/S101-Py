"""Lecteur et validateur de fichiers de tickets CSV (SF-02) — robuste et pro.

Garanties :
- Auto-détection du séparateur (`delimiter=None` → `,`/`;`/`\\t`/`|` par comptage).
- BOM UTF-8 (utf-8-sig).
- Lignes vides ignorées ; rangées ragées (cellules manquantes) ou en trop
  sont signalées (et consignées dans le log).
- Mode tolérant (défaut) : continue et conserve les lignes problématiques.
- Mode strict : toute ligne invalide fait lever `CsvParseError`.

Retour : (liste des `Ticket` valides, liste des problèmes de validation).
"""

from __future__ import annotations

import csv
import datetime
import re
from dataclasses import dataclass, field
from pathlib import Path

TVA_RATE = 0.2  # 5 % TVA réduit → TTC = HT × 1.2 (voir CDC §5.5)

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
HEURE_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
REQUIRED_COLUMNS = {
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
}
_DELIMITERS = [",", ";", "\t", "|"]


@dataclass(frozen=True, slots=True)
class Ticket:
    """Une ligne de ticket (montant TTC et TVA = 20 %)."""

    date: str  # YYYY-MM-DD
    heure: str  # HH:MM
    caissier: str
    client: str
    reference: str
    designation: str
    categorie: str
    quantite: int
    prix_unitaire: float  # HT, €/unité
    montant_ttc: float  # TTC fourni (non recalculé)

    @property
    def ht(self) -> float:
        return self.quantite * self.prix_unitaire

    @property
    def tva(self) -> float:
        return round(self.ht * TVA_RATE, 2)

    @property
    def total_ttc(self) -> float:
        """Recalculé : HT × 1.2 (plutôt que le montant fourni)."""
        return round(self.ht * (1.0 + TVA_RATE), 2)

    def iso_week(self) -> str:
        d = datetime.date.fromisoformat(self.date)
        iso = d.isocalendar()
        return f"{iso.year}-W{iso.week:02d}"


@dataclass(frozen=True, slots=True)
class ValidationIssue:
    row: int  # 1-based line number in the CSV (header = 1)
    field: str
    message: str


@dataclass(slots=True)
class CsvParseError(Exception):
    issues: list[ValidationIssue] = field(default_factory=list)

    def __str__(self) -> str:
        return f"{len(self.issues)} ligne(s) invalide(s)"


def detect_delimiter(path: str | Path, sample_bytes: int = 8192) -> str:
    """Détecte le séparateur par comptage simple (déterministe)."""
    path = Path(path)
    with path.open("r", newline="", encoding="utf-8-sig") as fh:
        sample = fh.read(sample_bytes)
    counts = {d: sample.count(d) for d in _DELIMITERS}
    if not counts or max(counts.values()) == 0:
        return ","
    best = max(counts.values())
    for d, c in counts.items():
        if c == best:
            return d
    return ","


def _parse_qte(raw: dict, line_no: int):
    issues: list[ValidationIssue] = []
    v = (raw.get("quantite") or "").strip()
    try:
        q = int(v)
        if q <= 0:
            issues.append(ValidationIssue(line_no, "quantite", "quantité <= 0"))
    except ValueError:
        issues.append(ValidationIssue(line_no, "quantite", f"quantité non entière ('{v}')"))
        q = 0
    return q, issues


def _parse_prix(raw: dict, line_no: int):
    issues: list[ValidationIssue] = []
    v = (raw.get("prix_unitaire") or "").strip()
    try:
        p = float(v)
        if p < 0:
            issues.append(ValidationIssue(line_no, "prix_unitaire", "prix unitaire négatif"))
    except ValueError:
        issues.append(ValidationIssue(line_no, "prix_unitaire", f"prix invalide ('{v}')"))
        p = 0.0
    return p, issues


def _parse_ttc(raw: dict, line_no: int):
    issues: list[ValidationIssue] = []
    v = (raw.get("montant_ttc") or "").strip()
    try:
        m = float(v)
    except ValueError:
        issues.append(ValidationIssue(line_no, "montant_ttc", f"montant TTC invalide ('{v}')"))
        m = 0.0
    return m, issues


def _parse_row(raw: dict, line_no: int) -> tuple[Ticket | None, list[ValidationIssue]]:
    """Parse une ligne brute → ticket (tolérant)."""
    issues: list[ValidationIssue] = []
    valeur_date = raw.get("date", "").strip()
    valeur_heure = raw.get("heure", "").strip()
    date_ok = False
    if DATE_RE.match(valeur_date):
        try:
            datetime.date.fromisoformat(valeur_date)
            date_ok = True
        except ValueError:
            date_ok = False
    if not date_ok:
        issues.append(ValidationIssue(line_no, "date", f"date invalide ('{valeur_date}')"))
    if not HEURE_RE.match(valeur_heure):
        issues.append(ValidationIssue(line_no, "heure", f"heure invalide ('{valeur_heure}')"))
    for champ in ("caissier", "client", "reference", "designation", "categorie"):
        if not (raw.get(champ) or "").strip():
            issues.append(ValidationIssue(line_no, champ, f"champ obligatoire manquant : {champ}"))
    quantite, q_issues = _parse_qte(raw, line_no)
    prix, p_issues = _parse_prix(raw, line_no)
    montant_ttc, m_issues = _parse_ttc(raw, line_no)
    issues.extend(q_issues + p_issues + m_issues)
    if not issues and montant_ttc > 0:
        recalcule = round(quantite * prix * (1 + TVA_RATE), 2)
        if abs(montant_ttc - recalcule) > 0.05:
            msg = f"TTC fourni ({montant_ttc:.2f}) ≠ recalculé ({recalcule:.2f})"
            issues.append(ValidationIssue(line_no, "montant_ttc", msg))
    try:
        ticket = Ticket(
            date=valeur_date,
            heure=valeur_heure,
            caissier=raw.get("caissier") or "?",
            client=raw.get("client") or "?",
            reference=raw.get("reference") or "?",
            designation=raw.get("designation") or "?",
            categorie=raw.get("categorie") or "?",
            quantite=quantite,
            prix_unitaire=prix,
            montant_ttc=montant_ttc,
        )
    except Exception:  # noqa: BLE001 — ligne dégradée
        return None, issues

    return ticket, issues


def parse_tickets(
    path: str | Path,
    strict: bool = False,
    delimiter: str | None = None,
) -> tuple[list[Ticket], list[ValidationIssue]]:
    """Parse un fichier CSV → (tickets valides, problèmes)."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"Fichier introuvable : {path}")

    sep = delimiter or detect_delimiter(path)
    tickets: list[Ticket] = []
    issues: list[ValidationIssue] = []

    with path.open("r", newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh, delimiter=sep, restval="", strict=False)
        # En-tête obligatoire — colonnes manquantes → CsvParseError
        missing = REQUIRED_COLUMNS - set(reader.fieldnames or [])
        if missing:
            raise CsvParseError(
                [ValidationIssue(0, "en-tête", f"colonnes manquantes : {sorted(missing)}")]
            )

        for line_no, raw in enumerate(reader, start=2):  # ligne 1 = en-tête
            # Ligne entièrement vide (ligne blanche) — ignorée silencieusement
            if not any((v or "").strip() for v in raw.values() if v is not None):
                continue
            # Colonnes de débordement (ragged) — extraites avant le cleanup
            extra_cols = raw.get(None)
            raw = {k: (v or "") for k, v in raw.items() if k is not None}
            ticket, row_issues = _parse_row(raw, line_no)
            if extra_cols:
                n = len(extra_cols) if isinstance(extra_cols, list) else 1
                row_issues.append(
                    ValidationIssue(line_no, "rangée", f"{n} valeur(s) extra en trop")
                )
            issues.extend(row_issues)
            if strict and row_issues:
                continue  # refusée — exception levée en fin
            if ticket is not None:
                tickets.append(ticket)

        if strict and issues:
            raise CsvParseError(issues)

        return tickets, issues
