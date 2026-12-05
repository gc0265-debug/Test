"""Uscite: riepilogo SAL in Excel, testo per la chat, CSV delle righe normalizzate."""
from __future__ import annotations

import csv
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from .riconcilia import EsitoSal, aggrega

NERO, ROSSO, GRIGIO = "1A1A1A", "C0332B", "F2F2F2"
_INT = Font(bold=True, color="FFFFFF")
_FILL_INT = PatternFill("solid", fgColor=NERO)
_FILL_TOT = PatternFill("solid", fgColor=GRIGIO)
_FILETTO = Border(bottom=Side(style="thin", color="BFBFBF"))
_FMT_Q = "#,##0.00"
_FMT_E = "#,##0.00 €"
_FMT_P = "0.0%"


def _tabella(ws, intestazioni, righe, formati=None, riga_inizio=1):
    formati = formati or {}
    for c, h in enumerate(intestazioni, start=1):
        cell = ws.cell(riga_inizio, c, h)
        cell.font, cell.fill = _INT, _FILL_INT
        cell.alignment = Alignment(wrap_text=True, vertical="center")
    for i, r in enumerate(righe, start=riga_inizio + 1):
        for c, v in enumerate(r, start=1):
            cell = ws.cell(i, c, v)
            cell.border = _FILETTO
            if c in formati:
                cell.number_format = formati[c]
    for c, h in enumerate(intestazioni, start=1):
        larg = max([len(str(h))] + [len(str(r[c - 1])) for r in righe if c - 1 < len(r) and r[c - 1] is not None] or [8])
        ws.column_dimensions[get_column_letter(c)].width = min(max(10, larg + 2), 60)
    ws.freeze_panes = ws.cell(riga_inizio + 1, 1)
    if righe:
        ws.auto_filter.ref = f"A{riga_inizio}:{get_column_letter(len(intestazioni))}{riga_inizio + len(righe)}"
    return riga_inizio + len(righe)


def scrivi_excel(esito: EsitoSal, percorso: str | Path, commessa: str = "") -> None:
    wb = Workbook()

    # 1. Riepilogo SAL per voce
    ws = wb.active
    ws.title = "Riepilogo SAL"
    ws["A1"] = f"Commessa {commessa} – Spedizione {esito.spedizione} del {esito.data}: materiale spedito per SAL"
    ws["A1"].font = Font(bold=True, size=13, color=NERO)
    ws["A2"] = ("Quantità calcolate dalle misure della packing list nell'unità di misura dell'offerta. "
                "Valori al 100% del prezzo unitario: quote di maturazione e acconti si applicano nel SAL.")
    ws["A2"].font = Font(italic=True, size=9)
    intest = ["WP", "Piano", "Sezione offerta", "Riga offerta", "Codice", "UM", "Q.tà offerta", "Prezzo unit.",
              "Righe", "Pezzi", "Spedito questa sped.", "% questa sped.", "Spedito precedenti",
              "Progressivo", "% progressivo", "Residuo", "Valore questa sped.", "Valore progressivo",
              "Q.tà in offerta per questa sped.", "Scostamento", "Valore in offerta per questa sped.",
              "Q.tà in offerta sped. precedenti (incl. quote 40/60)", "Righe senza q.tà"]
    righe = []
    for v in esito.voci:
        o = v.voce
        righe.append([o.wp, o.piano, o.sezione_offerta, o.riga_excel, o.codice, o.um, o.quantita, o.prezzo,
                      v.righe, v.pezzi, v.qta_spedizione,
                      (v.perc_spedizione or 0) / 100, v.qta_precedente, v.qta_progressiva,
                      (v.perc_progressiva or 0) / 100, v.residuo, v.valore_spedizione, v.valore_progressivo,
                      v.qta_offerta_spedizione, v.scostamento_offerta, v.valore_offerta_spedizione,
                      v.qta_offerta_precedenti, v.righe_senza_qta])
    f = {7: _FMT_Q, 8: _FMT_E, 10: "0", 11: _FMT_Q, 12: _FMT_P, 13: _FMT_Q, 14: _FMT_Q, 15: _FMT_P,
         16: _FMT_Q, 17: _FMT_E, 18: _FMT_E, 19: _FMT_Q, 20: _FMT_Q, 21: _FMT_E, 22: _FMT_Q}
    fine = _tabella(ws, intest, righe, f, riga_inizio=4)
    if righe:
        t = fine + 1
        ws.cell(t, 1, "TOTALE").font = Font(bold=True)
        for c in (17, 18):
            col = get_column_letter(c)
            cell = ws.cell(t, c, f"=SUM({col}5:{col}{fine})")
            cell.number_format, cell.font = _FMT_E, Font(bold=True)
        for c in range(1, len(intest) + 1):
            ws.cell(t, c).fill = _FILL_TOT
        ws.auto_filter.ref = f"A4:{get_column_letter(len(intest))}{fine}"

    # 2. Per WP
    ws = wb.create_sheet("Per WP")
    per_wp: dict[str, list[float]] = {}
    for v in esito.voci:
        a = per_wp.setdefault(v.voce.wp or "n.d.", [0.0, 0.0, 0.0])
        a[0] += v.valore_spedizione
        a[1] += v.valore_progressivo
        a[2] += v.voce.importo
    _tabella(ws, ["WP", "Valore questa sped.", "Valore progressivo", "Importo voci toccate", "% progressivo su voci toccate"],
             [[k, a[0], a[1], a[2], (a[1] / a[2]) if a[2] else None] for k, a in sorted(per_wp.items())],
             {2: _FMT_E, 3: _FMT_E, 4: _FMT_E, 5: _FMT_P})

    # 3. Zona e sezione
    ws = wb.create_sheet("Zona-Sezione")
    agg = aggrega(esito)
    _tabella(ws, ["WP", "Piano", "Zona", "Sezione", "Codice", "Righe", "Pezzi", "Colli", "Q.tà UM", "UM"],
             [[a["wp"], a["piano"], a["zona"], a["sezione"], a["codice"], a["righe"], a["pezzi"], a["colli"],
               a["qta_um"], a["um"]] for a in agg], {7: "0", 8: "0", 9: _FMT_Q})

    # 4. Colli
    ws = wb.create_sheet("Colli")
    agg = aggrega(esito, ("collo", "piano", "zona", "codice"))
    _tabella(ws, ["Collo", "Piano", "Zona", "Codice", "Righe", "Pezzi", "Colli", "Q.tà UM", "UM"],
             [[a["collo"], a["piano"], a["zona"], a["codice"], a["righe"], a["pezzi"], a["colli"], a["qta_um"], a["um"]]
              for a in agg], {6: "0", 7: "0", 8: _FMT_Q})

    # 5. Non riconciliate
    ws = wb.create_sheet("Non riconciliate")
    _tabella(ws, ["Stato", "Motivo", "Piano", "Zona", "Sezione", "Parte", "Codice", "Pezzi", "Origine"],
             [[rv.stato, rv.nota, rv.riga.piano, rv.riga.zona, rv.riga.sezione, rv.riga.parte, rv.riga.codice,
               rv.riga.pezzi, rv.riga.origine] for rv in esito.non_riconciliate])

    # 6. Dettaglio righe
    ws = wb.create_sheet("Dettaglio righe")
    _tabella(ws, ["Collo", "Piano", "Zona", "Sezione", "Parte", "Codice", "Descrizione fornitore", "Pezzi", "Colli",
                  "Lungh. mm", "Largh. mm", "Alt. mm", "Q.tà UM", "UM", "Riga offerta", "Stato", "Note", "Origine"],
             [[rv.riga.collo, rv.riga.piano, rv.riga.zona, rv.riga.sezione, rv.riga.parte, rv.riga.codice,
               rv.riga.descrizione, rv.riga.pezzi, rv.riga.colli, rv.riga.lunghezza_mm, rv.riga.larghezza_mm,
               rv.riga.altezza_mm, rv.qta_um, rv.voce.um if rv.voce else "", rv.voce.riga_excel if rv.voce else "",
               rv.stato, "; ".join([n for n in [rv.nota, *rv.riga.note] if n]), rv.riga.origine]
              for rv in esito.righe], {13: "0.0000"})

    # 7. Controlli
    ws = wb.create_sheet("Controlli")
    _tabella(ws, ["Avviso"], [[a] for a in esito.avvisi] or [["Nessun avviso"]])
    ws.column_dimensions["A"].width = 120

    wb.save(percorso)


