"""Riga di comando.

Esempio:
  python -m spedizioni_sal \
      --offerta "Offerta 2514RWQ01_R03 PER FATTURAZIONE - ITALIA FOH.xlsm" \
      --packing "27.10.26_sped17 Packing List.xlsx" --spedizione 17 --data 2026-10-27 \
      --mappatura config/mappatura_2514RW_FOH.json --out Sped17_SAL.xlsx
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import registro as reg
from .import_excel import importa_excel
from .offerta import leggi_offerta
from .report import scrivi_csv_righe, scrivi_excel, testo_riepilogo
from .riconcilia import riconcilia


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="spedizioni_sal", description="Packing list -> riepilogo SAL di fornitura")
    ap.add_argument("--offerta", required=True, help="offerta per fatturazione (.xlsx/.xlsm)")
    ap.add_argument("--packing", required=True, help="packing list (.xlsx/.xlsm/.csv/.pdf)")
    ap.add_argument("--spedizione", help="numero spedizione (dal PDF se omesso)")
    ap.add_argument("--data", help="data spedizione AAAA-MM-GG (dal PDF se omessa)")
    ap.add_argument("--mappatura", help="file JSON con WP, piani e zone")
    ap.add_argument("--registro", help="registro JSON delle spedizioni importate: se indicato, i progressivi "
                                       "si leggono da qui e la spedizione viene registrata")
    ap.add_argument("--out", help="file Excel di riepilogo da scrivere")
    ap.add_argument("--csv", help="CSV delle righe normalizzate (scambio con l'app)")
    a = ap.parse_args(argv)

    mappatura = json.loads(Path(a.mappatura).read_text(encoding="utf-8")) if a.mappatura else {}
    voci = leggi_offerta(a.offerta, mappatura)

    pagine_ko: list[str] = []
    if a.packing.lower().endswith(".pdf"):
        from .import_pdf import importa_pdf
        e = importa_pdf(a.packing)
        righe, pagine_ko = e.righe, e.pagine_da_verificare
        sped = a.spedizione or e.spedizione
        data = a.data or e.data
        for r in righe:
            r.spedizione, r.data = sped, data
    else:
        if not a.spedizione or not a.data:
            ap.error("per Excel/CSV servono --spedizione e --data")
        sped, data = a.spedizione, a.data
        righe = importa_excel(a.packing, sped, data)
    if not sped:
        ap.error("numero di spedizione non trovato: indicalo con --spedizione")

    registro = reg.carica(a.registro) if a.registro else None
    prec = reg.precedenti(registro, sped) if registro is not None else None
    esito = riconcilia(righe, voci, sped, data or "", precedenti=prec, mappatura=mappatura)
    esito.avvisi[0:0] = [f"PDF {p}" for p in pagine_ko]

    print(testo_riepilogo(esito))
    if a.out:
        scrivi_excel(esito, a.out, mappatura.get("commessa", ""))
        print(f"\nRiepilogo Excel: {a.out}")
    if a.csv:
        scrivi_csv_righe(esito, a.csv)
        print(f"Righe normalizzate: {a.csv}")
    if registro is not None:
        reg.registra(registro, esito, Path(a.packing).name)
        registro["commessa"] = registro.get("commessa") or mappatura.get("commessa", "")
        reg.salva(registro, a.registro)
        print(f"Registro aggiornato: {a.registro}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
