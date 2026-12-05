"""Lettura dell'offerta per fatturazione (xlsx/xlsm), senza eseguire macro.

Struttura attesa (come l'offerta 2514RWQ01_R03 FOH):
- una riga di intestazione con ITEM, RIF. CODICE, DESCRIZIONE, UM, Q.TA', PREZZO UNITARIO;
- righe di sezione con il testo in colonna A (es. "ROOFTOP BAR - PIANO L5"),
  chiuse da una riga "TOTAL ...";
- righe voce con il numero di item in colonna A;
- a destra, per ogni spedizione, una coppia di colonne "Qty Item" / "VENDUTO TOTALE"
  con l'etichetta "Sped NN - gg/mm/aaaa" sulla riga sopra l'intestazione.

Le celle con formule vengono lette con il valore salvato dall'ultimo calcolo di Excel.
"""
from __future__ import annotations

import re
from pathlib import Path

import openpyxl

from . import normalizza as nz
from .modello import VoceOfferta

_RE_SPED = re.compile(r"sped\w*\s*0*(\d+)", re.I)


def _trova_intestazione(ws) -> tuple[int, dict[str, int]]:
    for r in range(1, min(ws.max_row, 60) + 1):
        valori = {c: str(ws.cell(r, c).value or "").strip().upper() for c in range(1, min(ws.max_column, 30) + 1)}
        col = {}
        for c, v in valori.items():
            if v.startswith("ITEM"):
                col["item"] = c
            elif "CODICE" in v or v.startswith("RIF"):
                col["codice"] = c
            elif v.startswith("DESCRIZ"):
                col["descrizione"] = c
            elif v == "UM" or v.startswith("U.M"):
                col["um"] = c
            elif v.startswith("Q.TA") or v.startswith("QTA") or v.startswith("QUANTIT"):
                col["quantita"] = c
            elif v.startswith("PREZZO"):
                col["prezzo"] = c
        if {"codice", "um", "quantita", "prezzo"} <= col.keys():
            col.setdefault("item", 1)
            return r, col
    raise ValueError("Intestazione dell'offerta non trovata (servono RIF. CODICE, UM, Q.TA', PREZZO).")


def _colonne_spedizioni(ws, riga_int: int) -> dict[str, int]:
    """{"17": colonna_qty} cercando "Sped NN" nelle righe sopra l'intestazione."""
    out: dict[str, int] = {}
    for r in range(max(1, riga_int - 3), riga_int + 1):
        for c in range(1, ws.max_column + 1):
            v = ws.cell(r, c).value
            if isinstance(v, str):
                m = _RE_SPED.match(v.strip())
                if m:
                    out.setdefault(str(int(m.group(1))), c)
    return out


def leggi_offerta(percorso: str | Path, mappatura: dict | None = None, foglio: str | None = None) -> list[VoceOfferta]:
    """Legge le voci dell'offerta.

    mappatura: {"wp_predefinito": "WP1 FOH", "sezioni": {"ROOFTOP BAR - PIANO L5": {"wp": ..., "piano": ...}}}
    """
    mappatura = mappatura or {}
    wb = openpyxl.load_workbook(percorso, data_only=True, keep_vba=False, read_only=False)
    ws = wb[foglio] if foglio else wb.worksheets[0]
    riga_int, col = _trova_intestazione(ws)
    sped_col = _colonne_spedizioni(ws, riga_int)

    voci: list[VoceOfferta] = []
    sezione = ""
    for r in range(riga_int + 1, ws.max_row + 1):
        a = ws.cell(r, col["item"]).value
        cod = ws.cell(r, col["codice"]).value
        if isinstance(a, str) and not cod:
            testo = a.strip()
            if testo.upper().startswith("SERVICES"):
                break
            if not testo.upper().startswith("TOTAL"):
                sezione = testo
            continue
        if not cod or not sezione:
            continue
        um = nz.um(ws.cell(r, col["um"]).value)
        q = nz.numero(ws.cell(r, col["quantita"]).value)
        p = nz.numero(ws.cell(r, col["prezzo"]).value)
        conf = mappatura.get("sezioni", {}).get(sezione, {})
        m_piano = re.search(r"PIANO\s+(\S+)", sezione, re.I)
        piano = conf.get("piano") or nz.piano(m_piano.group(1) if m_piano else "")
        wp = conf.get("wp") or mappatura.get("wp_predefinito", "")
        sped = {}
        for n, c in sped_col.items():
            qv, vv = ws.cell(r, c).value, ws.cell(r, c + 1).value
            qn = nz.numero(qv, None) if not (isinstance(qv, str) and qv.strip().upper() == "X") else None
            vn = nz.numero(vv, None)
            if (qn not in (None, 0)) or (vn not in (None, 0)):
                sped[n] = (qn, vn)
        desc = str(ws.cell(r, col["descrizione"]).value or "").replace("_x000D_", "").strip()
        desc = re.sub(r"^Description:\s*", "", desc)
        voci.append(VoceOfferta(
            riga_excel=r, item=str(a), codice=nz.codice(cod), descrizione=desc, um=um,
            quantita=q, prezzo=p, sezione_offerta=sezione, piano=piano, wp=wp, spedizioni=sped,
        ))
    return voci
