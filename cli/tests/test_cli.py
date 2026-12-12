"""Tests unitaires du CLI E.Carrechan (stdlib uniquement — unittest)."""

from __future__ import annotations

import json
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from carrechan_cli.factures import build_factures, render_html, render_txt
from carrechan_cli.parser import CsvParseError, parse_tickets
from carrechan_cli.reports import compta_jour, compta_sem, stock_jour, stock_sem
from carrechan_cli.sample_data import generate
from carrechan_cli.sync import build_payload, push


class SampleDataTest(unittest.TestCase):
    def test_generate_deterministe_et_parse(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "exemple.csv"
            total = generate(p, days=3, seed=42, start_date="2026-12-01")
            self.assertGreater(total, 0)
            content1 = p.read_text()
            p2 = Path(tmp) / "exemple2.csv"
            _ = generate(p2, days=3, seed=42, start_date="2026-12-01")
            content2 = p2.read_text()
            self.assertEqual(content1, content2)  # déterministe
            tickets, issues = parse_tickets(p)
            self.assertEqual(issues, [])
            self.assertEqual(len(tickets), total)

    def test_generate_seed_diferente(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "a.csv"
            _ = generate(p, days=2, seed=1)
            first = p.read_text().splitlines()[2:4]
            p2 = Path(tmp) / "b.csv"
            _ = generate(p2, days=2, seed=2)
            second = p2.read_text().splitlines()[2:4]
            self.assertNotEqual(first, second)


class ParserTest(unittest.TestCase):
    def test_en_tete_manquant_leve_erreur(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "bad.csv"
            p.write_text("date,heure,caissier\n2026-12-01,08:00,A. MARTIN\n")
            with self.assertRaises(CsvParseError):
                parse_tickets(p)

    def test_ligne_invalide_tolree_en_mode_tolerant(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "line.csv"
            p.write_text(
                "date,heure,caissier,client,reference,designation,categorie,quantite,prix_unitaire,montant_ttc\n"
                "2026-12-01,08:00,A. MARTIN,Client-01,ART-001,Lait 1L,Alimentation,2,1.20,2.88\n"
                "INVALID,99:99,A. MARTIN,Client-01,ART-001,Lait 1L,Alimentation,-1,1.20,2.88\n"
            )
            tickets, issues = parse_tickets(p)
            self.assertEqual(len(tickets), 2)  # tolérant → conserve les lignes
            self.assertGreaterEqual(len(issues), 1)

    def test_strict_refuse_les_lignes_invalides(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "line.csv"
            p.write_text(
                "date,heure,caissier,client,reference,designation,categorie,quantite,prix_unitaire,montant_ttc\n"
                "INVALID,99:99,A. MARTIN,Client-01,ART-001,Lait 1L,Alimentation,2,1.20,2.88\n"
            )
            with self.assertRaises(CsvParseError):
                parse_tickets(p, strict=True)


class ReportsTest(unittest.TestCase):
    def _generer(self, tmp: Path, jours: int = 3) -> Path:
        p = tmp / "exemple.csv"
        _ = generate(p, days=jours, seed=7, start_date="2026-12-01")
        return p

    def test_compta_jour_totaux(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = self._generer(Path(td))
            tickets, _ = parse_tickets(p)
            r = compta_jour(tickets, str(p))
            self.assertGreater(r["tickets"], 0)
            self.assertEqual(r["total_ht"], round(sum(t.ht for t in tickets), 2))
            self.assertEqual(r["total_ttc"], round(sum(t.total_ttc for t in tickets), 2))
            self.assertTrue(r["par_categorie"])

    def test_compta_sem_groupe_par_semaine(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = self._generer(Path(td), jours=8)
            tickets, _ = parse_tickets(p)
            rapports = compta_sem(tickets, str(p))
            self.assertGreaterEqual(len(rapports), 1)
            for r in rapports:
                self.assertIn("-W", r["periode"])
                self.assertGreaterEqual(r["jours"], 1)

    def test_stock_jour_agregue_quantite(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = self._generer(Path(td))
            tickets, _ = parse_tickets(p)
            r = stock_jour(tickets, str(p))
            self.assertEqual(r["total_quantite"], sum(t.quantite for t in tickets))
            self.assertTrue(r["lignes"])

    def test_stock_sem_par_semaine(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = self._generer(Path(td), jours=8)
            tickets, _ = parse_tickets(p)
            rapports = stock_sem(tickets, str(p))
            self.assertGreaterEqual(len(rapports), 1)


class FacturesTest(unittest.TestCase):
    def test_numero_et_checksum_deterministe(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "exemple.csv"
            _ = generate(p, days=2, seed=11, start_date="2026-12-01")
            tickets, _ = parse_tickets(p)
            f1 = build_factures(tickets, str(p))
            f2 = build_factures(tickets, str(p))
            self.assertEqual(len(f1), len(f2))
            for x, y in zip(f1, f2, strict=True):
                self.assertEqual(x.checksum(), y.checksum())
                self.assertEqual(x.numero, y.numero)

    def test_txt_et_html_contiennent_numero(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "exemple.csv"
            _ = generate(p, days=1, seed=5, start_date="2026-12-01")
            tickets, _ = parse_tickets(p)
            factures = build_factures(tickets, str(p))
            for f in factures:
                self.assertIn(f.numero, render_txt(f))
                h = render_html(f)
                self.assertIn(f.numero, h)
                self.assertIn("<!DOCTYPE html>", h)


class SyncTest(unittest.TestCase):
    def test_build_payload_structure(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "exemple.csv"
            _ = generate(p, days=2, seed=7, start_date="2026-12-01")
            payload = build_payload(p)
            self.assertIn("factures", payload)
            self.assertIn("rapports", payload)
            self.assertGreater(len(payload["factures"]), 0)
            for f in payload["factures"]:
                self.assertIn("checksum", f)
                self.assertIn("numero", f)

    def test_push_vers_serveur_local(self) -> None:
        # Serveur HTTP minimal pour vérifier que l'envoi réussit
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:  # noqa: N802
                length = int(self.headers.get("Content-Length", 0))
                self.rfile.read(length)
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(
                    json.dumps(
                        {"created": 1, "updated": 0, "skipped": 0, "received": True}
                    ).encode()
                )

            def log_message(self, *a):  # noqa: N802
                pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            port = server.server_address[1]
            with tempfile.TemporaryDirectory() as td:
                p = Path(td) / "exemple.csv"
                _ = generate(p, days=1, seed=5, start_date="2026-12-01")
                payload = build_payload(p)
                result = push(f"http://127.0.0.1:{port}", payload, timeout=5.0)
                self.assertTrue(result["ok"], result.get("error"))
                self.assertIn("response", result)
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