def scrivi_csv_righe(esito: EsitoSal, percorso: str | Path) -> None:
    """Righe normalizzate: formato di scambio con l'app Perimetro commessa."""
    campi = ["spedizione", "data", "collo", "wp", "piano", "zona", "sezione", "parte", "codice", "descrizione",
             "pezzi", "colli", "lunghezza_mm", "larghezza_mm", "altezza_mm", "um", "qta_um",
             "riga_offerta", "sezione_offerta", "stato", "note", "origine"]
    with open(percorso, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow(campi)
        for rv in esito.righe:
            r, v = rv.riga, rv.voce
            w.writerow([esito.spedizione, esito.data, r.collo, (v.wp if v else r.wp), r.piano, r.zona, r.sezione,
                        r.parte, r.codice, r.descrizione, _n(r.pezzi), _n(r.colli), _n(r.lunghezza_mm),
                        _n(r.larghezza_mm), _n(r.altezza_mm), v.um if v else "",
                        _n(rv.qta_um, 4), v.riga_excel if v else "", v.sezione_offerta if v else "",
                        rv.stato, "; ".join([n for n in [rv.nota, *r.note] if n]), r.origine])


def _n(x, dec=None):
    if x is None:
        return ""
    if dec is not None:
        x = round(x, dec)
    return f"{x:g}" if isinstance(x, float) else x


def testo_riepilogo(esito: EsitoSal) -> str:
    righe = [f"Spedizione {esito.spedizione} del {esito.data}: {len(esito.righe)} righe, "
             f"{len(esito.righe) - len(esito.non_riconciliate)} riconciliate con l'offerta.", ""]
    righe.append(f"{'WP':<10} {'Piano':<5} {'Codice':<10} {'UM':<3} {'Spedito':>9} {'%sped':>6} "
                 f"{'Progr.':>9} {'%progr':>7} {'Valore sped.':>13} {'In offerta':>10}")
    for v in esito.voci:
        off = "" if v.qta_offerta_spedizione is None else f"{v.qta_offerta_spedizione:.2f}"
        righe.append(f"{v.voce.wp:<10} {v.voce.piano:<5} {v.voce.codice:<10} {v.voce.um:<3} "
                     f"{v.qta_spedizione:>9.2f} {v.perc_spedizione or 0:>5.1f}% {v.qta_progressiva:>9.2f} "
                     f"{v.perc_progressiva or 0:>6.1f}% {v.valore_spedizione:>12,.2f}€ {off:>10}")
    tot = sum(v.valore_spedizione for v in esito.voci)
    righe.append(f"{'Totale valore spedito (100% PU)':<62}{tot:>13,.2f}€")
    if esito.avvisi:
        righe += ["", "Avvisi:"] + [f"- {a}" for a in esito.avvisi]
    return "\n".join(righe)
