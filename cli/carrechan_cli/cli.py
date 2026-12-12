"""CLI principal — `carrechan`.

Commandes : gen · compta-jour · compta-sem · stock-jour · stock-sem · factures · sync
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from datetime import datetime
from pathlib import Path

from . import __version__
from .factures import build_factures, render_html, render_txt
from .html_report import render_report_html
from .parser import CsvParseError, parse_tickets
from .reports import compta_jour, compta_sem, stock_jour, stock_sem
from .sample_data import generate
from .sync import sync_file

LOG_DIR = Path(__file__).resolve().parent.parent.parent / "output" / "logs"


def _setup_logger(verbose: bool) -> logging.Logger:
    logger = logging.getLogger("carrechan")
    logger.setLevel(logging.INFO if verbose else logging.WARNING)
    logger.propagate = False
    if logger.handlers:
        return logger
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(logging.Formatter("[%(levelname)s] %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO if verbose else logging.CRITICAL)
    return logger


def _log_file(message: str) -> None:
    """Écrit un message dans output/logs/ (traçabilité)."""
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        log_file = LOG_DIR / f"run-{stamp}.log"
        with log_file.open("a", encoding="utf-8") as fh:
            fh.write(f"[{stamp}] {message}\n")
    except OSError:
        pass


def _row(cells, widths) -> str:
    parts = []
    for w, c in zip(widths, cells, strict=True):
        parts.append(str(c)[: w + 4].ljust(w))
    return "  " + " | ".join(parts)


def _table_txt(rapport: dict) -> list[str]:
    """Tableaux texte : par_categorie / top_references / lignes / niveaux."""
    sections = []
    if rapport.get("par_categorie"):
        sections.append("  -- Ventes par catégorie ----------------------------------")
        sections.append(_row(["Catégorie", "Quantité", "HT", "TTC"], [22, 10, 12, 12]))
        sections.append(_row(["-" * 22, "-" * 10, "-" * 12, "-" * 12], [22, 10, 12, 12]))
        for r in rapport["par_categorie"]:
            sections.append(
                _row(
                    [
                        r.get("categorie", ""),
                        r.get("quantite", 0),
                        f"{r.get('ht', 0):.2f} €",
                        f"{r.get('ttc', 0):.2f} €",
                    ],
                    [22, 10, 12, 12],
                )
            )
    if rapport.get("top_references"):
        sections.append("  -- Top références --------------------------------------")
        sections.append(_row(["Réf.", "Designation", "Quantité", "HT"], [12, 32, 10, 12]))
        sections.append(_row(["-" * 12, "-" * 32, "-" * 10, "-" * 12], [12, 32, 10, 12]))
        for r in rapport["top_references"]:
            sections.append(
                _row(
                    [
                        r.get("reference", ""),
                        r.get("designation", ""),
                        r.get("quantite", 0),
                        f"{r.get('ht', 0):.2f} €",
                    ],
                    [12, 32, 10, 12],
                )
            )
    if rapport.get("lignes"):
        sections.append("  -- Lignes (stock) --------------------------------------")
        entetes = ["Réf.", "Designation", "Catégorie", "Quantité", "HT"]
        largeurs = [12, 30, 20, 10, 12]
        sections.append(_row(entetes, largeurs))
        sections.append(_row(["-" * w for w in largeurs], largeurs))
        for r in rapport["lignes"]:
            sections.append(
                _row(
                    [
                        r.get("reference", ""),
                        r.get("designation", ""),
                        r.get("categorie", ""),
                        r.get("quantite", 0),
                        f"{r.get('ht', 0):.2f} €",
                    ],
                    [12, 30, 20, 10, 12],
                )
            )
    if rapport.get("niveaux"):
        niveaux = rapport["niveaux"]
        sections.append("  -- Niveaux de stock -----------------------------------")
        sections.append(_row(["Réf.", "Quantité"], [14, 12]))
        sections.append(_row(["-" * 14, "-" * 12], [14, 12]))
        for k, v in sorted(niveaux.items()):
            sections.append(_row([k, v], [14, 12]))
    return sections


def _print_rapport_txt(rapport: dict) -> str:
    """Rendu texte structuré d'un rapport."""
    lines = ["=" * 72, f"  {rapport.get('type', 'rapport').upper()} — {rapport.get('periode', '')}"]
    source = rapport.get("source") or rapport.get("source_file") or ""
    if source:
        lines.append(f"  source : {source}")
    lines.append("")
    skip = (
        "type",
        "periode",
        "source",
        "source_file",
        "par_categorie",
        "top_references",
        "lignes",
        "niveaux",
        "meta",
    )
    for k, v in rapport.items():
        if k in skip:
            continue
        if isinstance(v, (dict, list)):
            continue
        lines.append(f"  {k:<28} {v}")
    lines.extend(_table_txt(rapport))
    lines.append("=" * 72)
    return "\n".join(lines)


