"""Collega le righe spedite alle voci d'offerta e calcola il SAL di fornitura.

Regole (in ordine, nessuna quantità viene stimata):
1. La riga si collega alla voce d'offerta con lo stesso piano e lo stesso codice
   (e lo stesso WP, se la riga lo indica). Se le voci candidate sono più di una,
   serve la mappatura "zone" nel file di configurazione; altrimenti la riga resta
   non riconciliata.
2. La quantità nell'unità di misura della voce si calcola così:
   - m²: pezzi × lunghezza × larghezza (mm) / 1.000.000
   - ml: pezzi × lunghezza (mm) / 1.000
   - nr (voci a corpo): non si ricava dai colli; serve la colonna
     "Q.ta UM offerta" nella packing list, altrimenti la riga è "a corpo, da valorizzare".
   Una quantità già espressa in UM d'offerta nella packing list vince sul calcolo.
3. Progressivo(N) = spedito nelle spedizioni precedenti + spedito in questa.
   Le precedenti si leggono solo dal registro delle spedizioni importate. Le
   colonne "Qty Item" dell'offerta NON sono quantità spedite pure: la stessa
   quantità può comparire su due spedizioni con quote diverse (es. 40% e 60%).
   Per questo l'offerta viene solo mostrata a confronto, mai sommata.
4. Valore spedito = quantità × prezzo unitario d'offerta (100%). Le quote di
   maturazione (es. 40/60, acconti in euro) restano fuori: si applicano nel SAL.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

from .modello import RigaSpedizione, VoceOfferta

TOLLERANZA_SUPERO = 1.0  # % oltre la quantità d'offerta prima di segnalare


@dataclass
class RigaValutata:
    riga: RigaSpedizione
    voce: VoceOfferta | None
    qta_um: float | None
    stato: str          # "riconciliata", "a corpo", "senza misure", "non in offerta", "ambigua"
    nota: str = ""


@dataclass
class VoceSal:
    voce: VoceOfferta
    pezzi: float = 0
    righe: int = 0
    qta_spedizione: float = 0
    qta_precedente: float = 0
    qta_offerta_spedizione: float | None = None   # quanto riporta l'offerta per questa spedizione
    valore_offerta_spedizione: float | None = None
    qta_offerta_precedenti: float = 0             # somma "Qty Item" sped. precedenti (solo confronto)
    righe_senza_qta: int = 0

    @property
    def qta_progressiva(self) -> float:
        return self.qta_precedente + self.qta_spedizione

    @property
    def perc_spedizione(self) -> float | None:
        return self.qta_spedizione / self.voce.quantita * 100 if self.voce.quantita else None

    @property
    def perc_progressiva(self) -> float | None:
        return self.qta_progressiva / self.voce.quantita * 100 if self.voce.quantita else None

    @property
    def valore_spedizione(self) -> float:
        return self.qta_spedizione * self.voce.prezzo

    @property
    def valore_progressivo(self) -> float:
        return self.qta_progressiva * self.voce.prezzo

    @property
    def residuo(self) -> float:
        return self.voce.quantita - self.qta_progressiva

    @property
    def scostamento_offerta(self) -> float | None:
        if self.qta_offerta_spedizione is None:
            return None
        return self.qta_spedizione - self.qta_offerta_spedizione


@dataclass
class EsitoSal:
    spedizione: str
    data: str
    righe: list[RigaValutata] = field(default_factory=list)
    voci: list[VoceSal] = field(default_factory=list)
    avvisi: list[str] = field(default_factory=list)

    @property
    def non_riconciliate(self) -> list[RigaValutata]:
        return [r for r in self.righe if r.stato != "riconciliata"]


def quantita_um(riga: RigaSpedizione, voce: VoceOfferta) -> tuple[float | None, str, str]:
    """(quantità, stato, nota) della riga nell'UM della voce."""
    if riga.qta_um_forzata is not None:
        return riga.qta_um_forzata, "riconciliata", "quantità in UM d'offerta indicata nella packing list"
    um = voce.um
    if um == "m²":
        if riga.lunghezza_mm and riga.larghezza_mm:
            return riga.pezzi * riga.lunghezza_mm * riga.larghezza_mm / 1_000_000, "riconciliata", ""
        return None, "senza misure", "mancano lunghezza o larghezza per calcolare i m²"
    if um == "ml":
        if riga.lunghezza_mm:
            return riga.pezzi * riga.lunghezza_mm / 1000, "riconciliata", ""
        return None, "senza misure", "manca la lunghezza per calcolare i ml"
    if voce.a_corpo:
        return None, "a corpo", "voce a corpo: la quota spedita va indicata in 'Q.ta UM offerta'"
    return None, "senza misure", f"unità di misura '{um}' non gestita"


def _candidati(riga: RigaSpedizione, voci: list[VoceOfferta], zone: dict[str, str]) -> tuple[list[VoceOfferta], str]:
    c = [v for v in voci if v.codice == riga.codice and v.piano == riga.piano]
    if riga.wp:
        c = [v for v in c if v.wp.lower() == riga.wp.lower()] or c
    if len(c) > 1:
        sez = zone.get(f"{riga.piano}|{riga.zona}")
        if sez:
            c = [v for v in c if v.sezione_offerta == sez]
    if not c:
        altri = sorted({v.piano for v in voci if v.codice == riga.codice})
        nota = (f"codice {riga.codice} non presente al piano {riga.piano or '?'}"
                + (f" (presente ai piani {', '.join(altri)})" if altri else " (codice assente dall'offerta)"))
        return [], nota
    return c, ""


