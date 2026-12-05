"""Import di packing list PDF nel formato GILI Creations (es. Sped17 del 27.10.26).

SPERIMENTALE. Il PDF ha le colonne impaginate in blocchi: il testo estratto
riporta prima l'elenco dei piani/blocchi, poi le sezioni ("Sez. A-A"), poi i
nomi parte, poi le righe "Pannello di finitura. FBL-120 1 1 <zona riga seguente>",
infine il blocco delle dimensioni. Questo modulo ricompone le righe pagina per
pagina e, se i conteggi non tornano, NON indovina: segnala la pagina come da
inserire a mano.

Per una fonte affidabile usa la packing list in Excel/CSV (import_excel).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from . import normalizza as nz
from .modello import RigaSpedizione

_RE_SHIP = re.compile(r"SHIPMENT:\s*(\d+)\s*\((\d{4})[./-](\d{2})[./-](\d{2})\)")
_RE_PIANO_BLOCCO = re.compile(r"Piano\s+(\S+)\s+(\S+)")
_RE_SEZ = re.compile(r"Sez\.\s*([A-Z]-[A-Z](?:\s*/\s*[A-Z]-[A-Z])?)")
_RE_PARTI = re.compile(r"PART NAME\s+(.*?)\s+CODICE", re.S)
_RE_QTY = re.compile(r"^(?P<descr>[^\n]*?\.)\s+(?P<cod>[A-Z]{1,4}-\d{2,3}[A-Z]?)\s+(?P<pz>\d+)\s+(?P<colli>\d+)\b", re.M)
_RE_ZONA = re.compile(r"([A-Za-zÀ-ÿ]+(?:\s+[A-Z]\d+)?\s*-\s*Area\s*\d+)")
_RE_COLLO = re.compile(r"(?:^|\s)(\d{4})\s*$", re.M)


@dataclass
class EsitoPdf:
    righe: list[RigaSpedizione] = field(default_factory=list)
    pagine_da_verificare: list[str] = field(default_factory=list)
    spedizione: str = ""
    data: str = ""


def estrai_testo(percorso: str | Path) -> list[str]:
    from pypdf import PdfReader  # import locale: serve solo per i PDF

    lettore = PdfReader(str(percorso))
    return [p.extract_text() or "" for p in lettore.pages]


def analizza_pagine(pagine: list[str], nome_file: str = "packing list") -> EsitoPdf:
    esito = EsitoPdf()
    for num, testo in enumerate(pagine, start=1):
        m = _RE_SHIP.search(testo)
        if m and not esito.spedizione:
            esito.spedizione = str(int(m.group(1)))
            esito.data = f"{m.group(2)}-{m.group(3)}-{m.group(4)}"
        _analizza_pagina(testo, num, nome_file, esito)
    return esito


def _analizza_pagina(testo: str, num: int, nome_file: str, esito: EsitoPdf) -> None:
    mp = _RE_PARTI.search(testo)
    qty = list(_RE_QTY.finditer(testo))
    if not mp or not qty:
        if qty or "PART NAME" in testo:
            esito.pagine_da_verificare.append(f"pag. {num}: struttura non riconosciuta")
        return
    parti = mp.group(1).split()
    if len(parti) != len(qty):
        esito.pagine_da_verificare.append(
            f"pag. {num}: {len(parti)} nomi parte ma {len(qty)} righe quantità")
        return

    sezioni = _RE_SEZ.findall(testo)
    # Le sezioni sono indicate solo per i pannelli (nome che inizia con una cifra);
    # profili e coprifili (Z…, C…, F…) di norma non ne hanno.
    numerici = [p for p in parti if p[:1].isdigit()]
    sez_per_parte: dict[int, str] = {}
    if len(sezioni) == len(numerici):
        it = iter(sezioni)
        for i, p in enumerate(parti):
            if p[:1].isdigit():
                sez_per_parte[i] = next(it)
    elif len(sezioni) == len(parti):
        sez_per_parte = dict(enumerate(sezioni))
    else:
        esito.pagine_da_verificare.append(
            f"pag. {num}: {len(sezioni)} sezioni per {len(parti)} righe, sezioni da assegnare a mano")

    zone = _RE_ZONA.findall(testo)
    pb = _RE_PIANO_BLOCCO.search(testo)
    piano = nz.piano(pb.group(1)) if pb else ""
    blocco = pb.group(2) if pb else ""
    mc = _RE_COLLO.search(testo.split("CODICE")[0])
    collo = mc.group(1) if mc else ""

    dims: list[tuple] = []
    if "Lungh." in testo:
        blocco_dim = testo.split("mm mm mm", 1)[-1].split("Peso netto", 1)[0]
        for riga in blocco_dim.strip().splitlines():
            t = riga.split()
            if len(t) == 3:
                dims.append(tuple(t))

    note_pag = []
    if len(dims) not in (0, len(parti)):
        note_pag.append(f"pag. {num}: {len(dims)} dimensioni per {len(parti)} righe, dimensioni ignorate")
        dims = []
    esito.pagine_da_verificare.extend(note_pag)

    for i, (p, q) in enumerate(zip(parti, qty)):
        note = []
        L = W = H = None
        if dims:
            L, n1 = nz.misura_mm(dims[i][0])
            W, n2 = nz.misura_mm(dims[i][1])
            H, n3 = nz.misura_mm(dims[i][2])
            note += [n for n in (n1, n2, n3) if n]
        zona = nz.zona(zone[i]) if len(zone) >= len(parti) else (nz.zona(zone[0]) if zone else "")
        esito.righe.append(RigaSpedizione(
            spedizione=esito.spedizione, data=esito.data, collo=collo, piano=piano,
            zona=zona, sezione=sez_per_parte.get(i, ""), parte=p,
            codice=nz.codice(q.group("cod")), descrizione=q.group("descr").strip(),
            pezzi=float(q.group("pz")), colli=float(q.group("colli")),
            lunghezza_mm=L, larghezza_mm=W, altezza_mm=H,
            origine=f"{nome_file} pag. {num}" + (f" blocco {blocco}" if blocco else ""), note=note,
        ))


def importa_pdf(percorso: str | Path) -> EsitoPdf:
    percorso = Path(percorso)
    return analizza_pagine(estrai_testo(percorso), percorso.name)
