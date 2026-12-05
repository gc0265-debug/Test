"""Strutture dati del modulo."""
from __future__ import annotations

from dataclasses import dataclass, field

WP_COMMESSA = ["WP1 FOH", "WP2 CORRIDOI", "WP3 SUITE", "WP4 SCALA B", "WP5 20 room"]


@dataclass
class RigaSpedizione:
    """Una riga della packing list, normalizzata."""

    spedizione: str            # es. "17"
    data: str                  # ISO, es. "2026-10-27"
    collo: str                 # collo esterno (cassa/pallet), es. "1701"
    piano: str                 # normalizzato, es. "L5"
    zona: str                  # es. "Area 2"
    sezione: str               # es. "A-A"; "" se non indicata
    parte: str                 # nome parte, es. "5.2.04"
    codice: str                # codice materiale/voce, es. "FBL-120"
    descrizione: str = ""      # descrizione merce del fornitore, così com'è
    pezzi: float = 0
    colli: float = 0
    lunghezza_mm: float | None = None
    larghezza_mm: float | None = None
    altezza_mm: float | None = None
    qta_um_forzata: float | None = None   # quantità già espressa nell'UM di offerta
    wp: str = ""               # se il fornitore o la mappatura lo indicano
    origine: str = ""          # file e pagina/riga di provenienza
    note: list[str] = field(default_factory=list)


@dataclass
class VoceOfferta:
    """Una voce dell'offerta (computo) con la sua collocazione."""

    riga_excel: int
    item: str
    codice: str
    descrizione: str
    um: str                    # "m²", "ml", "nr"
    quantita: float
    prezzo: float
    sezione_offerta: str       # es. "ROOFTOP BAR - PIANO L5"
    piano: str                 # es. "L5"
    wp: str                    # es. "WP1 FOH"
    # quantità e importi già inseriti nell'offerta per ciascuna spedizione
    spedizioni: dict[str, tuple[float | None, float | None]] = field(default_factory=dict)

    @property
    def importo(self) -> float:
        return self.quantita * self.prezzo

    @property
    def a_corpo(self) -> bool:
        return self.um.lower() in ("nr", "n", "pz", "cad", "corpo")