def riconcilia(righe: list[RigaSpedizione], voci: list[VoceOfferta], spedizione: str, data: str,
               precedenti: dict[int, float] | None = None, mappatura: dict | None = None) -> EsitoSal:
    """precedenti: {riga_excel_voce: quantità già spedita prima di questa spedizione},
    dal registro. Se None, il progressivo coincide con questa spedizione.
    """
    mappatura = mappatura or {}
    zone = mappatura.get("zone", {})
    esito = EsitoSal(spedizione=str(spedizione), data=data)
    per_voce: dict[int, VoceSal] = {}

    for r in righe:
        cand, nota = _candidati(r, voci, zone)
        if not cand:
            esito.righe.append(RigaValutata(r, None, None, "non in offerta", nota))
            continue
        if len(cand) > 1:
            sezs = "; ".join(v.sezione_offerta for v in cand)
            esito.righe.append(RigaValutata(r, None, None, "ambigua",
                                            f"più voci possibili ({sezs}): aggiungere la zona alla mappatura"))
            continue
        v = cand[0]
        q, stato, nota = quantita_um(r, v)
        esito.righe.append(RigaValutata(r, v, q, stato, nota))
        vs = per_voce.setdefault(v.riga_excel, VoceSal(voce=v))
        vs.righe += 1
        vs.pezzi += r.pezzi
        if q is None:
            vs.righe_senza_qta += 1
        else:
            vs.qta_spedizione += q

    n = _numero(spedizione)
    for vs in per_voce.values():
        vs.qta_precedente = (precedenti or {}).get(vs.voce.riga_excel, 0.0)
        vs.qta_offerta_precedenti = sum((q or 0) for k, (q, _) in vs.voce.spedizioni.items()
                                        if n is not None and _numero(k) is not None and _numero(k) < n)
        q_off = vs.voce.spedizioni.get(str(n)) if n is not None else None
        if q_off is not None:
            vs.qta_offerta_spedizione, vs.valore_offerta_spedizione = q_off
        p = vs.perc_progressiva
        if p is not None and p > 100 + TOLLERANZA_SUPERO:
            esito.avvisi.append(
                f"{vs.voce.codice} ({vs.voce.sezione_offerta}): progressivo {p:.1f}% supera la quantità d'offerta")
        if vs.righe_senza_qta:
            esito.avvisi.append(
                f"{vs.voce.codice} ({vs.voce.sezione_offerta}): {vs.righe_senza_qta} righe senza quantità misurabile")

    # voci che l'offerta già valorizza per questa spedizione ma che la packing list non contiene
    if n is not None:
        for v in voci:
            if str(n) in v.spedizioni and v.riga_excel not in per_voce:
                q, val = v.spedizioni[str(n)]
                esito.avvisi.append(
                    f"L'offerta riporta per la spedizione {n} la voce {v.codice} ({v.sezione_offerta}): "
                    f"q.tà {q if q is not None else 'X'}, valore {val or 0:,.2f} €, ma la packing list importata non ha righe collegate")

    if precedenti is None:
        esito.avvisi.append("Nessun registro spedizioni indicato: il progressivo coincide con questa spedizione.")
    esito.voci = sorted(per_voce.values(), key=lambda x: (x.voce.wp, x.voce.piano, x.voce.riga_excel))
    nr = len(esito.non_riconciliate)
    if nr:
        esito.avvisi.insert(0, f"{nr} righe su {len(righe)} non riconciliate: vedi il foglio 'Non riconciliate'")
    return esito


def aggrega(esito: EsitoSal, chiavi: tuple[str, ...] = ("wp", "piano", "zona", "sezione", "codice")) -> list[dict]:
    """Totali di pezzi, colli e quantità in UM per le chiavi richieste."""
    acc: dict[tuple, dict] = defaultdict(lambda: {"righe": 0, "pezzi": 0.0, "colli": 0.0, "qta_um": 0.0, "um": set()})
    for rv in esito.righe:
        r = rv.riga
        valori = {
            "wp": (rv.voce.wp if rv.voce else r.wp) or "n.d.",
            "piano": r.piano or "n.d.", "zona": r.zona or "n.d.", "sezione": r.sezione or "senza sezione",
            "codice": r.codice, "collo": r.collo or "n.d.",
        }
        k = tuple(valori[c] for c in chiavi)
        a = acc[k]
        a["righe"] += 1
        a["pezzi"] += r.pezzi
        a["colli"] += r.colli
        if rv.qta_um is not None:
            a["qta_um"] += rv.qta_um
            a["um"].add(rv.voce.um)
    out = []
    for k in sorted(acc):
        a = acc[k]
        d = dict(zip(chiavi, k))
        d.update(righe=a["righe"], pezzi=a["pezzi"], colli=a["colli"],
                 qta_um=a["qta_um"], um="/".join(sorted(a["um"])) or "")
        out.append(d)
    return out


def _numero(s) -> int | None:
    try:
        return int(str(s).strip())
    except (TypeError, ValueError):
        return None
