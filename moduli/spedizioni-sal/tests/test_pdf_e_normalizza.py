"""Parser del testo PDF (formato GILI) e normalizzazione dei campi.

Il testo di prova ricalca l'impaginazione estratta dalla Sped17 (blocchi di
colonne in sequenza) ma con valori sintetici.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from spedizioni_sal import normalizza as nz  # noqa: E402
from spedizioni_sal.import_pdf import analizza_pagine  # noqa: E402

PAGINA_OK = """REF. ORDER N. 2514RW
SHIPMENT: 17 (2026.10.27)
PALLET PIANO BLOCCO ELEMENTO PALLET FLOOR BLOCK ELEMENT Piano 5° 2514RW015-2_03 Piano 5° 2514RW015-2_03 Piano 5° 2514RW015-2_03 1701
Piano 5° 2514RW015-2_03 TIPOLOGIA TYPE Sez. A-A Sez. A-A Sez. B-B NOME PARTE PART NAME 5.2.01 5.2.02 5.2.21 Z5.2.0 CODICE
ETICHETTA LABEL CODE PACKING LIST
DESCRIZIONE MERCE Nr.Pezzi Nr. Colli Pieces # Pkgs Boiserie L5 - Area 2
Pannello di finitura. FBL-120 1 1 Boiserie L5 - Area 2
Pannello di finitura. FBL-120 1 1 Boiserie L5 - Area 2
Pannello di finitura. FBL-120 1 1 Boiserie L5 - Area 2
Pannello di finitura. TM-100 2 2 GILI CREATIONS SRL Via Veneto 10 , 36015 Schio (VI) Italy.
Pagina 1 di 2
Lungh. Largh. Alt. Length Width Height mm mm mm 1000 500 19
1000 600 19
2000 500 19
1466 220+30 16
Peso netto Net Weight kg Peso lordo
"""

PAGINA_KO = """SHIPMENT: 17 (2026.10.27)
PALLET PIANO Piano 5° 2514RW015-3 1702
TIPOLOGIA TYPE Sez. D-D NOME PARTE PART NAME 5.3.30 5.3.31 CODICE
Pannello di finitura. TMP-110 1 1 Boiserie L5 - Area 3
"""


class TestPdf(unittest.TestCase):
    def test_pagina_ricomposta(self):
        e = analizza_pagine([PAGINA_OK, PAGINA_KO], "sped17.pdf")
        self.assertEqual((e.spedizione, e.data), ("17", "2026-10-27"))
        self.assertEqual(len(e.righe), 4)
        r = e.righe
        self.assertEqual([x.parte for x in r], ["5.2.01", "5.2.02", "5.2.21", "Z5.2.0"])
        self.assertEqual([x.sezione for x in r], ["A-A", "A-A", "B-B", ""])
        self.assertEqual({x.zona for x in r}, {"Area 2"})
        self.assertEqual({x.collo for x in r}, {"1701"})
        self.assertEqual(r[3].codice, "TM-100")
        self.assertEqual((r[3].pezzi, r[3].larghezza_mm), (2.0, 250.0))
        self.assertEqual(r[1].larghezza_mm, 600)

    def test_pagina_incoerente_segnalata(self):
        e = analizza_pagine([PAGINA_KO])
        self.assertEqual(e.righe, [])
        self.assertEqual(len(e.pagine_da_verificare), 1)
        self.assertIn("2 nomi parte ma 1 righe", e.pagine_da_verificare[0])


class TestNormalizza(unittest.TestCase):
    def test_piano(self):
        for v, atteso in [("Piano 5°", "L5"), ("PIANO L5", "L5"), ("GF", "GF"), ("piano terra", "GF"),
                          ("B1", "B1"), ("-1", "B1"), ("L6", "L6"), ("xyz", "")]:
            self.assertEqual(nz.piano(v), atteso, v)

    def test_codice(self):
        for v, atteso in [(" fbl 120 ", "FBL-120"), ("TM-100B", "TM-100B"), ("tmp_110", "TMP-110"),
                          ("FB3 bar", "FB3 BAR"), ("J-33.21", "J-33.21")]:
            self.assertEqual(nz.codice(v), atteso, v)

    def test_misure(self):
        self.assertEqual(nz.misura_mm("1.397,5")[0], 1397.5)
        self.assertEqual(nz.misura_mm("-"), (None, None))
        self.assertEqual(nz.misura_mm("55+30")[0], 85)
        self.assertEqual(nz.zona("Boiserie L5 - Area 3"), "Area 3")
        self.assertEqual(nz.sezione("Sez. B-B / D-D"), "B-B / D-D")


if __name__ == "__main__":
    unittest.main()
