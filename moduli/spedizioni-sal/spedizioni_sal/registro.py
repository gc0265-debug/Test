"""Registro delle spedizioni importate (JSON), per i progressivi tra un SAL e l'altro.

Struttura:
{
  "commessa": "2514RW",
  "spedizioni": {
    "17": {"data": "2026-10-27", "file": "...", "voci": {"123": 64.88, "117": 9.28}}
  }
}
Le chiavi di "voci" sono i numeri di riga della voce nel file d'offerta.
Reimportare la stessa spedizione la sostituisce (nessun doppio conteggio).
"""
from __future__ import annotations

import json
from pathlib import Path

from .riconcilia import EsitoSal


def carica(percorso: str | Path) -> dict:
    p = Path(percorso)
    if not p.exists():
        return {"commessa": "", "spedizioni": {}}
    return json.loads(p.read_text(encoding="utf-8"))


def precedenti(registro: dict, spedizione: str) -> dict[int, float]:
    n = int(spedizione)
    tot: dict[int, float] = {}
    for k, sp in registro.get("spedizioni", {}).items():
        if int(k) < n:
            for riga, q in sp.get("voci", {}).items():
                tot[int(riga)] = tot.get(int(riga), 0.0) + float(q)
    return tot


def registra(registro: dict, esito: EsitoSal, file_origine: str) -> dict:
    registro.setdefault("spedizioni", {})[str(int(esito.spedizione))] = {
        "data": esito.data,
        "file": file_origine,
        "voci": {str(v.voce.riga_excel): round(v.qta_spedizione, 4) for v in esito.voci},
    }
    return registro


def salva(registro: dict, percorso: str | Path) -> None:
    Path(percorso).write_text(json.dumps(registro, ensure_ascii=False, indent=2), encoding="utf-8")
