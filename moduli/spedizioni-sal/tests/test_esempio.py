"""Import di esempio: packing list sintetica Sped17 -> riepilogo SAL atteso (calcolato a mano)."""
import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

QUI = Path(__file__).resolve().parent
RADICE = QUI.parent
sys.path.insert(0, str(RADICE))

from esempi.genera_esempi import offerta, packing_list  # noqa: E402
from spedizioni_sal import registro as reg  # noqa: E402
from spedizioni_sal.cli import main  # noqa: E402
from spedizioni_sal.import_excel import importa_excel  # noqa: E402
from spedizioni_sal.offerta import leggi_offerta  # noqa: E402
from spedizioni_sal.riconcilia import aggrega, riconcilia  # noqa: E402

MAPPATURA = json.loads((RADICE / "config" / "mappatura_2514RW_FOH.json").read_text(encoding="utf-8"))


class TestImportEsempio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.off = cls.tmp / "offerta.xlsx"
        cls.pl = cls.tmp / "pl.xlsx"
        offerta(cls.off)
        packing_list(cls.pl)
        cls.voci = leggi_offerta(cls.off, MAPPATURA)
        cls.righe = importa_excel(cls.pl, "17", "2026-10-27")
        cls.esito = riconcilia(cls.righe, cls.voci, "17", "2026-10-27", mappatura=MAPPATURA)
        cls.per_codice = {v.voce.codice: v for v in cls.esito.voci}

    def test_offerta_letta(self):
        self.assertEqual(len(self.voci), 6)
        self.assertEqual({v.piano for v in self.voci}, {"GF", "L5"})
        self.assertTrue(all(v.wp == "WP1 FOH" for v in self.voci))
        fbl = next(v for v in self.voci if v.codice == "FBL-120")
        self.assertEqual(fbl.spedizioni, {"17": (2.5, 750.0)})

    def test_righe_importate(self):
        self.assertEqual(len(self.righe), 11)
        r = self.righe[0]
        self.assertEqual((r.collo, r.piano, r.zona, r.sezione, r.codice), ("1701", "L5", "Area 2", "A-A", "FBL-120"))
        composta = next(r for r in self.righe if r.parte == "Z5.3")
        self.assertEqual(composta.larghezza_mm, 250)
        self.assertTrue(any("220+30" in n for n in composta.note))

    def test_quantita_e_percentuali(self):
        fbl = self.per_codice["FBL-120"]
        self.assertAlmostEqual(fbl.qta_spedizione, 2.5)          # 0,5 + 2×0,5 + 1,0 m²
        self.assertAlmostEqual(fbl.perc_spedizione, 50.0)
        self.assertAlmostEqual(fbl.valore_spedizione, 750.0)
        self.assertAlmostEqual(fbl.scostamento_offerta, 0.0)     # coincide con la colonna Sped 17 dell'offerta
        tm = self.per_codice["TM-100"]
        self.assertAlmostEqual(tm.qta_spedizione, 2.93 + 0.3665)  # 2×2,930×0,500 + 1,466×0,250; F5.3 senza misure
        self.assertEqual(tm.righe_senza_qta, 1)
        self.assertEqual(tm.voce.piano, "L5")
        self.assertAlmostEqual(tm.qta_offerta_precedenti, 3.0)
        self.assertAlmostEqual(tm.qta_precedente, 0.0)           # l'offerta non viene sommata nel progressivo
        self.assertAlmostEqual(self.per_codice["TMP-110"].perc_spedizione, 6.0)
        self.assertAlmostEqual(self.per_codice["J-33.21"].valore_spedizione, 5000.0)
        self.assertEqual(self.per_codice["FB3 BAR"].righe_senza_qta, 1)
        totale = sum(v.valore_spedizione for v in self.esito.voci)
        self.assertAlmostEqual(totale, 6199.65)

    def test_non_riconciliate(self):
        stati = sorted((rv.riga.codice, rv.stato) for rv in self.esito.non_riconciliate)
        self.assertEqual(stati, [("FB3 BAR", "a corpo"), ("TM-100", "non in offerta"),
                                 ("TM-100", "senza misure"), ("XX-999", "non in offerta")])
        l3 = next(rv for rv in self.esito.non_riconciliate if rv.riga.piano == "L3")
        self.assertIn("presente ai piani GF, L5", l3.nota)

    def test_aggregazione_zona_sezione(self):
        agg = {(a["zona"], a["sezione"], a["codice"]): a for a in aggrega(self.esito)
               if a["wp"] == "WP1 FOH"}
        self.assertEqual(agg[("Area 2", "A-A", "FBL-120")]["pezzi"], 3)
        self.assertAlmostEqual(agg[("Area 2", "A-A", "FBL-120")]["qta_um"], 1.5)
        self.assertAlmostEqual(agg[("Area 2", "B-B", "FBL-120")]["qta_um"], 1.0)
        self.assertEqual(agg[("Area 3", "senza sezione", "TM-100")]["pezzi"], 10)

    def test_registro_progressivi(self):
        registro = {"spedizioni": {"16": {"data": "2026-10-23", "voci": {"18": 1.0}}}}  # riga 18 = FBL-120 L5
        esito = riconcilia(self.righe, self.voci, "17", "2026-10-27",
                           precedenti=reg.precedenti(registro, "17"), mappatura=MAPPATURA)
        fbl = next(v for v in esito.voci if v.voce.codice == "FBL-120")
        self.assertAlmostEqual(fbl.qta_progressiva, 3.5)
        self.assertAlmostEqual(fbl.perc_progressiva, 70.0)
        reg.registra(registro, esito, "pl.xlsx")
        self.assertEqual(registro["spedizioni"]["17"]["voci"]["18"], 2.5)
        # reimportare la 17 non raddoppia
        reg.registra(registro, esito, "pl.xlsx")
        self.assertAlmostEqual(reg.precedenti(registro, "18")[18], 3.5)

    def test_cli_produce_excel_e_csv(self):
        out, csv_out, regf = self.tmp / "sal.xlsx", self.tmp / "righe.csv", self.tmp / "registro.json"
        rc = main(["--offerta", str(self.off), "--packing", str(self.pl), "--spedizione", "17",
                   "--data", "2026-10-27", "--mappatura", str(RADICE / "config" / "mappatura_2514RW_FOH.json"),
                   "--out", str(out), "--csv", str(csv_out), "--registro", str(regf)])
        self.assertEqual(rc, 0)
        import openpyxl
        wb = openpyxl.load_workbook(out)
        self.assertEqual(wb.sheetnames, ["Riepilogo SAL", "Per WP", "Zona-Sezione", "Colli",
                                         "Non riconciliate", "Dettaglio righe", "Controlli"])
        righe = list(csv.DictReader(open(csv_out, encoding="utf-8"), delimiter=";"))
        self.assertEqual(len(righe), 11)
        self.assertEqual(righe[0]["qta_um"], "0.5")
        self.assertIn("17", json.loads(regf.read_text())["spedizioni"])


if __name__ == "__main__":
    unittest.main()
