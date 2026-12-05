"""Import di packing list in Excel (.xlsx/.xlsm) o CSV.

Le colonne si riconoscono dal nome dell'intestazione (italiano o inglese, come
nelle packing list bilingui dei fornitori). L'intestazione può stare in una
qualsiasi delle prime 30 righe. Colonne minime: piano, codice, pezzi.
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

import openpyxl

from . import normalizza as nz
from .modello import RigaSpedizione

# chiave interna -> parole che possono comparire nell'intestazione (già maiuscole)
SINONIMI: dict[str, tuple[str, ...]] = {
    "collo": ("PALLET", "COLLO", "CASSA", "PACKAGE", "CRATE"),
    "piano": ("PIANO", "FLOOR", "LIVELLO", "LEVEL"),
    "blocco": ("BLOCCO", "BLOCK"),
    "zona": ("ZONA", "AREA", "ZONE"),
    "sezione": ("TIPOLOGIA", "SEZIONE", "SEZ.", "SECTION", "TYPE"),
    "parte": ("NOME PARTE", "PART NAME", "ELEMENTO", "ELEMENT", "ETICHETTA", "LABEL"),
    "codice": ("CODICE", "CODE", "FINITURA", "MATERIALE"),
    "descrizione": ("DESCRIZIONE", "DESCRIPTION", "MERCE"),
    "pezzi": ("NR.PEZZI", "NR. PEZZI", "PEZZI", "PIECES", "Q.TA", "QTA", "QTY"),
    "colli": ("NR. COLLI", "NR.COLLI", "COLLI", "PKGS", "# PKGS"),
    "lunghezza": ("LUNGH", "LENGTH"),
    "larghezza": ("LARGH", "WIDTH"),
    "altezza": ("ALT.", "ALTEZZA", "HEIGHT", "SPESS"),
    "qta_um": ("QTA UM OFFERTA", "QTA OFFERTA", "Q.TA UM"),
    "wp": ("WP", "WORK PACKAGE"),
}
# ordine di priorità: le chiavi più specifiche prima, per non confondere
# "Nr. Colli" con "Collo" o "Q.ta UM offerta" con "Q.ta"
_ORDINE = ["qta_um", "colli", "pezzi", "parte", "descrizione", "collo", "piano", "blocco",
           "zona", "sezione", "codice", "lunghezza", "larghezza", "altezza", "wp"]


def _mappa_colonne(intestazioni: list[str]) -> dict[str, int]:
    mappa: dict[str, int] = {}
    usate: set[int] = set()
    for chiave in _ORDINE:
        for i, h in enumerate(intestazioni):
            if i in usate or not h:
                continue
            if any(s in h for s in SINONIMI[chiave]):
                if chiave == "codice" and "ETICHETTA" in h:
                    continue
                mappa[chiave] = i
                usate.add(i)
                break
    return mappa


def _righe_da_file(percorso: Path, foglio: str | None) -> list[list]:
    if percorso.suffix.lower() == ".csv":
        testo = percorso.read_text(encoding="utf-8-sig")
        dialetto = csv.Sniffer().sniff(testo.splitlines()[0], delimiters=";,\t")
        return [r for r in csv.reader(testo.splitlines(), dialetto)]
    wb = openpyxl.load_workbook(percorso, data_only=True, keep_vba=False, read_only=True)
    ws = wb[foglio] if foglio else wb.worksheets[0]
    return [list(r) for r in ws.iter_rows(values_only=True)]


def importa_excel(percorso: str | Path, spedizione: str, data: str, foglio: str | None = None) -> list[RigaSpedizione]:
    percorso = Path(percorso)
    righe = _righe_da_file(percorso, foglio)
    idx_int, mappa = None, {}
    for i, r in enumerate(righe[:30]):
        intest = [str(v or "").strip().upper() for v in r]
        m = _mappa_colonne(intest)
        if {"piano", "codice", "pezzi"} <= m.keys():
            idx_int, mappa = i, m
            break
    if idx_int is None:
        raise ValueError(f"{percorso.name}: intestazione non trovata (servono almeno le colonne Piano, Codice e Pezzi).")

    def val(r, chiave):
        i = mappa.get(chiave)
        return r[i] if i is not None and i < len(r) else None

    out: list[RigaSpedizione] = []
    for n, r in enumerate(righe[idx_int + 1:], start=idx_int + 2):
        if not any(v not in (None, "") for v in r):
            continue
        cod = nz.codice(val(r, "codice"))
        pz = nz.numero(val(r, "pezzi"))
        if not cod and not pz:
            continue
        if str(val(r, "piano") or "").strip().upper().startswith(("TOTAL", "TOTALE")):
            continue
        note = []
        dims = []
        for k in ("lunghezza", "larghezza", "altezza"):
            v, nota = nz.misura_mm(val(r, k))
            dims.append(v)
            if nota:
                note.append(nota)
        zona_txt = val(r, "zona") or val(r, "descrizione")
        piano_n = nz.piano(val(r, "piano"))
        if not piano_n:
            note.append(f"piano non riconosciuto: {val(r, 'piano')!r}")
        qta_um = val(r, "qta_um")
        out.append(RigaSpedizione(
            spedizione=str(spedizione), data=data,
            collo=_testo(val(r, "collo")), piano=piano_n, zona=nz.zona(zona_txt),
            sezione=nz.sezione(val(r, "sezione")), parte=_testo(val(r, "parte")), codice=cod,
            descrizione=_testo(val(r, "descrizione")), pezzi=pz,
            colli=nz.numero(val(r, "colli"), pz),
            lunghezza_mm=dims[0], larghezza_mm=dims[1], altezza_mm=dims[2],
            qta_um_forzata=nz.numero(qta_um, None) if qta_um not in (None, "") else None,
            wp=_testo(val(r, "wp")), origine=f"{percorso.name} riga {n}", note=note,
        ))
    return out


def _testo(v) -> str:
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return re.sub(r"\s+", " ", str(v)).strip()