def _write_output(text: str, out: str | None) -> None:
    if out:
        out_path = Path(out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(text, encoding="utf-8")
        print(f"→ écrit : {out_path}", file=sys.stderr)
    else:
        print(text)


def _collect_csv_files(args: argparse.Namespace) -> list[Path]:
    p = Path(args.input)
    if p.is_file():
        return [p]
    if p.is_dir():
        return sorted(p.rglob("*.csv"))
    raise SystemExit(f"Entrée introuvable : {p}")


def cmd_gen(args: argparse.Namespace) -> int:
    total = generate(
        args.file,
        days=args.days,
        seed=args.seed,
        start_date=args.start,
        level=args.level,
        delimiter="\\t" if args.delimiter == "\\t" else args.delimiter,
        rows_per_day=args.rows_per_day,
        catalogue=args.catalogue,
    )
    print(f"✓ {total} lignes écrites dans {args.file}", file=sys.stderr)
    _log_file(f"gen: {total} lignes → {args.file} ({args.level})")
    return 0


def cmd_compta_jour(args: argparse.Namespace) -> int:
    files = _collect_csv_files(args)
    tickets, issues = parse_tickets(files[0], strict=args.strict)
    if issues:
        print(f"⚠ {len(issues)} problème(s) (tolérant) :", file=sys.stderr)
        for i in issues[:10]:
            print(f"  · ligne {i.row} : {i.message}", file=sys.stderr)
    rapport = compta_jour(tickets, str(files[0]))
    if args.format == "json":
        _write_output(json.dumps(rapport, indent=2, ensure_ascii=False, sort_keys=True), args.out)
    elif args.format == "html":
        _write_output(render_report_html("compta-jour", rapport, str(files[0])), args.out)
    else:
        _write_output(_print_rapport_txt(rapport), args.out)
    _log_file(f"compta-jour: {files[0]} ({rapport['tickets']} tickets)")
    return 0


def cmd_compta_sem(args: argparse.Namespace) -> int:
    files = _collect_csv_files(args)
    # Fusionner tous les fichiers
    all_tickets = []
    for f in files:
        ts, _ = parse_tickets(f)
        all_tickets.extend(ts)
    rapports = compta_sem(
        all_tickets, str(files[0]) if len(files) == 1 else ", ".join(str(f) for f in files)
    )
    if args.format == "json":
        _write_output(json.dumps(rapports, indent=2, ensure_ascii=False, sort_keys=True), args.out)
    elif args.format == "html":
        _write_output(render_report_html("compta-sem", rapports, str(files[0])), args.out)
    else:
        _write_output("\n\n".join(_print_rapport_txt(r) for r in rapports), args.out)
    _log_file(f"compta-sem: {len(files)} fichier(s) → {len(rapports)} semaine(s)")
    return 0


def cmd_stock_jour(args: argparse.Namespace) -> int:
    files = _collect_csv_files(args)
    tickets, issues = parse_tickets(files[0], strict=args.strict)
    if issues:
        print(f"⚠ {len(issues)} problème(s) (tolérant)", file=sys.stderr)
    rapport = stock_jour(tickets, str(files[0]))
    if args.format == "json":
        _write_output(json.dumps(rapport, indent=2, ensure_ascii=False, sort_keys=True), args.out)
    elif args.format == "html":
        _write_output(render_report_html("stock-jour", rapport, str(files[0])), args.out)
    else:
        _write_output(_print_rapport_txt(rapport), args.out)
    _log_file(f"stock-jour: {files[0]}")
    return 0


def cmd_stock_sem(args: argparse.Namespace) -> int:
    files = _collect_csv_files(args)
    all_tickets = []
    for f in files:
        ts, _ = parse_tickets(f)
        all_tickets.extend(ts)
    rapports = stock_sem(
        all_tickets, str(files[0]) if len(files) == 1 else ", ".join(str(f) for f in files)
    )
    if args.format == "json":
        _write_output(json.dumps(rapports, indent=2, ensure_ascii=False, sort_keys=True), args.out)
    elif args.format == "html":
        _write_output(render_report_html("stock-sem", rapports, str(files[0])), args.out)
    else:
        _write_output("\n\n".join(_print_rapport_txt(r) for r in rapports), args.out)
    _log_file(f"stock-sem: {len(files)} fichier(s) → {len(rapports)} semaine(s)")
    return 0


def cmd_factures(args: argparse.Namespace) -> int:
    files = _collect_csv_files(args)
    tickets, issues = parse_tickets(files[0], strict=args.strict)
    if issues:
        print(f"⚠ {len(issues)} problème(s) (tolérant)", file=sys.stderr)
    factures = build_factures(tickets, str(files[0]))
    out_dir = Path(args.out) if args.out else Path("output") / "factures"
    out_dir.mkdir(parents=True, exist_ok=True)
    written = 0
    for f in factures:
        if args.format in ("txt", "both"):
            (out_dir / f"{f.numero}.txt").write_text(render_txt(f), encoding="utf-8")
            written += 1
        if args.format in ("html", "both"):
            (out_dir / f"{f.numero}.html").write_text(render_html(f), encoding="utf-8")
            written += 1
    # index.json — idempotent (checksums)
    index = {"factures": [f.to_dict() for f in factures]}
    (out_dir / "index.json").write_text(
        json.dumps(index, indent=2, ensure_ascii=False, sort_keys=True), encoding="utf-8"
    )
    if not args.silent:
        print(f"✓ {len(factures)} facture(s) générée(s) dans {out_dir}/ ({written} fichier(s))")
    _log_file(f"factures: {files[0]} → {len(factures)} facture(s)")
    return 0


def cmd_sync(args: argparse.Namespace) -> int:
    files = _collect_csv_files(args)
    print(f"→ Sync {files[0]} → {args.backend} (timeout {args.timeout}s)", file=sys.stderr)
    result = sync_file(files[0], args.backend, timeout=args.timeout)
    if result.get("ok"):
        body = result.get("response", {})
        msg = (
            f"✓ sync OK — {body.get('created', '?')} créées, "
            f"{body.get('updated', '?')} mises à jour, "
            f"{body.get('skipped', '?')} doublons ignorés"
        )
        print(msg)
        _log_file(f"sync OK {files[0]} → {args.backend}")
        _log_file(json.dumps(result.get("response", {}), ensure_ascii=False))
        return 0
    err = result.get("error", "erreur inconnue")
    detail = result.get("detail", "")
    print(f"✗ sync échouée : {err}" + (f" — {detail}" if detail else ""), file=sys.stderr)
    _log_file(f"sync échec {files[0]} : {err}")
    return 1


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="carrechan",
        description="CLI E.Carrechan — reprise après la panne de base de données.",
    )
    p.add_argument("--version", action="version", version=f"carrechan {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    g = sub.add_parser("gen", help="Générer un fichier CSV de tickets réaliste (SF-01)")
    g.add_argument("--file", required=True, help="Chemin du CSV généré")
    g.add_argument("--days", type=int, default=5, help="Nombre de jours (défaut: 5)")
    g.add_argument("--seed", type=int, default=42, help="Graine aléatoire (défaut: 42)")
    g.add_argument("--start", default="2026-12-01", help="Date de début (ISO)")
    g.add_argument(
        "--level",
        choices=["clean", "ragged", "messy"],
        default="clean",
        help="Niveau de qualité des données (défaut: clean)",
    )
    g.add_argument(
        "--delimiter",
        choices=[",", ";", "\t", "|"],
        default=",",
        help="Séparateur (défaut: virgule)",
    )
    g.add_argument(
        "--rows-per-day", type=int, default=32, help="Longueur moyenne/jour (défaut: 32)"
    )
    g.add_argument(
        "--catalogue",
        choices=["mixte", "alimentaire"],
        default="mixte",
        help="Catalogue produits (défaut: mixte). 'alimentaire' = entreprises alimentaires",
    )
    g.set_defaults(func=cmd_gen)

    cj = sub.add_parser("compta-jour", help="Bilan comptable journalier (SF-03)")
    cj.add_argument("input", help="Fichier CSV de tickets")
    cj.add_argument("--format", choices=["txt", "json", "html"], default="txt")
    cj.add_argument("--out", help="Fichier de sortie (défaut: stdout)")
    cj.add_argument("--strict", action="store_true", help="Refuser les lignes invalides")
    cj.set_defaults(func=cmd_compta_jour)

    cs = sub.add_parser("compta-sem", help="Bilan comptable hebdomadaire (SF-04)")
    cs.add_argument("input", help="Dossier ou fichier CSV")
    cs.add_argument("--format", choices=["txt", "json", "html"], default="txt")
    cs.add_argument("--out", help="Fichier de sortie")
    cs.add_argument("--strict", action="store_true", help="Refuser les lignes invalides")
    cs.set_defaults(func=cmd_compta_sem)

    sj = sub.add_parser("stock-jour", help="Sorties de stock journaliers (SF-05)")
    sj.add_argument("input", help="Fichier CSV de tickets")
    sj.add_argument("--format", choices=["txt", "json", "html"], default="txt")
    sj.add_argument("--out", help="Fichier de sortie")
    sj.add_argument("--strict", action="store_true")
    sj.set_defaults(func=cmd_stock_jour)

    ss = sub.add_parser("stock-sem", help="Sorties de stock hebdomadaires (SF-05)")
    ss.add_argument("input", help="Dossier ou fichier CSV")
    ss.add_argument("--format", choices=["txt", "json", "html"], default="txt")
    ss.add_argument("--out")
    ss.add_argument("--strict", action="store_true")
    ss.set_defaults(func=cmd_stock_sem)

    f = sub.add_parser("factures", help="Générer les factures (txt + html) (SF-06)")
    f.add_argument("input", help="Fichier CSV de tickets")
    f.add_argument("--format", choices=["txt", "html", "both"], default="both")
    f.add_argument("--out", help="Dossier de sortie (défaut: output/factures/)")
    f.add_argument("--strict", action="store_true")
    f.add_argument("--silent", action="store_true")
    f.set_defaults(func=cmd_factures)

    s = sub.add_parser("sync", help="Synchroniser CLI → backend Django (SF-07)")
    s.add_argument("input", help="Fichier CSV de tickets")
    s.add_argument("--backend", default="http://127.0.0.1:8000", help="URL du backend")
    s.add_argument("--timeout", type=float, default=10.0, help="Timeout en seconde")
    s.add_argument("--strict", action="store_true")
    s.set_defaults(func=cmd_sync)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    _setup_logger(getattr(args, "verbose", False))
    try:
        return int(args.func(args))
    except CsvParseError as e:
        print(f"✗ entrée refusée : {e}", file=sys.stderr)
        for issue in e.issues[:10]:
            print(f"  · ligne {issue.row} : {issue.message}", file=sys.stderr)
        return 2
    except FileNotFoundError as e:
        print(f"✗ {e}", file=sys.stderr)
        return 2
    except Exception as e:  # noqa: BLE001
        print(f"✗ erreur inattendue : {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
