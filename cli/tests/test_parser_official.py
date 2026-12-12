"""Tests professionnels du parseur — RFC 4180 + cas métier.

Couverture :
- RFC 4180 (RFC 4180 + parsing strict des séparateurs, quoting, CR/LF)
- BOM UTF-8
- Séparateurs auto-détectés (`,` `;` `\\t` `|`)
- Lignes ragées (cellules manquantes / en trop), lignes vides
- Quoting correct : virgules/sauts de ligne internes, guillemets doublés
- Fichiers vides / en-tête seul
- Largeur des dates, heures, quantités, prix, montants
- Mode strict vs tolérant
- Performance (10 000 lignes)
"""

from __future__ import annotations

import csv
import tempfile
import unittest
from pathlib import Path

from carrechan_cli.parser import (
    CsvParseError,
    detect_delimiter,
    parse_tickets,
)

SCHEMA_HEADER = (
    "date,heure,caissier,client,reference,designation,categorie,quantite,prix_unitaire,montant_ttc"
)

SAMPLE_VALID_ROW = "2026-12-01,08:00,A. MARTIN,Client-01,ART-001,Lait 1L,Alimentation,2,1.20,2.88"


def _write(tmp: Path, content: str, name: str = "t.csv") -> Path:
    p = tmp / name
    p.write_bytes(content.encode("utf-8"))
    return p


def _write_with_bom(tmp: Path, content: str, name: str = "t.csv") -> Path:
    p = tmp / name
    p.write_bytes(b"\xef\xbb\xbf" + content.encode("utf-8"))
    return p


