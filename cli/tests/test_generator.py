"""Tests du générateur de données (SF-01) — robustes et déterministes."""

from __future__ import annotations

import csv
import tempfile
import unittest
from pathlib import Path

from carrechan_cli.parser import parse_tickets
from carrechan_cli.sample_data import generate


class GeneratorTest(unittest.TestCase):
    """Données propres."""

    def test_clean_deterministe_et_valides(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "clean.csv"
            n = generate(p, days=2, seed=42, start_date="2026-12-01", level="clean")
            self.assertGreater(n, 0)
            tickets, issues = parse_tickets(p)
            self.assertEqual(issues, [])
            self.assertEqual(len(tickets), n)

    def test_clean_reproductible(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p1 = Path(td) / "a.csv"
            p2 = Path(td) / "b.csv"
            _ = generate(p1, days=3, seed=42)
            _ = generate(p2, days=3, seed=42)
            self.assertEqual(p1.read_bytes(), p2.read_bytes())

    def test_clean_seed_differents_differents(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p1 = Path(td) / "a.csv"
            p2 = Path(td) / "b.csv"
            _ = generate(p1, days=2, seed=1)
            _ = generate(p2, days=2, seed=2)
            self.assertNotEqual(p1.read_text(), p2.read_text())

    def test_clean_ranges_de_date_coheres(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "clean.csv"
            _ = generate(p, days=5, seed=42, start_date="2026-12-01", level="clean")
            tickets, _ = parse_tickets(p)
            for t in tickets:
                self.assertTrue(t.date.startswith("2026-12-0"))
                self.assertRegex(t.heure, r"^([01]\d|2[0-3]):[0-5]\d$")
                self.assertGreater(t.quantite, 0)

    def test_clean_montant_ttc_coherent(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "clean.csv"
            _ = generate(p, days=2, seed=42, level="clean")
            tickets, _ = parse_tickets(p)
            for t in tickets:
                recalcul = round(t.quantite * t.prix_unitaire * 1.2, 2)
                self.assertAlmostEqual(t.montant_ttc, recalcul, places=2)

    def test_champs_obligatoires_remplis(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "clean.csv"
            _ = generate(p, days=2, seed=42, level="clean")
            tickets, _ = parse_tickets(p)
            for t in tickets:
                self.assertTrue(t.caissier)
                self.assertTrue(t.client)
                self.assertTrue(t.reference)
                self.assertTrue(t.designation)
                self.assertTrue(t.categorie)


class GeneratorRaggedTest(unittest.TestCase):
    """Données irrégulières."""

    def test_ragged_contient_lignes_vides(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "ragged.csv"
            n = generate(p, days=3, seed=42, level="ragged")
            self.assertGreater(n, 0)
            content = p.read_text()
            self.assertIn("\n\n", content)

    def test_ragged_parseable_degrade_sans_crash(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "ragged.csv"
            _ = generate(p, days=3, seed=42, level="ragged", delimiter=";")
            tickets, issues = parse_tickets(p)
            self.assertGreater(len(tickets), 0)
            self.assertGreater(len(issues), 0)

    def test_ragged_peut_avoir_dates_desordonnees(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "ragged.csv"
            _ = generate(p, days=4, seed=42, level="ragged")
            with p.open(newline="", encoding="utf-8") as fh:
                rows = list(csv.DictReader(fh))
            dates = [r["date"] for r in rows if r["date"].strip()]
            if len(dates) > 2:
                # au moins, les dates sont dans une plage cohérente (sans crash)
                self.assertTrue(all(len(d) == 10 for d in dates))


class GeneratorMessyTest(unittest.TestCase):
    """Données sales — on ne croit rien, on observe."""

    def test_messy_contient_erreurs(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "messy.csv"
            _ = generate(p, days=2, seed=42, level="messy")
            tickets, issues = parse_tickets(p)
            self.assertGreater(len(issues), 5)

    def test_messy_contient_doublon(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "messy.csv"
            _ = generate(p, days=2, seed=42, level="messy")
            content = p.read_text()
            rows = [line for line in content.splitlines() if line.strip()]
            # au moins une ligne dupliquée
            self.assertLess(len(set(rows)), len(rows))

    def test_messy_contient_lignes_vides(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "messy.csv"
            _ = generate(p, days=2, seed=42, level="messy")
            self.assertIn("\n\n", p.read_text())

    def test_messy_parse_sans_crash(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "messy.csv"
            _ = generate(p, days=3, seed=42, level="messy")
            tickets, _ = parse_tickets(p)
            self.assertGreater(len(tickets), 0)


class GeneratorDelimitersTest(unittest.TestCase):
    """Séparateurs supportés : virgule, point-virgule, tabulation, pipe."""

    def test_virgule(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "c.csv"
            _ = generate(p, days=1, seed=42, level="clean", delimiter=",")
            self.assertIn(",", p.read_text())

    def test_point_virgule(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "c.csv"
            _ = generate(p, days=1, seed=42, level="clean", delimiter=";")
            self.assertIn(";", p.read_text())
            tickets, _ = parse_tickets(p)
            self.assertGreater(len(tickets), 0)

    def test_pipe(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "c.csv"
            _ = generate(p, days=1, seed=42, level="clean", delimiter="|")
            tickets, _ = parse_tickets(p)
            self.assertGreater(len(tickets), 0)

    def test_tabulation(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "c.csv"
            _ = generate(p, days=1, seed=42, level="clean", delimiter="\t")
            tickets, _ = parse_tickets(p)
            self.assertGreater(len(tickets), 0)

    def test_invalid_delimiter_rejete(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError):
                generate(Path(td) / "c.csv", days=1, level="clean", delimiter="X")

    def test_invalid_level_rejete(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError):
                generate(Path(td) / "c.csv", days=1, level="super-clean")


if __name__ == "__main__":
    unittest.main()
