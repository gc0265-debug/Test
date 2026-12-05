"""Genera i file di esempio: un'offerta e una packing list SINTETICHE.

Ricalcano la struttura reale (offerta 2514RWQ01_R03 FOH e packing list Sped17
del 27.10.26: Piano 5°, Area 2/3, sezioni A-A…D-D, codici FBL-120, TM-100,
TMP-110), ma quantità, misure e prezzi sono inventati per il test: NON sono
dati di commessa. Il repository è pubblico, quindi i dati reali restano fuori.

Uso: python esempi/genera_esempi.py
"""
from pathlib import Path

from openpyxl import Workbook

QUI = Path(__file__).parent


def offerta(percorso: Path) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Offerta esempio"
    ws["B6"], ws["C6"] = "Offerta nr.", "ESEMPIO – dati sintetici"
    # etichette spedizioni sulla riga 9, coppie Qty Item / VENDUTO TOTALE da J
    ws["J9"], ws["M9"] = "Sped 16 - 23/10/2026", "Sped 17 - 27/10/2026"
    for c, h in zip("ABCDEFGH", ["ITEM", "RIF. \nCODICE", "DESCRIZIONE", "UM", "Q.TA'", "PREZZO UNITARIO", "TOTALE", "NOTE"]):
        ws[f"{c}10"] = h
    ws["J11"], ws["K11"], ws["M11"], ws["N11"] = "Qty Item", "VENDUTO\nTOTALE", "Qty Item", "VENDUTO\nTOTALE"
    righe = [
        ("GF_arrival - PIANO GF",),
        (1, "    TM-100", "Description: rivestimento in legno TM-100 (esempio)", "m²", 50, 100.0),
        ("TOTAL GF_arrival - PIANO GF",),
        ("ROOFTOP BAR - PIANO L5",),
        (1, "    TM-100", "Description: rivestimento in legno TM-100 (esempio)", "m²", 20, 100.0),
        (2, "    TMP-110", "Description: rivestimento laccato TMP-110 (esempio)", "m²", 10, 200.0),
        (3, "    FBL-120", "Description: rivestimento imbottito in pelle FBL-120 (esempio)", "m²", 5, 300.0),
        (4, "    J-33.21", "Description: whisky room (esempio)", "nr", 1, 10000.0),
        (5, "    FB3 bar", "Description: bancone bar (esempio)", "nr", 1, 5000.0),
        ("TOTAL ROOFTOP BAR - PIANO L5",),
        ("SERVICES TOTAL PRICE",),
    ]
    r = 12
    for riga in righe:
        if len(riga) == 1:
            ws.cell(r, 1, riga[0])
        else:
            for c, v in enumerate(riga, start=1):
                ws.cell(r, c, v)
            ws.cell(r, 7, riga[4] * riga[5])
        r += 1
    # TM-100 L5 (riga 16): 3 m² in Sped 16 al 40%; FBL-120 L5 (riga 18): 2,5 m² in Sped 17
    ws["J16"], ws["K16"] = 3, 3 * 100 * 0.4
    ws["M18"], ws["N18"] = 2.5, 2.5 * 300
    wb.save(percorso)


def packing_list(percorso: Path) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Packing list"
    ws["A1"] = "REF. ORDER N. 2514RW – ESEMPIO SINTETICO"
    ws["A2"] = "SHIPMENT: 17 (2026.10.27)"
    ws.append([])
    ws.append(["PALLET", "PIANO / FLOOR", "BLOCCO / BLOCK", "NOME PARTE / PART NAME", "TIPOLOGIA / TYPE",
               "CODICE / CODE", "DESCRIZIONE MERCE", "ZONA", "Nr.Pezzi / Pieces", "Nr. Colli / # Pkgs",
               "Lungh. / Length mm", "Largh. / Width mm", "Alt. / Height mm", "Q.ta UM offerta"])
    righe = [
        (1701, "Piano 5°", "2514RW015-2_03", "5.2.01", "Sez. A-A", "FBL-120", "Pannello di finitura.", "Boiserie L5 - Area 2", 1, 1, 1000, 500, 19, None),
        (1701, "Piano 5°", "2514RW015-2_03", "5.2.02", "Sez. A-A", "FBL-120", "Pannello di finitura.", "Boiserie L5 - Area 2", 2, 2, 1000, 500, 19, None),
        (1701, "Piano 5°", "2514RW015-2_03", "5.2.21", "Sez. B-B", "FBL-120", "Pannello di finitura.", "Boiserie L5 - Area 2", 1, 1, 2000, 500, 19, None),
        (1701, "Piano 5°", "2514RW015-2_03", "Z5.2.0", None, "TM-100", "Pannello di finitura.", "Boiserie L5 - Area 2", 2, 2, 2930, 500, 19, None),
        (1702, "Piano 5°", "2514RW015-3", "5.3.30", "Sez. D-D", "TMP-110", "Pannello di finitura.", "Boiserie L5 - Area 3", 1, 1, 1500, 400, 19, None),
        (1702, "Piano 5°", "2514RW015-3", "Z5.3", None, "TM-100", "Pannello di finitura.", "Boiserie L5 - Area 3", 1, 1, 1466, "220+30", 16, None),
        (1702, "Piano 5°", "2514RW015-3", "F5.3", None, "TM-100", "Pannello di finitura.", "Boiserie L5 - Area 3", 9, 9, "-", "-", "-", None),
        (1704, "Piano 5°", None, "FB3 island", None, "FB3 bar", "Marmi isola FB3", "Rooftop bar", 1, 1, None, None, None, None),
        (1707, "Piano 5°", None, "Whiskey cellar", None, "J-33.21", "Arredi whiskey cellar", "Whiskey cellar", 1, 1, None, None, None, 0.5),
        (1706, "Piano 3°", None, "Fasce legno", None, "TM-100", "Fasce in legno a baionetta", "Piano 3", 4, 1, 2000, 100, 20, None),
        (1708, "Piano 5°", None, "Accessori", None, "XX-999", "Codice inesistente in offerta", "Rooftop bar", 1, 1, 100, 100, 10, None),
    ]
    for r in righe:
        ws.append(list(r))
    wb.save(percorso)


if __name__ == "__main__":
    offerta(QUI / "offerta_esempio.xlsx")
    packing_list(QUI / "packing_list_esempio_sped17.xlsx")
    print("Scritti:", QUI / "offerta_esempio.xlsx", QUI / "packing_list_esempio_sped17.xlsx")