class RfC4180Test(unittest.TestCase):
    def test_crlf_et_lf_lus(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            # LF
            p = _write(Path(td), SCHEMA_HEADER + "\n" + SAMPLE_VALID_ROW + "\n")
            tickets, issues = parse_tickets(p)
            self.assertEqual(len(tickets), 1)
            self.assertEqual(issues, [])
            # CRLF
            p2 = _write(Path(td), SCHEMA_HEADER + "\r\n" + SAMPLE_VALID_ROW + "\r\n")
            tickets2, issues2 = parse_tickets(p2)
            self.assertEqual(len(tickets2), 1)
            self.assertEqual(issues2, [])
            # CR seul
            p3 = _write(Path(td), SCHEMA_HEADER + "\r" + SAMPLE_VALID_ROW + "\r")
            tickets3, issues3 = parse_tickets(p3)
            self.assertEqual(len(tickets3), 1)

    def test_champ_entre_guillemets_avec_virgule(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            row = (
                '2026-12-01,08:00,"A. MARTIN, R. BENOIST",Client-01,ART-001,'
                "Lait 1L,Alimentation,2,1.20,2.88"
            )
            p = _write(Path(td), SCHEMA_HEADER + "\n" + row + "\n")
            tickets, issues = parse_tickets(p)
            self.assertEqual(tickets[0].caissier, "A. MARTIN, R. BENOIST")
            self.assertEqual(issues, [])

    def test_champ_entre_guillemets_avec_guillemets_doubles_et_saut_de_ligne(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            row = (
                '2026-12-01,08:00,A. MARTIN,"Client ""VIP""\n",ART-001,'
                "Lait 1L,Alimentation,2,1.20,2.88"
            )
            p = _write(Path(td), SCHEMA_HEADER + "\n" + row + "\n")
            tickets, issues = parse_tickets(p)
            self.assertEqual(tickets[0].client, 'Client "VIP"\n')
            self.assertEqual(issues, [])

    def test_bom_utf8(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = _write_with_bom(Path(td), SCHEMA_HEADER + "\n" + SAMPLE_VALID_ROW + "\n")
            tickets, issues = parse_tickets(p)
            self.assertEqual(len(tickets), 1)
            self.assertEqual(issues, [])

    def test_caracteres_accents_et_emojis(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            row = (
                "2026-12-01,08:00,É. DUFOUR,Société Générale 🧪,ART-042,"
                "Café équitable,Alimentation,1,6.50,7.80"
            )
            p = _write(Path(td), SCHEMA_HEADER + "\n" + row + "\n")
            tickets, _ = parse_tickets(p)
            self.assertEqual(tickets[0].client, "Société Générale 🧪")

    def test_separateur_point_virgule_auto_detecte(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            header = (
                "date;heure;caissier;client;reference;designation;categorie;"
                "quantite;prix_unitaire;montant_ttc"
            )
            row = "2026-12-01;08:00;A. MARTIN;Client-01;ART-001;Lait 1L;Alimentation;2;1.20;2.88"
            p = _write(Path(td), header + "\n" + row + "\n")
            self.assertEqual(detect_delimiter(p), ";")
            tickets, issues = parse_tickets(p)
            self.assertEqual(len(tickets), 1)

    def test_separateur_tab_auto_detecte(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            header = (
                "date\theure\tcaissier\tclient\treference\tdesignation\tcategory\t"
                "quantite\tprix_unitaire\tmontant_ttc"
            )
            # normaliser la faute
            header = header.replace("\tcategory\t", "\tcategorie\t")
            row = (
                "2026-12-01\t08:00\tA. MARTIN\tClient-01\tART-001\tLait 1L\t"
                "Alimentation\t2\t1.20\t2.88"
            )
            p = _write(Path(td), header + "\n" + row + "\n")
            self.assertEqual(detect_delimiter(p), "\t")
            tickets, _ = parse_tickets(p)
            self.assertEqual(len(tickets), 1)

    def test_separateur_pipe_auto_detecte(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            header = (
                "date|heure|caissier|client|reference|designation|categorie|"
                "quantite|prix_unitaire|montant_ttc"
            )
            row = "2026-12-01|08:00|A. MARTIN|Client-01|ART-001|Lait 1L|Alimentation|2|1.20|2.88"
            p = _write(Path(td), header + "\n" + row + "\n")
            self.assertEqual(detect_delimiter(p), "|")
            tickets, _ = parse_tickets(p)
            self.assertEqual(len(tickets), 1)

    def test_lignes_vides_loguees_et_ignorees(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = _write(
                Path(td),
                SCHEMA_HEADER + "\n" + SAMPLE_VALID_ROW + "\n\n" + SAMPLE_VALID_ROW + "\n",
            )
            tickets, issues = parse_tickets(p)
            self.assertEqual(len(tickets), 2)
            self.assertEqual(issues, [])

    def test_fichier_vide(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = _write(Path(td), "")
            with self.assertRaises(CsvParseError):
                parse_tickets(p)

    def test_en_tete_seul(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = _write(Path(td), SCHEMA_HEADER + "\n")
            tickets, issues = parse_tickets(p)
            self.assertEqual(tickets, [])
            self.assertEqual(issues, [])

    def test_en_tete_incomplet_leve_erreur(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = _write(Path(td), "date,heure,caissier\n2026-12-01,08:00,A. MARTIN\n")
            with self.assertRaises(CsvParseError):
                parse_tickets(p)


class RaggedAndValidationTest(unittest.TestCase):
    def test_cellule_manquante_signalee(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            row = "2026-12-01,08:00,A. MARTIN,Client-01,ART-001,Lait 1L,Alimentation,2,"
            p = _write(Path(td), SCHEMA_HEADER + "\n" + row + "\n")
            tickets, issues = parse_tickets(p)
            self.assertTrue(any(i.field == "prix_unitaire" for i in issues))

    def test_valeur_extra_en_trop_signalee(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            row = SAMPLE_VALID_ROW + ",GARANTIE"
            p = _write(Path(td), SCHEMA_HEADER + "\n" + row + "\n")
            tickets, issues = parse_tickets(p)
            self.assertTrue(any(i.field == "rangée" for i in issues))

    def test_date_invalide_signalee(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            row = "2026-02-31,08:00,A. MARTIN,Client-01,ART-001,Lait 1L,Alimentation,2,1.20,2.88"
            p = _write(Path(td), SCHEMA_HEADER + "\n" + row + "\n")
            tickets, issues = parse_tickets(p)
            self.assertTrue(any(i.field == "date" for i in issues))

    def test_heure_invalide_signalee(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            row = "2026-12-01,25:99,A. MARTIN,Client-01,ART-001,Lait 1L,Alimentation,2,1.20,2.88"
            p = _write(Path(td), SCHEMA_HEADER + "\n" + row + "\n")
            tickets, issues = parse_tickets(p)
            self.assertTrue(any(i.field == "heure" for i in issues))

    def test_quantite_negative_signalee(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            row = "2026-12-01,08:00,A. MARTIN,Client-01,ART-001,Lait 1L,Alimentation,-2,1.20,2.88"
            p = _write(Path(td), SCHEMA_HEADER + "\n" + row + "\n")
            tickets, issues = parse_tickets(p)
            self.assertTrue(any(i.field == "quantite" for i in issues))

    def test_montant_ttc_incoherant_signalee(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            # HT 10.00, 2 x 1.20 = 2.40, mais TTC fourni 99.99
            row = "2026-12-01,08:00,A. MARTIN,Client-01,ART-001,Lait 1L,Alimentation,2,1.20,99.99"
            p = _write(Path(td), SCHEMA_HEADER + "\n" + row + "\n")
            tickets, issues = parse_tickets(p)
            self.assertTrue(any(i.field == "montant_ttc" for i in issues))

    def test_strict_mode_leve_erreur_et_refuse_les_lignes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            row = "2026-12-01,25:99,A. MARTIN,Client-01,ART-001,Lait 1L,Alimentation,2,1.20,2.88"
            p = _write(Path(td), SCHEMA_HEADER + "\n" + row + "\n")
            with self.assertRaises(CsvParseError):
                parse_tickets(p, strict=True)

    def test_fichier_absent_leve_filenotfound(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(FileNotFoundError):
                parse_tickets(Path(td) / "does-not-exist-xyz.csv")


class PerformanceTest(unittest.TestCase):
    def test_performance_10k_lignes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "big.csv"
            import time

            with p.open("w", newline="", encoding="utf-8") as fh:
                w = csv.writer(fh)
                w.writerow(SCHEMA_HEADER.split(","))
                for i in range(10_000):
                    w.writerow(
                        [
                            "2026-12-01",
                            "08:00",
                            "A. MARTIN",
                            f"Client-{i % 50:03d}",
                            "ART-001",
                            "Lait 1L",
                            "Alimentation",
                            "2",
                            "1.20",
                            "2.88",
                        ]
                    )
            start = time.perf_counter()
            tickets, issues = parse_tickets(p)
            elapsed = time.perf_counter() - start
            self.assertEqual(len(tickets), 10_000)
            self.assertEqual(issues, [])
            self.assertLess(elapsed, 5.0)  # devrait être << 1s


if __name__ == "__main__":
    unittest.main()
